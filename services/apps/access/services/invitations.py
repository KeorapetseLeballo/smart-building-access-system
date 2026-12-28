from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from django.db import transaction
from django.db.models import Q
from django.utils import timezone as dj_timezone

from apps.access.codes import generate_unique_access_code
from apps.access.models import (
    AccessCredential,
    Invitation,
    InvitationStatus,
    InvitationType,
    Visitor,
)
from apps.access.phone import normalize_sa_mobile
from apps.audit.services import write_audit_log
from apps.buildings.models import BuildingResident
from apps.common.exceptions import GatePassError

VISIT_TZ = ZoneInfo("Africa/Johannesburg")


def _start_of_sa_day(moment: datetime | None = None) -> datetime:
    moment = moment or dj_timezone.now()
    local = moment.astimezone(VISIT_TZ)
    return datetime(local.year, local.month, local.day, tzinfo=VISIT_TZ)


def _end_of_sa_day(moment: datetime | None = None) -> datetime:
    return _start_of_sa_day(moment) + timedelta(days=1)


def assert_resident_building(resident_id: str, building_id: str) -> BuildingResident:
    try:
        assignment = BuildingResident.objects.select_related("building__access_policy").get(
            user_id=resident_id, building_id=building_id
        )
    except BuildingResident.DoesNotExist as exc:
        raise GatePassError(
            "You are not assigned to that building, or it is inactive",
            403,
        ) from exc
    if not assignment.building.is_active:
        raise GatePassError("Building is inactive", 403)
    return assignment


def count_invitations_created_today(resident_id: str) -> int:
    return (
        Invitation.objects.filter(
            resident_id=resident_id,
            created_at__gte=_start_of_sa_day(),
            created_at__lt=_end_of_sa_day(),
        )
        .exclude(status=InvitationStatus.CANCELLED)
        .count()
    )


def enforce_daily_limit(resident_id: str, max_per_day: int) -> None:
    used = count_invitations_created_today(resident_id)
    if used >= max_per_day:
        raise GatePassError(f"Daily invitation limit reached ({max_per_day} per day)", 429)


def allocate_credential(code_length: int) -> dict:
    now = dj_timezone.now()

    def is_taken(lookup: str) -> bool:
        return AccessCredential.objects.filter(
            code_lookup=lookup,
            redeemed_at__isnull=True,
            invitation__status__in=[
                InvitationStatus.PENDING,
                InvitationStatus.ACTIVE,
                InvitationStatus.ENTERED,
            ],
            invitation__expires_at__gt=now,
        ).exists()

    return generate_unique_access_code(is_taken, code_length)


def get_resident_metrics(resident_id: str) -> dict:
    assignments = BuildingResident.objects.filter(user_id=resident_id).select_related(
        "building__access_policy"
    )
    caps = [a.building.access_policy.max_invitations_per_day for a in assignments]
    daily_cap = min(caps) if caps else 5
    used_today = count_invitations_created_today(resident_id)
    now = dj_timezone.now()

    return {
        "active_invitations": Invitation.objects.filter(
            resident_id=resident_id,
            status__in=[InvitationStatus.PENDING, InvitationStatus.ACTIVE],
            expires_at__gt=now,
        ).count(),
        "visitors_inside": Invitation.objects.filter(
            resident_id=resident_id,
            status=InvitationStatus.ENTERED,
        ).count(),
        "invitations_used_today": used_today,
        "invitations_remaining_today": max(0, daily_cap - used_today),
        "daily_cap": daily_cap,
        "buildings": [
            {
                "id": a.building.id,
                "name": a.building.name,
                "unit_number": a.unit_number,
                "delivery_validity_minutes": a.building.access_policy.delivery_validity_minutes,
                "max_invitations_per_day": a.building.access_policy.max_invitations_per_day,
                "max_visitor_stay_days": a.building.access_policy.max_visitor_stay_days,
            }
            for a in assignments
        ],
        "recent": list(
            Invitation.objects.filter(resident_id=resident_id)
            .select_related("visitor", "building", "credential")
            .order_by("-created_at")[:5]
        ),
    }


def list_resident_invitations(resident_id: str, scope: str = "all"):
    qs = Invitation.objects.filter(resident_id=resident_id).select_related(
        "visitor", "building", "credential"
    )
    now = dj_timezone.now()
    if scope == "active":
        qs = qs.filter(
            Q(status=InvitationStatus.ENTERED)
            | Q(
                status__in=[InvitationStatus.PENDING, InvitationStatus.ACTIVE],
                expires_at__gt=now,
            )
        )
    invitations = list(qs.order_by("-created_at"))
    expired_ids = [
        inv.id
        for inv in invitations
        if inv.status in (InvitationStatus.PENDING, InvitationStatus.ACTIVE)
        and inv.expires_at <= now
    ]
    if expired_ids:
        Invitation.objects.filter(id__in=expired_ids).update(status=InvitationStatus.EXPIRED)
        for inv in invitations:
            if inv.id in expired_ids:
                inv.status = InvitationStatus.EXPIRED
    if scope == "active":
        invitations = [
            inv
            for inv in invitations
            if inv.status
            in (InvitationStatus.PENDING, InvitationStatus.ACTIVE, InvitationStatus.ENTERED)
        ]
    return invitations


