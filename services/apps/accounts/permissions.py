from rest_framework.permissions import BasePermission

from apps.accounts.models import Role
from apps.buildings.models import Building, BuildingManager, BuildingSecurity


def is_platform_super_admin(user) -> bool:
    return bool(
        user and user.is_authenticated and user.is_active and user.role == Role.PLATFORM_SUPER_ADMIN
    )


def is_org_admin(user) -> bool:
    return bool(user and user.is_authenticated and user.is_active and user.role == Role.ADMIN)


def is_building_manager(user) -> bool:
    return bool(
        user and user.is_authenticated and user.is_active and user.role == Role.BUILDING_MANAGER
    )


def managed_building_ids(user) -> list[str]:
    if is_platform_super_admin(user):
        return list(Building.objects.filter(is_active=True).values_list("id", flat=True))
    if is_org_admin(user) and user.organisation_id:
        return list(
            Building.objects.filter(
                organisation_id=user.organisation_id, is_active=True
            ).values_list("id", flat=True)
        )
    if is_building_manager(user):
        return list(
            BuildingManager.objects.filter(user_id=user.id, building__is_active=True)
            .values_list("building_id", flat=True)
            .distinct()
        )
    return []


def security_building_ids(user) -> list[str]:
    return list(
        BuildingSecurity.objects.filter(user_id=user.id, building__is_active=True)
        .values_list("building_id", flat=True)
        .distinct()
    )


def user_can_access_building(user, building_id: str) -> bool:
    if is_platform_super_admin(user):
        return Building.objects.filter(id=building_id).exists()
    if is_org_admin(user) and user.organisation_id:
        return Building.objects.filter(
            id=building_id, organisation_id=user.organisation_id
        ).exists()
    if is_building_manager(user):
        return BuildingManager.objects.filter(user_id=user.id, building_id=building_id).exists()
    if user.role == Role.SECURITY:
        return BuildingSecurity.objects.filter(user_id=user.id, building_id=building_id).exists()
    if user.role == Role.RESIDENT:
        return user.building_residents.filter(building_id=building_id).exists()
    return False


class IsPlatformSuperAdmin(BasePermission):
    message = "Only platform super administrators can perform this action."

    def has_permission(self, request, view):
        return is_platform_super_admin(request.user)


class IsOrgAdmin(BasePermission):
    message = "Only organisation administrators can perform this action."

    def has_permission(self, request, view):
        return is_org_admin(request.user)


class IsBuildingManager(BasePermission):
    message = "Only building managers can perform this action."

    def has_permission(self, request, view):
        return is_building_manager(request.user)


class IsAdmin(BasePermission):
    """Organisation admin (legacy name kept for existing views)."""

    message = "Only organisation administrators can perform this action."

    def has_permission(self, request, view):
        return is_org_admin(request.user)


class IsOrgStaff(BasePermission):
    """Platform super admin, org admin, or building manager."""

    message = "You do not have administrative access."

    def has_permission(self, request, view):
        user = request.user
        return is_platform_super_admin(user) or is_org_admin(user) or is_building_manager(user)


class IsOrgAdminOrPlatform(BasePermission):
    message = "Only organisation or platform administrators can perform this action."

    def has_permission(self, request, view):
        return is_platform_super_admin(request.user) or is_org_admin(request.user)


class IsResident(BasePermission):
    message = "Only residents can create or manage invitations. Sign in with a resident account."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == Role.RESIDENT
            and request.user.is_active
        )


class IsSecurity(BasePermission):
    message = "Only security desk users can perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == Role.SECURITY
            and request.user.is_active
        )
