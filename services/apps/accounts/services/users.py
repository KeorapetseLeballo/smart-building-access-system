from django.db import transaction

from apps.accounts.models import Role, User
from apps.accounts.permissions import (
    is_org_admin,
    is_platform_super_admin,
    managed_building_ids,
)
from apps.audit.services import write_audit_log
from apps.buildings.models import (
    Building,
    BuildingManager,
    BuildingResident,
    BuildingSecurity,
    Organisation,
)
from apps.common.exceptions import GatePassError

MANAGEABLE_ROLES = {Role.BUILDING_MANAGER, Role.RESIDENT, Role.SECURITY}


def list_users_by_role(role: str, actor, is_active: bool | None = None):
    qs = User.objects.filter(role=role).prefetch_related(
        "building_residents__building",
        "building_security__building",
        "building_managers__building",
        "organisation",
    )
    if is_active is not None:
        qs = qs.filter(is_active=is_active)

    if is_platform_super_admin(actor):
        return qs.order_by("full_name")

    building_ids = set(managed_building_ids(actor))
    if is_org_admin(actor) and actor.organisation_id:
        qs = (
            qs.filter(organisation_id=actor.organisation_id)
            | qs.filter(building_residents__building_id__in=building_ids)
            | qs.filter(building_security__building_id__in=building_ids)
            | qs.filter(building_managers__building_id__in=building_ids)
        )
        return qs.distinct().order_by("full_name")

    if actor.role == Role.BUILDING_MANAGER:
        qs = (
            qs.filter(building_residents__building_id__in=building_ids)
            | qs.filter(building_security__building_id__in=building_ids)
            | qs.filter(building_managers__building_id__in=building_ids)
        )
        return qs.distinct().order_by("full_name")

    raise GatePassError("You do not have permission to list users", 403)


def get_user(user_id: str, actor=None) -> User:
    try:
        user = User.objects.prefetch_related(
            "building_residents__building",
            "building_security__building",
            "building_managers__building",
        ).get(id=user_id)
    except User.DoesNotExist as exc:
        raise GatePassError("User not found", 404) from exc
    if actor is not None and not _actor_can_view_user(actor, user):
        raise GatePassError("User not found", 404)
    return user


def _actor_can_view_user(actor, user: User) -> bool:
    if is_platform_super_admin(actor):
        return True
    if is_org_admin(actor) and actor.organisation_id:
        if user.organisation_id == actor.organisation_id:
            return True
        building_ids = set(managed_building_ids(actor))
        return (
            user.building_residents.filter(building_id__in=building_ids).exists()
            or user.building_security.filter(building_id__in=building_ids).exists()
            or user.building_managers.filter(building_id__in=building_ids).exists()
        )
    if actor.role == Role.BUILDING_MANAGER:
        building_ids = set(managed_building_ids(actor))
        return (
            user.building_residents.filter(building_id__in=building_ids).exists()
            or user.building_security.filter(building_id__in=building_ids).exists()
            or user.id == actor.id
        )
    return False


def _assert_active_buildings(
    building_ids: list[str], *, allowed_ids: set[str] | None = None
) -> None:
    if not building_ids:
        return
    unique_ids = list(dict.fromkeys(building_ids))
    if allowed_ids is not None:
        forbidden = [bid for bid in unique_ids if bid not in allowed_ids]
        if forbidden:
            raise GatePassError("You cannot assign users to that building", 403)
    found = {b.id: b for b in Building.objects.filter(id__in=unique_ids)}
    missing = [bid for bid in unique_ids if bid not in found]
    if missing:
        raise GatePassError("One or more buildings were not found", 400)
    inactive = [bid for bid, b in found.items() if not b.is_active]
    if inactive:
        raise GatePassError("Cannot assign users to inactive buildings", 400)


def _allowed_building_ids_for_actor(actor) -> set[str] | None:
    if is_platform_super_admin(actor):
        return None
    return set(managed_building_ids(actor))


def _resolve_organisation_id(data: dict, actor) -> str | None:
    submitted = data.get("organisation_id")
    if is_platform_super_admin(actor):
        if submitted:
            if not Organisation.objects.filter(id=submitted).exists():
                raise GatePassError("Organisation not found", 404)
            return submitted
        return getattr(actor, "organisation_id", None)

    actor_org = getattr(actor, "organisation_id", None)
    if submitted and submitted != actor_org:
        raise GatePassError("You cannot assign users to that organisation", 403)
    return actor_org


