from django.contrib import admin

from apps.accounts.permissions import IsInternalAdministrator
from apps.customers.models import Customer, CustomerContact


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone', 'is_archived')
    search_fields = ('name', 'email', 'phone')

    def get_readonly_fields(self, request, obj=None):
        readonly_fields = super().get_readonly_fields(request, obj)
        if IsInternalAdministrator().has_permission(request, None):
            return readonly_fields
        return (*readonly_fields, 'is_archived')

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CustomerContact)
class CustomerContactAdmin(admin.ModelAdmin):
    list_display = ('user', 'customer')
    list_select_related = ('user', 'customer')

    def has_delete_permission(self, request, obj=None):
        return False
