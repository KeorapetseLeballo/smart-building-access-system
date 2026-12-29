from datetime import datetime
from zoneinfo import ZoneInfo

from django.utils import timezone

from apps.access.models import AccessEvent, AccessEventType, Invitation, InvitationStatus
from apps.access.security_services import count_overdue_visitors
from apps.accounts.models import Role, User
from apps.accounts.permissions import (
    is_building_manager,
    is_org_admin,
    is_platform_super_admin,
    managed_building_ids,
)
from apps.buildings.models import Building, BuildingResident
from apps.common.exceptions import GatePassError

VISIT_TZ = ZoneInfo("Africa/Johannesburg")


def get_dashboard_counts(actor) -> dict:
    if not (is_platform_super_admin(actor) or is_org_admin(actor) or is_building_manager(actor)):
        raise GatePassError("You do not have permission to view the dashboard", 403)

    building_ids = managed_building_ids(actor)
    buildings_qs = Building.objects.filter(id__in=building_ids, is_active=True)
    invitations = Invitation.objects.filter(building_id__in=building_ids)

    now = timezone.now()
    sa_today = now.astimezone(VISIT_TZ).date()
    day_start = datetime(sa_today.year, sa_today.month, sa_today.day, tzinfo=VISIT_TZ)

    successful_today = AccessEvent.objects.filter(
        invitation__building_id__in=building_ids,
        event_type=AccessEventType.ENTRY,
        event_timestamp__gte=day_start,
    ).count()

    units = (
        BuildingResident.objects.filter(building_id__in=building_ids)
        .values("building_id", "unit_number")
        .distinct()
        .count()
    )

    residents = (
        User.objects.filter(
            role=Role.RESIDENT, is_active=True, building_residents__building_id__in=building_ids
        )
        .distinct()
        .count()
    )
    security = (
        User.objects.filter(
            role=Role.SECURITY, is_active=True, building_security__building_id__in=building_ids
        )
        .distinct()
        .count()
    )
    managers = (
        User.objects.filter(
            role=Role.BUILDING_MANAGER,
            is_active=True,
            building_managers__building_id__in=building_ids,
        )
        .distinct()
        .count()
    )

    org = getattr(actor, "organisation", None)
    return {
        "residents": residents,
        "security": security,
        "building_managers": managers,
        "buildings": buildings_qs.count(),
        "units": units,
        "active_invitations": invitations.filter(
            status__in=[InvitationStatus.PENDING, InvitationStatus.ACTIVE]
        ).count(),
        "visitors_inside": invitations.filter(status=InvitationStatus.ENTERED).count(),
        "visitors_today": invitations.filter(created_at__gte=day_start).count(),
        "successful_access_today": successful_today,
        "rejected_access_today": 0,
        "overdue_visitors": count_overdue_visitors(building_ids),
        "organisation_id": actor.organisation_id,
        "organisation_name": org.name if org else None,
    }
