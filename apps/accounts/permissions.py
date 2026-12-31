from rest_framework.permissions import BasePermission

from apps.accounts.models import UserType


class IsInternalBusinessUser(BasePermission):
    message = 'Access is restricted to authorized internal users.'

    def has_permission(self, request, view):
        user = request.user
        return (
            user.is_authenticated
            and user.is_active
            and user.user_type == UserType.INTERNAL
            and user.groups.filter(name__in=('administrators', 'sales')).exists()
        )


class IsInternalAdministrator(BasePermission):
    message = 'Only internal administrators may archive business records.'

    def has_permission(self, request, view):
        user = request.user
        return (
            user.is_authenticated
            and user.is_active
            and user.user_type == UserType.INTERNAL
            and user.groups.filter(name='administrators').exists()
        )