def _visit_window_from_dates(start: date, end: date) -> tuple[datetime, datetime]:
    valid_from = datetime(start.year, start.month, start.day, 0, 0, 0, tzinfo=VISIT_TZ)
    next_midnight = datetime(end.year, end.month, end.day, 0, 0, 0, tzinfo=VISIT_TZ) + timedelta(
        days=1
    )
    expires_at = next_midnight - timedelta(microseconds=1)
    return valid_from, expires_at


@transaction.atomic
def create_visitor_invitation(resident_id: str, data: dict) -> tuple[Invitation, str]:
    assignment = assert_resident_building(resident_id, data["building_id"])
    policy = assignment.building.access_policy
    enforce_daily_limit(resident_id, policy.max_invitations_per_day)

    start = date.fromisoformat(data["visit_start_date"])
    end = date.fromisoformat(data["visit_end_date"])
    if end < start:
        raise GatePassError("End date must be on or after start date", 400)

    stay_days = (end - start).days + 1
    max_days = policy.max_visitor_stay_days
    if stay_days > max_days:
        raise GatePassError(f"Stay cannot exceed {max_days} days for this building", 400)

    phone = normalize_sa_mobile(data["visitor_phone"])
    valid_from, expires_at = _visit_window_from_dates(start, end)
    now = dj_timezone.now()
    if expires_at <= now:
        raise GatePassError("Visit window is already in the past", 400)
    status = InvitationStatus.PENDING if valid_from > now else InvitationStatus.ACTIVE

    credential = allocate_credential(policy.visitor_code_length)
    visitor = Visitor.objects.create(
        full_name=data["visitor_full_name"].strip(),
        phone=phone,
    )
    invitation = Invitation.objects.create(
        building_id=data["building_id"],
        resident_id=resident_id,
        visitor=visitor,
        invitation_type=InvitationType.RESIDENT_VISITOR,
        status=status,
        valid_from=valid_from,
        expires_at=expires_at,
        description=(data.get("description") or None),
    )
    AccessCredential.objects.create(
        invitation=invitation,
        code_hash=credential["code_hash"],
        code_lookup=credential["code_lookup"],
    )
    write_audit_log(
        actor_user_id=resident_id,
        action="INVITATION_CREATED",
        entity_type="Invitation",
        entity_id=invitation.id,
        metadata={"type": InvitationType.RESIDENT_VISITOR, "buildingId": data["building_id"]},
    )
    return invitation, credential["code"]


@transaction.atomic
def create_delivery_pass(resident_id: str, data: dict) -> tuple[Invitation, str]:
    assignment = assert_resident_building(resident_id, data["building_id"])
    policy = assignment.building.access_policy
    enforce_daily_limit(resident_id, policy.max_invitations_per_day)

    validity = data.get("validity_minutes") or policy.delivery_validity_minutes
    if validity < 5 or validity > 180:
        raise GatePassError("Delivery validity must be between 5 and 180 minutes")

    credential = allocate_credential(policy.visitor_code_length)
    valid_from = dj_timezone.now()
    expires_at = valid_from + timedelta(minutes=validity)
    driver_name = (data.get("driver_name") or "Delivery driver").strip()[:120]

    visitor = Visitor.objects.create(
        full_name=driver_name,
        phone=(data.get("driver_phone") or None),
    )
    invitation = Invitation.objects.create(
        building_id=data["building_id"],
        resident_id=resident_id,
        visitor=visitor,
        invitation_type=data["invitation_type"],
        status=InvitationStatus.ACTIVE,
        valid_from=valid_from,
        expires_at=expires_at,
        description=(data.get("description") or None),
    )
    AccessCredential.objects.create(
        invitation=invitation,
        code_hash=credential["code_hash"],
        code_lookup=credential["code_lookup"],
    )
    write_audit_log(
        actor_user_id=resident_id,
        action="DELIVERY_PASS_CREATED",
        entity_type="Invitation",
        entity_id=invitation.id,
        metadata={"type": data["invitation_type"], "validityMinutes": validity},
    )
    return invitation, credential["code"]


def cancel_invitation(resident_id: str, invitation_id: str) -> Invitation:
    try:
        invitation = Invitation.objects.select_related("credential").get(
            id=invitation_id, resident_id=resident_id
        )
    except Invitation.DoesNotExist as exc:
        raise GatePassError("Invitation not found", 404) from exc

    if invitation.status not in (InvitationStatus.PENDING, InvitationStatus.ACTIVE):
        raise GatePassError("Only unused pending or active invitations can be cancelled")
    if invitation.credential and invitation.credential.redeemed_at:
        raise GatePassError("This invitation has already been used for entry")

    invitation.status = InvitationStatus.CANCELLED
    invitation.save(update_fields=["status", "updated_at"])
    write_audit_log(
        actor_user_id=resident_id,
        action="INVITATION_CANCELLED",
        entity_type="Invitation",
        entity_id=invitation.id,
    )
    return invitation
