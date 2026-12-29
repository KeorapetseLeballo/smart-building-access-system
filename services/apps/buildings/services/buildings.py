from django.db import transaction

from apps.accounts.permissions import (
    is_building_manager,
    is_org_admin,
    is_platform_super_admin,
    managed_building_ids,
    user_can_access_building,
)
from apps.audit.services import write_audit_log
from apps.buildings.models import AccessPolicy, Building
from apps.common.exceptions import GatePassError


def list_buildings(actor):
    qs = Building.objects.select_related("access_policy", "organisation").prefetch_related(
        "residents"
    )
    if is_platform_super_admin(actor):
        return qs.all()
    building_ids = managed_building_ids(actor)
    return qs.filter(id__in=building_ids)


def get_building(building_id: str, actor=None) -> Building:
    try:
        building = (
            Building.objects.select_related("access_policy", "organisation")
            .prefetch_related(
                "residents__user",
                "security_staff__user",
                "managers__user",
            )
            .get(id=building_id)
        )
    except Building.DoesNotExist as exc:
        raise GatePassError("Building not found", 404) from exc
    if actor is not None and not user_can_access_building(actor, building_id):
        if not (
            is_platform_super_admin(actor)
            or (is_org_admin(actor) and building.organisation_id == actor.organisation_id)
            or (is_building_manager(actor) and building_id in managed_building_ids(actor))
        ):
            raise GatePassError("Building not found", 404)
    return building


@transaction.atomic
def create_building(data: dict, actor) -> Building:
    if not (is_platform_super_admin(actor) or is_org_admin(actor)):
        raise GatePassError("Only organisation or platform admins can create buildings", 403)

    organisation_id = data.get("organisation_id")
    if is_org_admin(actor):
        if not actor.organisation_id:
            raise GatePassError("Organisation admin is not linked to an organisation", 400)
        organisation_id = actor.organisation_id
    elif not organisation_id:
        raise GatePassError("organisation_id is required", 400)

    building = Building.objects.create(
        organisation_id=organisation_id,
        name=data["name"],
        address=data["address"],
        latitude=data.get("latitude"),
        longitude=data.get("longitude"),
        geofence_radius_meters=data.get("geofence_radius_meters"),
        is_active=data.get("is_active", True),
    )
    AccessPolicy.objects.create(building=building)
    write_audit_log(
        actor_user_id=actor.id,
        action="BUILDING_CREATED",
        entity_type="Building",
        entity_id=building.id,
        metadata={"name": building.name, "organisationId": organisation_id},
    )
    return building


def update_building(building_id: str, data: dict, actor) -> Building:
    building = get_building(building_id, actor=actor)
    if is_building_manager(actor) and not (is_platform_super_admin(actor) or is_org_admin(actor)):
        # Managers may update limited fields
        allowed = {"name", "address", "geofence_radius_meters"}
        data = {k: v for k, v in data.items() if k in allowed}

    for field in (
        "name",
        "address",
        "latitude",
        "longitude",
        "geofence_radius_meters",
        "is_active",
    ):
        if field in data and data[field] is not None:
            setattr(building, field, data[field])
    building.save()
    write_audit_log(
        actor_user_id=actor.id,
        action="BUILDING_UPDATED",
        entity_type="Building",
        entity_id=building.id,
        metadata=data,
    )
    return building


def update_access_policy(building_id: str, data: dict, actor) -> AccessPolicy:
    building = get_building(building_id, actor=actor)
    if not (
        is_platform_super_admin(actor)
        or is_org_admin(actor)
        or (is_building_manager(actor) and building_id in managed_building_ids(actor))
    ):
        raise GatePassError("You cannot update this access policy", 403)
    policy = building.access_policy
    for field in (
        "max_invitations_per_day",
        "delivery_validity_minutes",
        "visitor_code_length",
        "photo_retention_days",
        "max_visitor_stay_days",
    ):
        if field in data and data[field] is not None:
            setattr(policy, field, data[field])
    policy.save()
    write_audit_log(
        actor_user_id=actor.id,
        action="ACCESS_POLICY_UPDATED",
        entity_type="AccessPolicy",
        entity_id=policy.id,
        metadata=data,
    )
    return policy
