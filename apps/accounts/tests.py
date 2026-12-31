from django.contrib import admin
from django.contrib.auth import authenticate
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import RequestFactory, TestCase

from apps.accounts.admin import WorkshopUserAdmin
from apps.accounts.models import User, UserType
from apps.customers.models import Customer, CustomerContact


class UserModelTests(TestCase):
    def test_user_defaults_to_external_without_internal_privileges(self):
        user = User.objects.create_user(username='external-default', password='pass')

        self.assertEqual(user.user_type, UserType.EXTERNAL)
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_internal_user_is_created_with_internal_type(self):
        user = User.objects.create_user(
            username='internal-user',
            password='pass',
            user_type=UserType.INTERNAL,
        )

        self.assertEqual(user.user_type, UserType.INTERNAL)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_external_user_can_be_created_without_internal_privileges(self):
        user = User.objects.create_user(
            username='external-user',
            password='pass',
            user_type=UserType.EXTERNAL,
        )

        self.assertEqual(user.user_type, UserType.EXTERNAL)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_external_user_cannot_have_staff_or_superuser_flags(self):
        for flag_name in ('is_staff', 'is_superuser'):
            with self.subTest(flag=flag_name):
                user = User(
                    username=f'external-{flag_name}',
                    user_type=UserType.EXTERNAL,
                    **{flag_name: True},
                )
                with self.assertRaises(ValidationError):
                    user.full_clean()

                with self.assertRaises(IntegrityError):
                    with transaction.atomic():
                        User.objects.create_user(
                            username=f'external-{flag_name}-db',
                            password='pass',
                            user_type=UserType.EXTERNAL,
                            **{flag_name: True},
                        )

    def test_user_type_cannot_be_changed_after_creation(self):
        user = User.objects.create_user(
            username='external-user',
            password='pass',
            user_type=UserType.EXTERNAL,
        )
        user.user_type = UserType.INTERNAL

        with self.assertRaises(ValidationError):
            user.full_clean()
        with self.assertRaises(ValidationError):
            user.save()
        with self.assertRaises(ValidationError):
            User.objects.filter(pk=user.pk).update(user_type=UserType.INTERNAL)
        with self.assertRaises(ValidationError):
            User.objects.bulk_update([user], ['user_type'])

    def test_user_type_must_be_a_supported_choice(self):
        user = User(username='invalid-type', user_type='partner')

        with self.assertRaises(ValidationError):
            user.full_clean()

    def test_external_user_cannot_join_internal_groups(self):
        user = User.objects.create_user(
            username='external-user',
            password='pass',
            user_type=UserType.EXTERNAL,
        )
        sales_group = Group.objects.create(name='sales')
        administrators_group = Group.objects.create(name='administrators')
        permission_group = Group.objects.create(name='customer-operators')
        permission = Permission.objects.get(
            codename='add_user',
            content_type__app_label='accounts',
        )
        permission_group.permissions.add(permission)

        for group in (sales_group, administrators_group, permission_group):
            with self.subTest(group=group.name):
                with self.assertRaises(ValidationError):
                    with transaction.atomic():
                        user.groups.add(group)

        self.assertFalse(user.groups.exists())

    def test_external_user_cannot_receive_direct_permissions(self):
        user = User.objects.create_user(
            username='external-user',
            password='pass',
            user_type=UserType.EXTERNAL,
        )
        permission = Permission.objects.get(
            codename='add_user',
            content_type__app_label='accounts',
        )

        with self.assertRaises(ValidationError):
            with transaction.atomic():
                user.user_permissions.add(permission)

        self.assertFalse(user.user_permissions.exists())

    def test_internal_user_can_join_an_internal_group(self):
        user = User.objects.create_user(
            username='sales-user',
            password='pass',
            user_type=UserType.INTERNAL,
        )
        sales_group = Group.objects.create(name='sales')

        user.groups.add(sales_group)

        self.assertIn(sales_group, user.groups.all())

    def test_inactive_user_cannot_authenticate(self):
        user = User.objects.create_user(
            username='inactive-user',
            password='pass',
            user_type=UserType.INTERNAL,
            is_active=False,
        )

        self.assertIsNone(
            authenticate(username=user.username, password='pass')
        )

    def test_external_user_requires_customer_contact_to_authenticate(self):
        user = User.objects.create_user(
            username='unlinked-external',
            password='pass',
            user_type=UserType.EXTERNAL,
        )

        self.assertIsNone(authenticate(username=user.username, password='pass'))

        customer = Customer.objects.create(name='Linked customer')
        CustomerContact.objects.create(customer=customer, user=user)

        self.assertEqual(authenticate(username=user.username, password='pass'), user)


class UserAdminAccessTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.user_admin = WorkshopUserAdmin(User, admin.AdminSite())
        self.add_user_permission = Permission.objects.get(
            codename='add_user',
            content_type__app_label='accounts',
        )
        self.delete_user_permission = Permission.objects.get(
            codename='delete_user',
            content_type__app_label='accounts',
        )

    def test_only_administrators_can_add_users_in_django_admin(self):
        sales_group = Group.objects.create(name='sales')
        administrators_group = Group.objects.create(name='administrators')
        sales_group.permissions.add(
            self.add_user_permission,
            self.delete_user_permission,
        )
        administrators_group.permissions.add(
            self.add_user_permission,
            self.delete_user_permission,
        )

        sales_user = User.objects.create_user(
            username='staff-sales',
            password='pass',
            user_type=UserType.INTERNAL,
            is_staff=True,
        )
        sales_user.groups.add(sales_group)
        administrators_user = User.objects.create_user(
            username='staff-admin',
            password='pass',
            user_type=UserType.INTERNAL,
            is_staff=True,
        )
        administrators_user.groups.add(administrators_group)

        sales_request = self.factory.get('/admin/')
        sales_request.user = sales_user
        admin_request = self.factory.get('/admin/')
        admin_request.user = administrators_user

        self.assertFalse(self.user_admin.has_add_permission(sales_request))
        self.assertTrue(self.user_admin.has_add_permission(admin_request))
        self.assertFalse(
            self.user_admin.has_delete_permission(sales_request)
        )
        self.assertTrue(
            self.user_admin.has_delete_permission(admin_request)
        )
