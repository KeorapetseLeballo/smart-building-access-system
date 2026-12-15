from django.db import transaction

from apps.accounts.models import Role, User
from apps.audit.services import write_audit_log
from apps.buildings.models import Building, BuildingResident, BuildingSecurity
from apps.common.exceptions import GatePassError


def list_users_by_role(role: str, is_active: bool | None = None):
    qs = User.objects.filter(role=role).prefetch_related(
        "building_residents__building", "building_security__building"
    )
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return qs.order_by("full_name")


def get_user(user_id: str) -> User:
    try:
        return User.objects.prefetch_related(
            "building_residents__building", "building_security__building"
        ).get(id=user_id)
    except User.DoesNotExist as exc:
        raise GatePassError("User not found", 404) from exc


def _assert_active_buildings(building_ids: list[str]) -> None:
    if not building_ids:
        return
    unique_ids = list(dict.fromkeys(building_ids))
    found = {b.id: b for b in Building.objects.filter(id__in=unique_ids)}
    missing = [bid for bid in unique_ids if bid not in found]
    if missing:
        raise GatePassError("One or more buildings were not found", 400)
    inactive = [bid for bid, b in found.items() if not b.is_active]
    if inactive:
        raise GatePassError("Cannot assign users to inactive buildings", 400)


@transaction.atomic
def create_user(data: dict, actor_user_id: str) -> User:
    role = data["role"]
    if role == Role.ADMIN:
        raise GatePassError("Creating additional admin accounts is not supported")

    if User.objects.filter(email=data["email"].lower().strip()).exists():
        raise GatePassError("A user with that email already exists", 409)

    if role == Role.RESIDENT:
        assignments = data.get("building_assignments") or []
        if not assignments:
            raise GatePassError("Residents must be assigned to at least one building")
        _assert_active_buildings([a["building_id"] for a in assignments])

    if role == Role.SECURITY:
        building_ids = data.get("building_ids") or []
        if not building_ids:
            raise GatePassError("Security personnel must be assigned to at least one building")
        _assert_active_buildings(building_ids)

    user = User.objects.create_user(
        email=data["email"],
        password=data["password"],
        full_name=data["full_name"],
        phone=data.get("phone"),
        role=role,
        is_active=data.get("is_active", True),
    )

    if role == Role.RESIDENT:
        for item in data.get("building_assignments") or []:
            BuildingResident.objects.create(
                building_id=item["building_id"],
                user=user,
                unit_number=item["unit_number"],
            )

    if role == Role.SECURITY:
        for building_id in data.get("building_ids") or []:
            BuildingSecurity.objects.create(building_id=building_id, user=user)

    write_audit_log(
        actor_user_id=actor_user_id,
        action="USER_CREATED",
        entity_type="User",
        entity_id=user.id,
        metadata={"email": user.email, "role": user.role},
    )
    return user


@transaction.atomic
def update_user(user_id: str, data: dict, actor_user_id: str) -> User:
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist as exc:
        raise GatePassError("User not found", 404) from exc

    if "role" in data and data["role"] is not None and data["role"] != user.role:
        raise GatePassError("Changing user role is not supported", 400)

    if data.get("email"):
        user.email = data["email"].lower().strip()
    if data.get("full_name"):
        user.full_name = data["full_name"]
    if "phone" in data:
        user.phone = data["phone"]
    if "is_active" in data and data["is_active"] is not None:
        user.is_active = data["is_active"]
    if data.get("password"):
        user.set_password(data["password"])
    user.save()

    if "building_assignments" in data:
        if user.role != Role.RESIDENT:
            raise GatePassError("Building assignments apply only to residents", 400)
        assignments = data["building_assignments"] or []
        if not assignments:
            raise GatePassError("Residents must be assigned to at least one building")
        _assert_active_buildings([a["building_id"] for a in assignments])
        BuildingResident.objects.filter(user=user).delete()
        for item in assignments:
            BuildingResident.objects.create(
                building_id=item["building_id"],
                user=user,
                unit_number=item["unit_number"],
            )

    if "building_ids" in data:
        if user.role != Role.SECURITY:
            raise GatePassError("Building IDs apply only to security personnel", 400)
        building_ids = data["building_ids"] or []
        if not building_ids:
            raise GatePassError("Security personnel must be assigned to at least one building")
        _assert_active_buildings(building_ids)
        BuildingSecurity.objects.filter(user=user).delete()
        for building_id in building_ids:
            BuildingSecurity.objects.create(building_id=building_id, user=user)

    write_audit_log(
        actor_user_id=actor_user_id,
        action="USER_UPDATED",
        entity_type="User",
        entity_id=user.id,
        metadata={k: v for k, v in data.items() if k != "password"},
    )
    return user


def get_dashboard_counts() -> dict:
    from apps.access.models import Invitation, InvitationStatus
    from apps.access.security_services import count_overdue_visitors
    from apps.buildings.models import Building

    return {
        "residents": User.objects.filter(role=Role.RESIDENT, is_active=True).count(),
        "security": User.objects.filter(role=Role.SECURITY, is_active=True).count(),
        "buildings": Building.objects.filter(is_active=True).count(),
        "active_invitations": Invitation.objects.filter(
            status__in=[InvitationStatus.PENDING, InvitationStatus.ACTIVE]
        ).count(),
        "visitors_inside": Invitation.objects.filter(status=InvitationStatus.ENTERED).count(),
        "overdue_visitors": count_overdue_visitors(),
    }
