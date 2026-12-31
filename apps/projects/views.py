from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import (
    IsInternalAdministrator,
    IsInternalBusinessUser,
)
from apps.projects.models import Project, ProjectStatus
from apps.projects.serializers import ProjectSerializer


class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.select_related('customer').order_by('pk')
    serializer_class = ProjectSerializer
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

    def _transition(self, project, target_status):
        if project.status != ProjectStatus.ACTIVE:
            raise ValidationError(
                {'status': 'Only active projects can change status.'}
            )
        project.status = target_status
        try:
            project.save(update_fields=('status',))
        except DjangoValidationError as exc:
            raise ValidationError(exc.message_dict) from exc
        return Response(self.get_serializer(project).data)

    @action(detail=True, methods=('post',))
    def complete(self, request, pk=None):
        return self._transition(self.get_object(), ProjectStatus.COMPLETED)

    @action(detail=True, methods=('post',))
    def cancel(self, request, pk=None):
        return self._transition(self.get_object(), ProjectStatus.CANCELLED)

    @action(detail=True, methods=('post',))
    def archive(self, request, pk=None):
        project = self.get_object()
        if not project.is_archived:
            project.is_archived = True
            project.save(update_fields=('is_archived',))
        return Response(
            self.get_serializer(project).data,
            status=status.HTTP_200_OK,
        )
