from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User, UserType
from apps.customers.models import Customer
from apps.projects.models import Project, ProjectStatus


class ProjectAPITests(APITestCase):
    list_url = '/api/v1/projects/'

    def setUp(self):
        self.administrators = Group.objects.create(name='administrators')
        self.sales = Group.objects.create(name='sales')
        self.admin_user = self.create_internal_user(
            'admin-project-api',
            self.administrators,
        )
        self.sales_user = self.create_internal_user(
            'sales-project-api',
            self.sales,
        )
        self.unassigned_user = User.objects.create_user(
            username='unassigned-project-api',
            password='test-password',
            user_type=UserType.INTERNAL,
        )
        self.unassigned_staff_user = User.objects.create_user(
            username='unassigned-staff-project-api',
            password='test-password',
            user_type=UserType.INTERNAL,
            is_staff=True,
        )
        self.inactive_sales_user = User.objects.create_user(
            username='inactive-sales-project-api',
            password='test-password',
            user_type=UserType.INTERNAL,
            is_active=False,
        )
        self.inactive_sales_user.groups.add(self.sales)
        self.external_user = User.objects.create_user(
            username='external-project-api',
            password='test-password',
            user_type=UserType.EXTERNAL,
        )
        self.customer = Customer.objects.create(name='Customer One')
        self.other_customer = Customer.objects.create(name='Customer Two')
        self.project = Project.objects.create(
            name='Project One',
            customer=self.customer,
        )
        self.other_project = Project.objects.create(
            name='Project Two',
            customer=self.other_customer,
        )

    def create_internal_user(self, username, group):
        user = User.objects.create_user(
            username=username,
            password='test-password',
            user_type=UserType.INTERNAL,
        )
        user.groups.add(group)
        return user

    def authenticate_as(self, user):
        self.client.force_authenticate(user=user)

    def test_anonymous_users_are_denied(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_authorized_internal_users_can_list_and_retrieve_projects(self):
        for user in (self.admin_user, self.sales_user):
            with self.subTest(username=user.username):
                self.authenticate_as(user)
                list_response = self.client.get(self.list_url)
                detail_response = self.client.get(
                    f'{self.list_url}{self.project.pk}/'
                )

                self.assertEqual(list_response.status_code, status.HTTP_200_OK)
                self.assertEqual(len(list_response.data), 2)
                self.assertEqual(
                    detail_response.status_code,
                    status.HTTP_200_OK,
                )
                self.assertEqual(
                    detail_response.data['customer'],
                    self.customer.pk,
                )

    def test_external_and_unassigned_users_are_denied(self):
        for user in (
            self.external_user,
            self.unassigned_user,
            self.unassigned_staff_user,
            self.inactive_sales_user,
        ):
            with self.subTest(username=user.username):
                self.authenticate_as(user)
                response = self.client.get(self.list_url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN,
                )

    def test_internal_user_can_create_project_with_required_customer(self):
        self.authenticate_as(self.sales_user)

        response = self.client.post(
            self.list_url,
            {
                'name': 'New Project',
                'description': 'Project description',
                'customer': self.customer.pk,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], ProjectStatus.ACTIVE)
        self.assertEqual(response.data['customer'], self.customer.pk)

    def test_customer_is_required(self):
        self.authenticate_as(self.sales_user)

        response = self.client.post(
            self.list_url,
            {'name': 'Project without customer'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('customer', response.data)

    def test_name_is_required_and_description_is_optional(self):
        self.authenticate_as(self.sales_user)

        missing_name = self.client.post(
            self.list_url,
            {'customer': self.customer.pk},
            format='json',
        )
        without_description = self.client.post(
            self.list_url,
            {'name': 'Project without description', 'customer': self.customer.pk},
            format='json',
        )

        self.assertEqual(
            missing_name.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn('name', missing_name.data)
        self.assertEqual(
            without_description.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertEqual(without_description.data['description'], '')

    def test_sales_can_patch_project_fields(self):
        self.authenticate_as(self.sales_user)

        response = self.client.patch(
            f'{self.list_url}{self.project.pk}/',
            {'name': 'Renamed Project', 'description': 'Updated'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, 'Renamed Project')
        self.assertEqual(self.project.description, 'Updated')

    def test_patch_cannot_change_status_or_archive_flag(self):
        self.authenticate_as(self.sales_user)

        for field, value in (
            ('status', ProjectStatus.COMPLETED),
            ('is_archived', True),
        ):
            with self.subTest(field=field):
                response = self.client.patch(
                    f'{self.list_url}{self.project.pk}/',
                    {field: value},
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn(field, response.data)

        self.project.refresh_from_db()
        self.assertEqual(self.project.status, ProjectStatus.ACTIVE)
        self.assertFalse(self.project.is_archived)

    def test_status_transitions_are_explicit_and_cannot_be_reopened(self):
        self.authenticate_as(self.sales_user)
        complete_response = self.client.post(
            f'{self.list_url}{self.project.pk}/complete/',
            format='json',
        )
        self.assertEqual(complete_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            complete_response.data['status'],
            ProjectStatus.COMPLETED,
        )
        reopen_response = self.client.post(
            f'{self.list_url}{self.project.pk}/cancel/',
            format='json',
        )
        self.assertEqual(
            reopen_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_completed_project_cannot_be_completed_again(self):
        self.authenticate_as(self.sales_user)
        self.client.post(
            f'{self.list_url}{self.project.pk}/complete/',
            format='json',
        )

        response = self.client.post(
            f'{self.list_url}{self.project.pk}/complete/',
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cancel_action_changes_active_project_to_cancelled(self):
        self.authenticate_as(self.sales_user)

        response = self.client.post(
            f'{self.list_url}{self.other_project.pk}/cancel/',
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], ProjectStatus.CANCELLED)

    def test_only_administrators_can_archive_without_changing_status(self):
        self.authenticate_as(self.sales_user)
        denied = self.client.post(
            f'{self.list_url}{self.project.pk}/archive/',
            format='json',
        )
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.authenticate_as(self.admin_user)
        response = self.client.post(
            f'{self.list_url}{self.project.pk}/archive/',
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['is_archived'])
        self.assertEqual(response.data['status'], ProjectStatus.ACTIVE)
        self.assertTrue(Project.objects.filter(pk=self.project.pk).exists())

    def test_delete_and_put_are_not_allowed(self):
        self.authenticate_as(self.admin_user)

        delete_response = self.client.delete(
            f'{self.list_url}{self.project.pk}/'
        )
        put_response = self.client.put(
            f'{self.list_url}{self.project.pk}/',
            {'name': 'Replacement', 'customer': self.customer.pk},
            format='json',
        )

        self.assertEqual(
            delete_response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertEqual(
            put_response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_sales_can_access_projects_for_any_customer(self):
        self.authenticate_as(self.sales_user)

        response = self.client.get(self.list_url)

        customer_ids = {project['customer'] for project in response.data}
        self.assertEqual(
            customer_ids,
            {self.customer.pk, self.other_customer.pk},
        )