def _replace_scoped_assignments(queryset, allowed: set[str] | None) -> None:
    if allowed is not None:
        queryset = queryset.filter(building_id__in=allowed)
    queryset.delete()


@transaction.atomic
def create_user(data: dict, actor) -> User:
    role = data["role"]
    if role not in MANAGEABLE_ROLES:
        raise GatePassError("Creating that role is not supported via this API", 400)
    if not (is_platform_super_admin(actor) or is_org_admin(actor)):
        if not (actor.role == Role.BUILDING_MANAGER and role in {Role.RESIDENT, Role.SECURITY}):
            raise GatePassError("You do not have permission to create users", 403)

    if User.objects.filter(email=data["email"].lower().strip()).exists():
        raise GatePassError("A user with that email already exists", 409)

    allowed = _allowed_building_ids_for_actor(actor)
    organisation_id = _resolve_organisation_id(data, actor)

    if role == Role.RESIDENT:
        assignments = data.get("building_assignments") or []
        if not assignments:
            raise GatePassError("Residents must be assigned to at least one building")
        _assert_active_buildings([a["building_id"] for a in assignments], allowed_ids=allowed)

    if role in {Role.SECURITY, Role.BUILDING_MANAGER}:
        building_ids = data.get("building_ids") or []
        if not building_ids:
            raise GatePassError(f"{role} users must be assigned to at least one building")
        _assert_active_buildings(building_ids, allowed_ids=allowed)

    if role == Role.BUILDING_MANAGER and not (
        is_platform_super_admin(actor) or is_org_admin(actor)
    ):
        raise GatePassError(
            "Only organisation or platform admins can create building managers", 403
        )

    user = User.objects.create_user(
        email=data["email"],
        password=data["password"],
        full_name=data["full_name"],
        phone=data.get("phone"),
        role=role,
        is_active=data.get("is_active", True),
        organisation_id=organisation_id,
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

    if role == Role.BUILDING_MANAGER:
        for building_id in data.get("building_ids") or []:
            BuildingManager.objects.create(building_id=building_id, user=user)

    write_audit_log(
        actor_user_id=actor.id,
        action="USER_CREATED",
        entity_type="User",
        entity_id=user.id,
        metadata={"email": user.email, "role": user.role},
    )
    return user


@transaction.atomic
def update_user(user_id: str, data: dict, actor) -> User:
    user = get_user(user_id, actor=actor)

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

    allowed = _allowed_building_ids_for_actor(actor)

    if "building_assignments" in data:
        if user.role != Role.RESIDENT:
            raise GatePassError("Building assignments apply only to residents", 400)
        assignments = data["building_assignments"] or []
        if not assignments:
            raise GatePassError("Residents must be assigned to at least one building")
        _assert_active_buildings([a["building_id"] for a in assignments], allowed_ids=allowed)
        _replace_scoped_assignments(BuildingResident.objects.filter(user=user), allowed)
        for item in assignments:
            BuildingResident.objects.create(
                building_id=item["building_id"],
                user=user,
                unit_number=item["unit_number"],
            )

    if "building_ids" in data:
        if user.role == Role.SECURITY:
            building_ids = data["building_ids"] or []
            if not building_ids:
                raise GatePassError("Security personnel must be assigned to at least one building")
            _assert_active_buildings(building_ids, allowed_ids=allowed)
            _replace_scoped_assignments(BuildingSecurity.objects.filter(user=user), allowed)
            for building_id in building_ids:
                BuildingSecurity.objects.create(building_id=building_id, user=user)
        elif user.role == Role.BUILDING_MANAGER:
            if not (is_platform_super_admin(actor) or is_org_admin(actor)):
                raise GatePassError("Only admins can reassign building managers", 403)
            building_ids = data["building_ids"] or []
            if not building_ids:
                raise GatePassError("Building managers must be assigned to at least one building")
            _assert_active_buildings(building_ids, allowed_ids=allowed)
            _replace_scoped_assignments(BuildingManager.objects.filter(user=user), allowed)
            for building_id in building_ids:
                BuildingManager.objects.create(building_id=building_id, user=user)
        else:
            raise GatePassError("Building IDs do not apply to this user role", 400)

    write_audit_log(
        actor_user_id=actor.id,
        action="USER_UPDATED",
        entity_type="User",
        entity_id=user.id,
        metadata={k: v for k, v in data.items() if k != "password"},
    )
    return user
