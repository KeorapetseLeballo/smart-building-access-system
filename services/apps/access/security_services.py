"""Security desk: code lookup, entry/exit, occupancy lists, metrics."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone as dj_timezone
from PIL import Image

logger = logging.getLogger(__name__)

from apps.access.codes import code_lookup_hash, verify_access_code
from apps.access.models import (
    AccessCredential,
    AccessEvent,
    AccessEventType,
    Invitation,
    InvitationStatus,
    VisitorPhoto,
)
from apps.access.rate_limit import enforce_verify_rate_limit
from apps.audit.services import write_audit_log
from apps.buildings.models import Building, BuildingResident, BuildingSecurity
from apps.common.exceptions import GatePassError

INVALID_CODE_MSG = "Invalid or expired access code"
ALLOWED_PHOTO_TYPES = {"image/jpeg", "image/png", "image/webp"}
PHOTO_EXT = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
VISIT_TZ = ZoneInfo("Africa/Johannesburg")


def _start_of_sa_day(moment: datetime | None = None) -> datetime:
    moment = moment or dj_timezone.now()
    local = moment.astimezone(VISIT_TZ)
    return datetime(local.year, local.month, local.day, tzinfo=VISIT_TZ)


def security_building_ids(security_user_id: str) -> list[str]:
    return list(
        BuildingSecurity.objects.filter(user_id=security_user_id, building__is_active=True)
        .values_list("building_id", flat=True)
        .distinct()
    )


def assert_security_building(security_user_id: str, building_id: str) -> BuildingSecurity:
    try:
        assignment = BuildingSecurity.objects.select_related("building").get(
            user_id=security_user_id, building_id=building_id
        )
    except BuildingSecurity.DoesNotExist as exc:
        raise GatePassError("You are not assigned to that building", 403) from exc
    if not assignment.building.is_active:
        raise GatePassError("Building is inactive", 403)
    return assignment


def _scoped_building_ids(security_user_id: str, building_id: str | None) -> list[str]:
    assigned = security_building_ids(security_user_id)
    if not assigned:
        raise GatePassError("You are not assigned to any building", 403)
    if building_id:
        if building_id not in assigned:
            raise GatePassError("You are not assigned to that building", 403)
        return [building_id]
    return assigned


def _unit_for_resident(resident_id: str, building_id: str) -> str | None:
    try:
        return BuildingResident.objects.get(
            user_id=resident_id, building_id=building_id
        ).unit_number
    except BuildingResident.DoesNotExist:
        return None


def invitation_preview(invitation: Invitation, *, can_enter: bool, already_inside: bool) -> dict:
    now = dj_timezone.now()
    unit = _unit_for_resident(invitation.resident_id, invitation.building_id)
    redeemed_at = None
    if hasattr(invitation, "credential") and invitation.credential:
        redeemed_at = invitation.credential.redeemed_at
    is_overdue = invitation.status == InvitationStatus.ENTERED and invitation.expires_at < now
    can_exit = invitation.status == InvitationStatus.ENTERED and invitation.expires_at >= now
    return {
        "invitation_id": invitation.id,
        "invitation_type": invitation.invitation_type,
        "status": invitation.status,
        "valid_from": invitation.valid_from,
        "expires_at": invitation.expires_at,
        "description": invitation.description,
        "visitor": {
            "full_name": invitation.visitor.full_name,
            "phone": invitation.visitor.phone,
        },
        "building": {
            "id": invitation.building.id,
            "name": invitation.building.name,
            "address": invitation.building.address,
        },
        "resident": {
            "id": invitation.resident_id,
            "full_name": invitation.resident.full_name,
            "unit_number": unit,
        },
        "credential": {"redeemed_at": redeemed_at},
        "can_enter": can_enter,
        "already_inside": already_inside,
        "is_overdue": is_overdue,
        "can_exit": can_exit,
    }


def _find_credential_for_code(code: str) -> AccessCredential | None:
    lookup = code_lookup_hash(code)
    candidates = (
        AccessCredential.objects.filter(code_lookup=lookup)
        .select_related(
            "invitation__building",
            "invitation__visitor",
            "invitation__resident",
            "invitation",
        )
        .filter(
            invitation__status__in=[
                InvitationStatus.PENDING,
                InvitationStatus.ACTIVE,
                InvitationStatus.ENTERED,
            ]
        )
    )
    matches = [c for c in candidates if verify_access_code(code, c.code_hash)]
    if len(matches) != 1:
        return None
    return matches[0]


def _validate_entry_window(invitation: Invitation, now: datetime) -> None:
    if invitation.status == InvitationStatus.ENTERED:
        return
    if now < invitation.valid_from:
        raise GatePassError("Visit window has not started yet", 400)
    if now > invitation.expires_at:
        raise GatePassError(INVALID_CODE_MSG, 401)


def lookup_access_code(
    security_user,
    code: str,
    *,
    client_ip: str | None = None,
) -> dict:
    enforce_verify_rate_limit(security_user_id=security_user.id, client_ip=client_ip)
    code = (code or "").strip()
    if not code.isdigit() or not (4 <= len(code) <= 10):
        write_audit_log(
            actor_user_id=security_user.id,
            action="CODE_VERIFY_FAILED",
            entity_type="AccessCredential",
            metadata={"reason": "invalid_format"},
        )
        raise GatePassError(INVALID_CODE_MSG, 401)

    credential = _find_credential_for_code(code)
    if credential is None:
        write_audit_log(
            actor_user_id=security_user.id,
            action="CODE_VERIFY_FAILED",
            entity_type="AccessCredential",
            metadata={"reason": "invalid_code"},
        )
        raise GatePassError(INVALID_CODE_MSG, 401)

    invitation = credential.invitation
    now = dj_timezone.now()

    try:
        assert_security_building(security_user.id, invitation.building_id)
    except GatePassError:
        write_audit_log(
            actor_user_id=security_user.id,
            action="CODE_VERIFY_FAILED",
            entity_type="Invitation",
            entity_id=invitation.id,
            metadata={"reason": "wrong_building", "buildingId": invitation.building_id},
        )
        raise GatePassError(INVALID_CODE_MSG, 401) from None

    if invitation.status == InvitationStatus.ENTERED:
        write_audit_log(
            actor_user_id=security_user.id,
            action="CODE_VERIFY_SUCCEEDED",
            entity_type="Invitation",
            entity_id=invitation.id,
            metadata={"invitationId": invitation.id, "buildingId": invitation.building_id},
        )
        return invitation_preview(invitation, can_enter=False, already_inside=True)

    if invitation.status not in (InvitationStatus.PENDING, InvitationStatus.ACTIVE):
        write_audit_log(
            actor_user_id=security_user.id,
            action="CODE_VERIFY_FAILED",
            entity_type="Invitation",
            entity_id=invitation.id,
            metadata={"reason": "bad_status"},
        )
        raise GatePassError(INVALID_CODE_MSG, 401)

    if now < invitation.valid_from:
        write_audit_log(
            actor_user_id=security_user.id,
            action="CODE_VERIFY_FAILED",
            entity_type="Invitation",
            entity_id=invitation.id,
            metadata={"reason": "not_yet_valid"},
        )
        raise GatePassError("Visit window has not started yet", 400)

    if now > invitation.expires_at:
        write_audit_log(
            actor_user_id=security_user.id,
            action="CODE_VERIFY_FAILED",
            entity_type="Invitation",
            entity_id=invitation.id,
            metadata={"reason": "expired"},
        )
        raise GatePassError(INVALID_CODE_MSG, 401)

    write_audit_log(
        actor_user_id=security_user.id,
        action="CODE_VERIFY_SUCCEEDED",
        entity_type="Invitation",
        entity_id=invitation.id,
        metadata={"invitationId": invitation.id, "buildingId": invitation.building_id},
    )
    return invitation_preview(invitation, can_enter=True, already_inside=False)


def _save_entry_photo(
    *,
    invitation: Invitation,
    access_event: AccessEvent,
    photo: UploadedFile,
    captured_by_id: str,
) -> VisitorPhoto:
    from apps.access.services.storage import build_photo_relative_path, save_visitor_photo_bytes

    max_bytes = getattr(settings, "ENTRY_PHOTO_MAX_BYTES", 5 * 1024 * 1024)
    content_type = (photo.content_type or "").lower()
    if content_type not in ALLOWED_PHOTO_TYPES:
        raise GatePassError("Photo must be JPEG, PNG, or WebP", 400)
    if photo.size and photo.size > max_bytes:
        raise GatePassError("Photo exceeds maximum size (5 MiB)", 400)

    try:
        image = Image.open(photo)
        image.verify()
    except Exception as exc:
        raise GatePassError("Uploaded file is not a valid image", 400) from exc
    photo.seek(0)

    building = invitation.building
    organisation_id = getattr(building, "organisation_id", None) or "unknown"
    relative = build_photo_relative_path(
        organisation_id=organisation_id,
        building_id=invitation.building_id,
        invitation_id=invitation.id,
        content_type=content_type,
    )
    storage_path = save_visitor_photo_bytes(relative_path=relative, photo=photo)

    return VisitorPhoto.objects.create(
        invitation=invitation,
        access_event=access_event,
        storage_path=storage_path,
        captured_by_id=captured_by_id,
    )


@transaction.atomic
def record_entry(
    security_user,
    code: str,
    photo: UploadedFile | None = None,
    *,
    client_ip: str | None = None,
) -> tuple[Invitation, AccessEvent]:
    enforce_verify_rate_limit(security_user_id=security_user.id, client_ip=client_ip)
    code = (code or "").strip()
    if not code.isdigit() or not (4 <= len(code) <= 10):
        write_audit_log(
            actor_user_id=security_user.id,
            action="CODE_VERIFY_FAILED",
            entity_type="AccessCredential",
            metadata={"reason": "invalid_format"},
        )
        raise GatePassError(INVALID_CODE_MSG, 401)

    credential = (
        AccessCredential.objects.select_for_update()
        .select_related(
            "invitation__building",
            "invitation__visitor",
            "invitation__resident",
        )
        .filter(code_lookup=code_lookup_hash(code))
        .filter(
            invitation__status__in=[
                InvitationStatus.PENDING,
                InvitationStatus.ACTIVE,
                InvitationStatus.ENTERED,
            ]
        )
        .first()
    )
    if credential is None or not verify_access_code(code, credential.code_hash):
        write_audit_log(
            actor_user_id=security_user.id,
            action="CODE_VERIFY_FAILED",
            entity_type="AccessCredential",
            metadata={"reason": "invalid_code"},
        )
        raise GatePassError(INVALID_CODE_MSG, 401)

    invitation = credential.invitation
    try:
        assert_security_building(security_user.id, invitation.building_id)
    except GatePassError:
        write_audit_log(
            actor_user_id=security_user.id,
            action="CODE_VERIFY_FAILED",
            entity_type="Invitation",
            entity_id=invitation.id,
            metadata={"reason": "wrong_building"},
        )
        raise GatePassError(INVALID_CODE_MSG, 401) from None

    now = dj_timezone.now()
    if invitation.status == InvitationStatus.ENTERED:
        raise GatePassError("Visitor is already inside", 409)
    if invitation.status in (
        InvitationStatus.COMPLETED,
        InvitationStatus.CANCELLED,
        InvitationStatus.EXPIRED,
    ):
        raise GatePassError("Invitation cannot be used for entry", 400)
    if credential.redeemed_at is not None:
        raise GatePassError("Code was just used", 409)

    _validate_entry_window(invitation, now)

    updated = AccessCredential.objects.filter(id=credential.id, redeemed_at__isnull=True).update(
        redeemed_at=now
    )
    if updated != 1:
        raise GatePassError("Code was just used", 409)

    invitation.status = InvitationStatus.ENTERED
    invitation.save(update_fields=["status", "updated_at"])

    event = AccessEvent.objects.create(
        invitation=invitation,
        visitor=invitation.visitor,
        security_user=security_user,
        event_type=AccessEventType.ENTRY,
    )
    if photo is not None:
        _save_entry_photo(
            invitation=invitation,
            access_event=event,
            photo=photo,
            captured_by_id=security_user.id,
        )

    write_audit_log(
        actor_user_id=security_user.id,
        action="ACCESS_ENTRY",
        entity_type="Invitation",
        entity_id=invitation.id,
        metadata={
            "invitationId": invitation.id,
            "buildingId": invitation.building_id,
            "hasPhoto": photo is not None,
        },
    )

    from apps.notifications.services import notify_guest_arrived

    try:
        notify_guest_arrived(invitation)
    except Exception:
        logger.exception(
            "Failed to create guest-arrived notification for invitation %s",
            invitation.id,
        )

    return invitation, event


@transaction.atomic
def record_exit_by_code(
    security_user,
    code: str,
    *,
    client_ip: str | None = None,
) -> Invitation:
    enforce_verify_rate_limit(security_user_id=security_user.id, client_ip=client_ip)
    code = (code or "").strip()
    if not code.isdigit() or not (4 <= len(code) <= 10):
        write_audit_log(
            actor_user_id=security_user.id,
            action="CODE_VERIFY_FAILED",
            entity_type="AccessCredential",
            metadata={"reason": "invalid_format"},
        )
        raise GatePassError(INVALID_CODE_MSG, 401)

    credential = (
        AccessCredential.objects.select_for_update()
        .select_related(
            "invitation__building",
            "invitation__visitor",
            "invitation__resident",
        )
        .filter(code_lookup=code_lookup_hash(code))
        .filter(invitation__status=InvitationStatus.ENTERED)
        .first()
    )
    if credential is None or not verify_access_code(code, credential.code_hash):
        write_audit_log(
            actor_user_id=security_user.id,
            action="CODE_VERIFY_FAILED",
            entity_type="AccessCredential",
            metadata={"reason": "invalid_code"},
        )
        raise GatePassError(INVALID_CODE_MSG, 401)

    invitation = credential.invitation
    try:
        assert_security_building(security_user.id, invitation.building_id)
    except GatePassError:
        write_audit_log(
            actor_user_id=security_user.id,
            action="CODE_VERIFY_FAILED",
            entity_type="Invitation",
            entity_id=invitation.id,
            metadata={"reason": "wrong_building"},
        )
        raise GatePassError(INVALID_CODE_MSG, 401) from None

    now = dj_timezone.now()
    if invitation.status != InvitationStatus.ENTERED:
        raise GatePassError("Visitor is not currently inside", 400)
    if now > invitation.expires_at:
        raise GatePassError(
            "Visit window has expired; use security overdue exit",
            400,
        )

    AccessEvent.objects.create(
        invitation=invitation,
        visitor=invitation.visitor,
        security_user=security_user,
        event_type=AccessEventType.EXIT,
    )
    invitation.status = InvitationStatus.COMPLETED
    invitation.save(update_fields=["status", "updated_at"])
    write_audit_log(
        actor_user_id=security_user.id,
        action="ACCESS_EXIT",
        entity_type="Invitation",
        entity_id=invitation.id,
        metadata={"invitationId": invitation.id, "via": "code"},
    )
    return invitation


@transaction.atomic
def record_exit(security_user, invitation_id: str, notes: str | None = None) -> Invitation:
    try:
        invitation = Invitation.objects.select_related("visitor", "building").get(id=invitation_id)
    except Invitation.DoesNotExist as exc:
        raise GatePassError("Invitation not found", 404) from exc

    assert_security_building(security_user.id, invitation.building_id)

    if invitation.status != InvitationStatus.ENTERED:
        raise GatePassError("Visitor is not currently inside", 400)

    now = dj_timezone.now()
    if now <= invitation.expires_at:
        raise GatePassError("Use the access code on Verify to confirm leave", 400)

    AccessEvent.objects.create(
        invitation=invitation,
        visitor=invitation.visitor,
        security_user=security_user,
        event_type=AccessEventType.EXIT,
        notes=(notes or None),
    )
    invitation.status = InvitationStatus.COMPLETED
    invitation.save(update_fields=["status", "updated_at"])
    write_audit_log(
        actor_user_id=security_user.id,
        action="ACCESS_EXIT",
        entity_type="Invitation",
        entity_id=invitation.id,
        metadata={"invitationId": invitation.id, "via": "security_override"},
    )
    return invitation


@transaction.atomic
def record_manual_entry(security_user, invitation_id: str, reason: str) -> Invitation:
    reason = (reason or "").strip()
    if len(reason) < 10:
        raise GatePassError("Manual entry reason must be at least 10 characters")

    try:
        invitation = (
            Invitation.objects.select_for_update()
            .select_related("visitor", "building")
            .get(id=invitation_id)
        )
    except Invitation.DoesNotExist as exc:
        raise GatePassError("Invitation not found", 404) from exc

    assert_security_building(security_user.id, invitation.building_id)
    now = dj_timezone.now()

    if invitation.status == InvitationStatus.ENTERED:
        raise GatePassError("Visitor is already inside", 409)
    if invitation.status not in (InvitationStatus.PENDING, InvitationStatus.ACTIVE):
        raise GatePassError("Invitation cannot be used for manual entry", 400)
    if now < invitation.valid_from:
        raise GatePassError("Visit window has not started yet", 400)
    if now > invitation.expires_at:
        raise GatePassError("Invitation has expired", 400)

    AccessEvent.objects.create(
        invitation=invitation,
        visitor=invitation.visitor,
        security_user=security_user,
        event_type=AccessEventType.MANUAL_OVERRIDE,
        notes=reason,
    )
    invitation.status = InvitationStatus.ENTERED
    invitation.save(update_fields=["status", "updated_at"])
    write_audit_log(
        actor_user_id=security_user.id,
        action="ACCESS_MANUAL_OVERRIDE",
        entity_type="Invitation",
        entity_id=invitation.id,
        metadata={"invitationId": invitation.id, "reasonLength": len(reason)},
    )
    return invitation


def _paginate(qs: QuerySet, page: int, page_size: int) -> dict:
    page = max(1, page)
    page_size = min(max(1, page_size), 50)
    total = qs.count()
    start = (page - 1) * page_size
    items = list(qs[start : start + page_size])
    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
    }


def _invitation_list_qs(building_ids: list[str], *, overdue_only: bool = False) -> QuerySet:
    now = dj_timezone.now()
    qs = (
        Invitation.objects.filter(
            building_id__in=building_ids,
            status=InvitationStatus.ENTERED,
        )
        .select_related("visitor", "building", "resident", "credential")
        .order_by("expires_at")
    )
    if overdue_only:
        qs = qs.filter(expires_at__lt=now)
    return qs


def serialize_invitation_row(invitation: Invitation) -> dict:
    now = dj_timezone.now()
    unit = _unit_for_resident(invitation.resident_id, invitation.building_id)
    return {
        "invitation_id": invitation.id,
        "invitation_type": invitation.invitation_type,
        "status": invitation.status,
        "valid_from": invitation.valid_from,
        "expires_at": invitation.expires_at,
        "description": invitation.description,
        "visitor": {
            "full_name": invitation.visitor.full_name,
            "phone": invitation.visitor.phone,
        },
        "building": {
            "id": invitation.building.id,
            "name": invitation.building.name,
            "address": invitation.building.address,
        },
        "resident": {
            "id": invitation.resident_id,
            "full_name": invitation.resident.full_name,
            "unit_number": unit,
        },
        "is_overdue": invitation.expires_at < now,
    }


def list_inside(
    security_user, building_id: str | None = None, page: int = 1, page_size: int = 20
) -> dict:
    building_ids = _scoped_building_ids(security_user.id, building_id)
    result = _paginate(_invitation_list_qs(building_ids), page, page_size)
    result["items"] = [serialize_invitation_row(i) for i in result["items"]]
    return result


def list_overdue(
    security_user, building_id: str | None = None, page: int = 1, page_size: int = 20
) -> dict:
    building_ids = _scoped_building_ids(security_user.id, building_id)
    result = _paginate(_invitation_list_qs(building_ids, overdue_only=True), page, page_size)
    result["items"] = [serialize_invitation_row(i) for i in result["items"]]
    return result


def serialize_access_event(event: AccessEvent) -> dict:
    return {
        "id": event.id,
        "event_type": event.event_type,
        "event_timestamp": event.event_timestamp,
        "notes": event.notes,
        "visitor": {"full_name": event.visitor.full_name},
        "building": {
            "id": event.invitation.building_id,
            "name": event.invitation.building.name,
        },
        "invitation_id": event.invitation_id,
        "security_user": {
            "id": event.security_user_id,
            "full_name": event.security_user.full_name,
        },
    }


def list_security_activity(
    security_user, building_id: str | None = None, page: int = 1, page_size: int = 20
) -> dict:
    building_ids = _scoped_building_ids(security_user.id, building_id)
    qs = (
        AccessEvent.objects.filter(invitation__building_id__in=building_ids)
        .select_related(
            "visitor",
            "security_user",
            "invitation__building",
        )
        .order_by("-event_timestamp")
    )
    result = _paginate(qs, page, page_size)
    result["items"] = [serialize_access_event(e) for e in result["items"]]
    return result


def get_security_metrics(security_user, building_id: str | None = None) -> dict:
    building_ids = _scoped_building_ids(security_user.id, building_id)
    buildings = list(
        Building.objects.filter(id__in=security_building_ids(security_user.id))
        .order_by("name")
        .values("id", "name")
    )
    now = dj_timezone.now()
    day_start = _start_of_sa_day(now)
    day_end = day_start + timedelta(days=1)

    inside_qs = Invitation.objects.filter(
        building_id__in=building_ids, status=InvitationStatus.ENTERED
    )
    return {
        "buildings": buildings,
        "selected_building_id": building_id,
        "visitors_inside": inside_qs.count(),
        "entries_today": AccessEvent.objects.filter(
            invitation__building_id__in=building_ids,
            event_type=AccessEventType.ENTRY,
            event_timestamp__gte=day_start,
            event_timestamp__lt=day_end,
        ).count(),
        "exits_today": AccessEvent.objects.filter(
            invitation__building_id__in=building_ids,
            event_type=AccessEventType.EXIT,
            event_timestamp__gte=day_start,
            event_timestamp__lt=day_end,
        ).count(),
        "overdue_count": inside_qs.filter(expires_at__lt=now).count(),
        "recent_activity": [
            serialize_access_event(e)
            for e in AccessEvent.objects.filter(invitation__building_id__in=building_ids)
            .select_related("visitor", "security_user", "invitation__building")
            .order_by("-event_timestamp")[:10]
        ],
    }


def count_overdue_visitors(building_ids: list[str] | None = None) -> int:
    qs = Invitation.objects.filter(
        status=InvitationStatus.ENTERED,
        expires_at__lt=dj_timezone.now(),
    )
    if building_ids is not None:
        qs = qs.filter(building_id__in=building_ids)
    return qs.count()
