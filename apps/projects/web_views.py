from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views import View
from django.views.generic import ListView

from apps.accounts.permissions import (
    IsInternalAdministrator,
    IsInternalBusinessUser,
)
from apps.projects.forms import ProjectForm
from apps.projects.models import Project, ProjectStatus


def project_queryset(query=''):
    queryset = (
        Project.objects.select_related('customer')
        .order_by('name', 'pk')
    )
    if query:
        queryset = queryset.filter(
            Q(name__icontains=query) | Q(customer__name__icontains=query)
        )
    return queryset


def user_can_archive_projects(request, view):
    return IsInternalAdministrator().has_permission(request, view)


class InternalBusinessUserRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return IsInternalBusinessUser().has_permission(self.request, self)


class InternalAdministratorRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return IsInternalAdministrator().has_permission(self.request, self)


class ProjectListView(InternalBusinessUserRequiredMixin, ListView):
    model = Project
    template_name = 'projects/project_list.html'
    context_object_name = 'projects'

    def get_queryset(self):
        return project_queryset()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['can_archive_projects'] = user_can_archive_projects(
            self.request,
            self,
        )
        return context


class ProjectSearchView(InternalBusinessUserRequiredMixin, ListView):
    model = Project
    template_name = 'projects/_project_results.html'
    context_object_name = 'projects'

    def get_queryset(self):
        return project_queryset(self.request.GET.get('q', '').strip())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['query'] = self.request.GET.get('q', '').strip()
        context['can_archive_projects'] = user_can_archive_projects(
            self.request,
            self,
        )
        return context


class ProjectFormView(InternalBusinessUserRequiredMixin, View):
    def get_query(self):
        return self.request.GET.get('q', self.request.POST.get('q', '')).strip()

    def get_form_action(self, project):
        if project:
            return reverse('project_web:edit', kwargs={'pk': project.pk})
        return reverse('project_web:create')

    def render_form(self, form, project=None):
        return render(
            self.request,
            'projects/_project_form.html',
            {
                'form': form,
                'project': project,
                'form_action': self.get_form_action(project),
                'form_title': 'Editar proyecto' if project else 'Nuevo proyecto',
                'submit_label': 'Guardar cambios' if project else 'Crear proyecto',
                'query': self.get_query(),
            },
        )

    def render_success(self, project, message):
        return render(
            self.request,
            'projects/_project_form_success.html',
            {
                'projects': project_queryset(self.get_query()),
                'query': self.get_query(),
                'success_message': message,
                'can_archive_projects': user_can_archive_projects(
                    self.request,
                    self,
                ),
            },
        )


class ProjectCreateView(ProjectFormView):
    def get(self, request: HttpRequest) -> HttpResponse:
        return self.render_form(ProjectForm())

    def post(self, request: HttpRequest) -> HttpResponse:
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save()
            return self.render_success(
                project,
                f'Proyecto «{project.name}» creado correctamente.',
            )
        return self.render_form(form)


class ProjectEditView(ProjectFormView):
    def get_project(self):
        return get_object_or_404(
            Project.objects.select_related('customer'),
            pk=self.kwargs['pk'],
        )

    def get(self, request: HttpRequest, pk: int) -> HttpResponse:
        project = self.get_project()
        return self.render_form(ProjectForm(instance=project), project)

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        project = self.get_project()
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            project = form.save()
            return self.render_success(
                project,
                f'Proyecto «{project.name}» actualizado correctamente.',
            )
        return self.render_form(form, project)


class ProjectTransitionView(InternalBusinessUserRequiredMixin, View):
    target_status = None
    action_name = ''

    def render_result(self, request, query, message, is_error=False):
        return render_project_action_result(
            request,
            self,
            query,
            message,
            is_error,
        )

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        project = get_object_or_404(
            Project.objects.select_related('customer'),
            pk=pk,
        )
        query = request.POST.get('q', '').strip()
        if project.status != ProjectStatus.ACTIVE:
            return self.render_result(
                request,
                query,
                'Solo se puede cambiar el estado de un proyecto activo.',
                is_error=True,
            )

        project.status = self.target_status
        try:
            project.save(update_fields=('status',))
        except DjangoValidationError as exc:
            return self.render_result(
                request,
                query,
                ' '.join(exc.messages),
                is_error=True,
            )

        return self.render_result(
            request,
            query,
            f'Proyecto «{project.name}» {self.action_name} correctamente.',
        )


class ProjectCompleteView(ProjectTransitionView):
    target_status = ProjectStatus.COMPLETED
    action_name = 'completado'


class ProjectCancelView(ProjectTransitionView):
    target_status = ProjectStatus.CANCELLED
    action_name = 'cancelado'


class ProjectArchiveView(InternalAdministratorRequiredMixin, View):
    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        project = get_object_or_404(Project, pk=pk)
        query = request.POST.get('q', '').strip()
        if not project.is_archived:
            project.is_archived = True
            project.save(update_fields=('is_archived',))
        return render_project_action_result(
            request,
            self,
            query,
            f'Proyecto «{project.name}» archivado correctamente.',
        )


def render_project_action_result(
    request,
    view,
    query,
    message,
    is_error=False,
):
    return render(
        request,
        'projects/_project_action_result.html',
        {
            'projects': project_queryset(query),
            'query': query,
            'message': message,
            'is_error': is_error,
            'can_archive_projects': user_can_archive_projects(request, view),
        },
    )
