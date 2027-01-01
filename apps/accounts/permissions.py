from rest_framework.permissions import BasePermission

from .models import RoleCode


class HasRole(BasePermission):
    """Subclass and list the roles that may pass."""

    roles: tuple[str, ...] = ()

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.has_role(*self.roles)


class IsSuperAdministrator(HasRole):
    roles = (RoleCode.SUPER_ADMINISTRATOR,)


class IsAdministrator(HasRole):
    roles = (RoleCode.ADMINISTRATOR, RoleCode.SUPER_ADMINISTRATOR)
