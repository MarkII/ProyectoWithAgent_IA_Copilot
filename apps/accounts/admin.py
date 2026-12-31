from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.accounts.models import User, UserType


class WorkshopUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('User type', {'fields': ('user_type',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('User type', {'fields': ('user_type',)}),
    )
    list_display = UserAdmin.list_display + ('user_type',)

    def _is_account_admin(self, request):
        user = request.user
        return user.is_superuser or (
            user.is_authenticated
            and user.is_active
            and user.is_staff
            and user.user_type == UserType.INTERNAL
            and user.groups.filter(name='administrators').exists()
        )

    def has_module_permission(self, request):
        return self._is_account_admin(request) and super().has_module_permission(
            request
        )

    def has_view_permission(self, request, obj=None):
        return self._is_account_admin(request) and super().has_view_permission(
            request,
            obj,
        )

    def has_add_permission(self, request):
        return self._is_account_admin(request) and super().has_add_permission(
            request
        )

    def has_change_permission(self, request, obj=None):
        return self._is_account_admin(request) and super().has_change_permission(
            request,
            obj,
        )

    def has_delete_permission(self, request, obj=None):
        return self._is_account_admin(request) and super().has_delete_permission(
            request,
            obj,
        )


admin.site.register(User, WorkshopUserAdmin)
