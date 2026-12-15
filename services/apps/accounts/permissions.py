from rest_framework.permissions import BasePermission

from apps.accounts.models import Role


class IsAdmin(BasePermission):
    message = "Only administrators can perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == Role.ADMIN
            and request.user.is_active
        )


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
