from apps.accounts.permissions import managed_building_ids, user_can_access_building
from apps.audit.services import write_audit_log
from apps.buildings.models import Building, BuildingManager, BuildingResident, BuildingSecurity
from apps.common.exceptions import GatePassError


def _assert_manage_building(actor, building_id: str) -> None:
    if not user_can_access_building(actor, building_id):
        if building_id not in managed_building_ids(actor):
            raise GatePassError("You cannot manage that building", 403)
    try:
        building = Building.objects.get(id=building_id)
    except Building.DoesNotExist as exc:
        raise GatePassError("Building not found", 404) from exc
    if not building.is_active:
        raise GatePassError("Cannot assign users to inactive buildings", 400)


def assign_resident(building_id: str, user_id: str, unit_number: str, actor):
    _assert_manage_building(actor, building_id)
    assignment, _ = BuildingResident.objects.update_or_create(
        building_id=building_id,
        user_id=user_id,
        defaults={"unit_number": unit_number},
    )
    write_audit_log(
        actor_user_id=actor.id,
        action="RESIDENT_ASSIGNED",
        entity_type="BuildingResident",
        entity_id=assignment.id,
        metadata={"buildingId": building_id, "userId": user_id, "unitNumber": unit_number},
    )
    return assignment


def assign_security(building_id: str, user_id: str, actor):
    _assert_manage_building(actor, building_id)
    assignment, _ = BuildingSecurity.objects.update_or_create(
        building_id=building_id,
        user_id=user_id,
        defaults={},
    )
    write_audit_log(
        actor_user_id=actor.id,
        action="SECURITY_ASSIGNED",
        entity_type="BuildingSecurity",
        entity_id=assignment.id,
        metadata={"buildingId": building_id, "userId": user_id},
    )
    return assignment


def assign_manager(building_id: str, user_id: str, actor):
    _assert_manage_building(actor, building_id)
    assignment, _ = BuildingManager.objects.update_or_create(
        building_id=building_id,
        user_id=user_id,
        defaults={},
    )
    write_audit_log(
        actor_user_id=actor.id,
        action="MANAGER_ASSIGNED",
        entity_type="BuildingManager",
        entity_id=assignment.id,
        metadata={"buildingId": building_id, "userId": user_id},
    )
    return assignment
