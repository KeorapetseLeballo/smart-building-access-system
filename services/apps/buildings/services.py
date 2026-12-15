from django.db import transaction

from apps.audit.services import write_audit_log
from apps.buildings.models import AccessPolicy, Building, BuildingResident, BuildingSecurity
from apps.common.exceptions import GatePassError


def list_buildings():
    return (
        Building.objects.select_related("access_policy")
        .prefetch_related("residents")
        .all()
    )


def get_building(building_id: str) -> Building:
    try:
        return Building.objects.select_related("access_policy").prefetch_related(
            "residents__user",
            "security_staff__user",
        ).get(id=building_id)
    except Building.DoesNotExist as exc:
        raise GatePassError("Building not found", 404) from exc


@transaction.atomic
def create_building(data: dict, actor_user_id: str) -> Building:
    building = Building.objects.create(
        name=data["name"],
        address=data["address"],
        latitude=data.get("latitude"),
        longitude=data.get("longitude"),
        geofence_radius_meters=data.get("geofence_radius_meters"),
        is_active=data.get("is_active", True),
    )
    AccessPolicy.objects.create(building=building)
    write_audit_log(
        actor_user_id=actor_user_id,
        action="BUILDING_CREATED",
        entity_type="Building",
        entity_id=building.id,
        metadata={"name": building.name},
    )
    return building


def update_building(building_id: str, data: dict, actor_user_id: str) -> Building:
    building = get_building(building_id)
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
        actor_user_id=actor_user_id,
        action="BUILDING_UPDATED",
        entity_type="Building",
        entity_id=building.id,
        metadata=data,
    )
    return building


def update_access_policy(building_id: str, data: dict, actor_user_id: str) -> AccessPolicy:
    building = get_building(building_id)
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
        actor_user_id=actor_user_id,
        action="ACCESS_POLICY_UPDATED",
        entity_type="AccessPolicy",
        entity_id=policy.id,
        metadata=data,
    )
    return policy


def assign_resident(building_id: str, user_id: str, unit_number: str, actor_user_id: str):
    assignment, _ = BuildingResident.objects.update_or_create(
        building_id=building_id,
        user_id=user_id,
        defaults={"unit_number": unit_number},
    )
    write_audit_log(
        actor_user_id=actor_user_id,
        action="RESIDENT_ASSIGNED",
        entity_type="BuildingResident",
        entity_id=assignment.id,
        metadata={"buildingId": building_id, "userId": user_id, "unitNumber": unit_number},
    )
    return assignment


def assign_security(building_id: str, user_id: str, actor_user_id: str):
    assignment, _ = BuildingSecurity.objects.update_or_create(
        building_id=building_id,
        user_id=user_id,
        defaults={},
    )
    write_audit_log(
        actor_user_id=actor_user_id,
        action="SECURITY_ASSIGNED",
        entity_type="BuildingSecurity",
        entity_id=assignment.id,
        metadata={"buildingId": building_id, "userId": user_id},
    )
    return assignment
