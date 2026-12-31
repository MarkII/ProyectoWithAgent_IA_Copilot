from django.core.exceptions import ValidationError
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from apps.customers.models import Customer
from apps.projects.models import Project, ProjectStatus


class ProjectModelTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(name='Customer')

    def test_project_defaults_to_active_and_is_not_archived(self):
        project = Project.objects.create(
            name='Workshop',
            customer=self.customer,
        )

        self.assertEqual(project.status, ProjectStatus.ACTIVE)
        self.assertFalse(project.is_archived)

    def test_project_must_be_created_as_active(self):
        project = Project(
            name='Workshop',
            customer=self.customer,
            status=ProjectStatus.COMPLETED,
        )

        with self.assertRaises(ValidationError):
            project.save()

    def test_active_project_can_transition_to_completed_or_cancelled(self):
        for target_status in (
            ProjectStatus.COMPLETED,
            ProjectStatus.CANCELLED,
        ):
            with self.subTest(status=target_status):
                project = Project.objects.create(
                    name=f'Workshop {target_status}',
                    customer=self.customer,
                )
                project.status = target_status
                project.save(update_fields=('status',))

                project.refresh_from_db()
                self.assertEqual(project.status, target_status)

    def test_completed_or_cancelled_project_cannot_be_reopened(self):
        for initial_status in (
            ProjectStatus.COMPLETED,
            ProjectStatus.CANCELLED,
        ):
            with self.subTest(status=initial_status):
                project = Project.objects.create(
                    name=f'Workshop {initial_status}',
                    customer=self.customer,
                )
                project.status = initial_status
                project.save(update_fields=('status',))
                project.status = ProjectStatus.ACTIVE

                with self.assertRaises(ValidationError):
                    project.save(update_fields=('status',))

    def test_queryset_updates_cannot_change_status(self):
        project = Project.objects.create(
            name='Workshop',
            customer=self.customer,
        )

        with self.assertRaises(ValidationError):
            Project.objects.filter(pk=project.pk).update(
                status=ProjectStatus.COMPLETED
            )

    def test_bulk_update_cannot_change_status(self):
        project = Project.objects.create(
            name='Workshop',
            customer=self.customer,
        )
        project.status = ProjectStatus.COMPLETED

        with self.assertRaises(ValidationError):
            Project.objects.bulk_update((project,), ('status',))

    def test_customer_with_projects_cannot_be_deleted(self):
        Project.objects.create(name='Workshop', customer=self.customer)

        with self.assertRaises(ProtectedError):
            self.customer.delete()
