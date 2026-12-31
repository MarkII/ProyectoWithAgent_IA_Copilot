from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.accounts.models import User, UserType
from apps.customers.models import Customer, CustomerContact


class CustomerContactModelTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(name='Example customer')
        self.external_user = User.objects.create_user(
            username='customer-user',
            password='pass',
            user_type=UserType.EXTERNAL,
        )
        self.internal_user = User.objects.create_user(
            username='internal-user',
            password='pass',
            user_type=UserType.INTERNAL,
        )

    def test_customer_optional_contact_fields_and_archive_default(self):
        customer = Customer.objects.create(name='Second customer')

        self.assertEqual(customer.email, '')
        self.assertEqual(customer.phone, '')
        self.assertFalse(customer.is_archived)

    def test_external_user_is_linked_to_one_customer(self):
        contact = CustomerContact.objects.create(
            customer=self.customer,
            user=self.external_user,
        )

        self.assertEqual(contact.user, self.external_user)
        self.assertEqual(contact.customer, self.customer)
        self.assertEqual(self.external_user.customer_contact, contact)
        self.assertIn(contact, self.customer.contacts.all())

        other_user = User.objects.create_user(
            username='other-customer-user',
            password='pass',
            user_type=UserType.EXTERNAL,
        )
        CustomerContact.objects.create(customer=self.customer, user=other_user)

        self.assertEqual(self.customer.contacts.count(), 2)

    def test_internal_user_cannot_be_a_customer_contact(self):
        with self.assertRaises(ValidationError):
            CustomerContact.objects.create(
                customer=self.customer,
                user=self.internal_user,
            )

    def test_external_user_cannot_be_linked_to_multiple_customers(self):
        CustomerContact.objects.create(
            customer=self.customer,
            user=self.external_user,
        )
        another_customer = Customer.objects.create(name='Another customer')

        with self.assertRaises(ValidationError):
            CustomerContact.objects.create(
                customer=another_customer,
                user=self.external_user,
            )

    def test_queryset_update_cannot_reassign_contact_user(self):
        contact = CustomerContact.objects.create(
            customer=self.customer,
            user=self.external_user,
        )

        with self.assertRaises(ValidationError):
            CustomerContact.objects.filter(pk=contact.pk).update(
                user=self.internal_user
            )

    def test_bulk_update_cannot_reassign_contact_user(self):
        contact = CustomerContact.objects.create(
            customer=self.customer,
            user=self.external_user,
        )
        contact.user = self.internal_user

        with self.assertRaises(ValidationError):
            CustomerContact.objects.bulk_update([contact], ['user'])

        contact.refresh_from_db()
        self.assertEqual(contact.user, self.external_user)

    def test_bulk_update_allows_valid_customer_change(self):
        contact = CustomerContact.objects.create(
            customer=self.customer,
            user=self.external_user,
        )
        another_customer = Customer.objects.create(name='Another customer')
        contact.customer = another_customer

        updated_count = CustomerContact.objects.bulk_update([contact], ['customer'])

        self.assertEqual(updated_count, 1)
        contact.refresh_from_db()
        self.assertEqual(contact.customer, another_customer)
        self.assertEqual(contact.user, self.external_user)

    def test_bulk_create_rejects_internal_user_contact(self):
        contact = CustomerContact(
            customer=self.customer,
            user=self.internal_user,
        )

        with self.assertRaises(ValidationError):
            CustomerContact.objects.bulk_create([contact])
