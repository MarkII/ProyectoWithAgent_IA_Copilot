from django.contrib import admin
from django.contrib.auth.models import Group
from django.test import RequestFactory
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User, UserType
from apps.customers.admin import CustomerAdmin
from apps.customers.models import Customer


class CustomerAPITests(APITestCase):
    list_url = '/api/v1/customers/'

    def setUp(self):
        self.administrators = Group.objects.create(name='administrators')
        self.sales = Group.objects.create(name='sales')
        self.admin_user = self.create_internal_user('admin-api', self.administrators)
        self.sales_user = self.create_internal_user('sales-api', self.sales)
        self.unassigned_user = User.objects.create_user(
            username='unassigned-api',
            password='test-password',
            user_type=UserType.INTERNAL,
        )
        self.unassigned_staff_user = User.objects.create_user(
            username='unassigned-staff-api',
            password='test-password',
            user_type=UserType.INTERNAL,
            is_staff=True,
        )
        self.external_user = User.objects.create_user(
            username='external-api',
            password='test-password',
            user_type=UserType.EXTERNAL,
        )
        self.customer = Customer.objects.create(
            name='Customer One',
            email='contact@example.test',
            phone='555-0100',
        )
        self.customer_admin = CustomerAdmin(Customer, admin.AdminSite())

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

    def test_anonymous_user_is_denied(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_administrators_and_sales_can_list_and_retrieve_customers(self):
        for user in (self.admin_user, self.sales_user):
            with self.subTest(group=user.groups.first().name):
                self.authenticate_as(user)
                list_response = self.client.get(self.list_url)
                detail_response = self.client.get(
                    f'{self.list_url}{self.customer.pk}/'
                )

                self.assertEqual(list_response.status_code, status.HTTP_200_OK)
                self.assertEqual(len(list_response.data), 1)
                self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
                self.assertEqual(detail_response.data['id'], self.customer.pk)

    def test_internal_user_without_an_authorized_group_is_denied(self):
        self.authenticate_as(self.unassigned_user)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_external_user_is_denied(self):
        self.authenticate_as(self.external_user)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_flag_without_an_authorized_group_does_not_grant_access(self):
        self.authenticate_as(self.unassigned_staff_user)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_administrators_and_sales_can_create_and_patch_customers(self):
        for user in (self.admin_user, self.sales_user):
            with self.subTest(group=user.groups.first().name):
                self.authenticate_as(user)
                create_response = self.client.post(
                    self.list_url,
                    {'name': f'Created by {user.username}'},
                    format='json',
                )
                self.assertEqual(
                    create_response.status_code,
                    status.HTTP_201_CREATED,
                )
                patch_response = self.client.patch(
                    f'{self.list_url}{self.customer.pk}/',
                    {'name': f'Updated by {user.username}'},
                    format='json',
                )
                self.assertEqual(patch_response.status_code, status.HTTP_200_OK)

    def test_name_is_required_and_contact_fields_are_optional(self):
        self.authenticate_as(self.sales_user)

        missing_name = self.client.post(self.list_url, {}, format='json')
        valid_customer = self.client.post(
            self.list_url,
            {'name': 'No contact details'},
            format='json',
        )

        self.assertEqual(missing_name.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', missing_name.data)
        self.assertEqual(valid_customer.status_code, status.HTTP_201_CREATED)
        self.assertEqual(valid_customer.data['email'], '')
        self.assertEqual(valid_customer.data['phone'], '')

    def test_email_and_phone_are_not_unique(self):
        self.authenticate_as(self.sales_user)
        payload = {
            'name': 'Duplicate contact data',
            'email': self.customer.email,
            'phone': self.customer.phone,
        }

        response = self.client.post(self.list_url, payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            Customer.objects.filter(
                email=self.customer.email,
                phone=self.customer.phone,
            ).count(),
            2,
        )

    def test_customer_fields_cannot_be_archived_through_patch(self):
        self.authenticate_as(self.sales_user)

        response = self.client.patch(
            f'{self.list_url}{self.customer.pk}/',
            {'is_archived': True},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn('is_archived', response.data)
        self.customer.refresh_from_db()
        self.assertFalse(self.customer.is_archived)

    def test_only_administrators_can_archive_and_record_is_retained(self):
        self.authenticate_as(self.sales_user)
        denied = self.client.post(
            f'{self.list_url}{self.customer.pk}/archive/',
            format='json',
        )
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Customer.objects.get(pk=self.customer.pk).is_archived)

        self.authenticate_as(self.admin_user)
        response = self.client.post(
            f'{self.list_url}{self.customer.pk}/archive/',
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['is_archived'])
        self.assertTrue(Customer.objects.filter(pk=self.customer.pk).exists())

    def test_anonymous_user_cannot_archive(self):
        response = self.client.post(
            f'{self.list_url}{self.customer.pk}/archive/',
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_delete_is_not_allowed(self):
        self.authenticate_as(self.admin_user)

        response = self.client.delete(f'{self.list_url}{self.customer.pk}/')

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_put_is_not_allowed(self):
        self.authenticate_as(self.admin_user)

        response = self.client.put(
            f'{self.list_url}{self.customer.pk}/',
            {'name': 'Replacement'},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_customer_admin_only_allows_administrators_to_edit_archive_flag(self):
        factory = RequestFactory()
        sales_request = factory.get('/admin/')
        sales_request.user = self.sales_user
        admin_request = factory.get('/admin/')
        admin_request.user = self.admin_user

        self.assertIn(
            'is_archived',
            self.customer_admin.get_readonly_fields(sales_request),
        )
        self.assertNotIn(
            'is_archived',
            self.customer_admin.get_readonly_fields(admin_request),
        )
