from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import (
    IsInternalAdministrator,
    IsInternalBusinessUser,
)
from apps.customers.models import Customer
from apps.customers.serializers import CustomerSerializer


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.order_by('pk')
    serializer_class = CustomerSerializer
    permission_classes = (IsAuthenticated, IsInternalBusinessUser)
    http_method_names = ('get', 'post', 'patch', 'head', 'options')

    def get_queryset(self):
        queryset = super().get_queryset()
        if not IsInternalBusinessUser().has_permission(self.request, self):
            return queryset.none()
        return queryset

    def get_permissions(self):
        if self.action == 'archive':
            return (IsAuthenticated(), IsInternalAdministrator())
        return super().get_permissions()

    @action(detail=True, methods=('post',))
    def archive(self, request, pk=None):
        customer = self.get_object()
        if not customer.is_archived:
            customer.is_archived = True
            customer.save(update_fields=('is_archived',))
        return Response(
            self.get_serializer(customer).data,
            status=status.HTTP_200_OK,
        )
