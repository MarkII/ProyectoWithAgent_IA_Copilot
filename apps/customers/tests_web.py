from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User, UserType
from apps.customers.models import Customer, CustomerContact


class CustomerWebViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        administrators = Group.objects.create(name='administrators')
        sales = Group.objects.create(name='sales')

        cls.administrator = User.objects.create_user(
            username='web-administrator',
            password='test-password',
            user_type=UserType.INTERNAL,
        )
        cls.administrator.groups.add(administrators)
        cls.sales_user = User.objects.create_user(
            username='web-sales',
            password='test-password',
            user_type=UserType.INTERNAL,
        )
        cls.sales_user.groups.add(sales)
        cls.external_user = User.objects.create_user(
            username='web-external',
            password='test-password',
            user_type=UserType.EXTERNAL,
        )
        cls.staff_only_user = User.objects.create_user(
            username='web-staff-only',
            password='test-password',
            user_type=UserType.INTERNAL,
            is_staff=True,
        )
        cls.northwind = Customer.objects.create(
            name='Northwind Workshop',
            email='contact@northwind.example',
            phone='555-0123',
        )
        cls.contoso = Customer.objects.create(
            name='Contoso Repairs',
            email='hello@contoso.example',
            phone='555-0456',
        )
        CustomerContact.objects.create(
            customer=cls.northwind,
            user=cls.external_user,
        )

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse('customer_web:list'))

        self.assertRedirects(
            response,
            f'{reverse("login")}?next={reverse("customer_web:list")}',
            fetch_redirect_response=False,
        )

    def test_administrators_and_sales_can_view_the_customer_list(self):
        for user in (self.administrator, self.sales_user):
            with self.subTest(username=user.username):
                self.client.force_login(user)

                response = self.client.get(reverse('customer_web:list'))

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'Northwind Workshop')
                self.assertContains(response, 'contact@northwind.example')
                self.assertContains(response, '555-0123')

    def test_external_and_staff_only_users_are_denied(self):
        for user in (self.external_user, self.staff_only_user):
            with self.subTest(username=user.username):
                self.client.force_login(user)

                response = self.client.get(reverse('customer_web:list'))

                self.assertEqual(response.status_code, 403)

    def test_search_filters_by_customer_name_and_email(self):
        self.client.force_login(self.sales_user)
        url = reverse('customer_web:search')

        by_name = self.client.get(url, {'q': 'northwind'})
        by_email = self.client.get(url, {'q': 'hello@contoso.example'})

        self.assertContains(by_name, 'Northwind Workshop')
        self.assertNotContains(by_name, 'Contoso Repairs')
        self.assertContains(by_email, 'Contoso Repairs')
        self.assertNotContains(by_email, 'Northwind Workshop')

    def test_list_renders_full_html_and_search_returns_a_fragment(self):
        self.client.force_login(self.sales_user)

        full_page = self.client.get(reverse('customer_web:list'))
        fragment = self.client.get(
            reverse('customer_web:search'),
            {'q': 'northwind'},
            HTTP_HX_REQUEST='true',
        )

        self.assertContains(full_page, '<!doctype html>', html=False)
        self.assertContains(full_page, 'hx-get=', html=False)
        self.assertContains(fragment, '<table', html=False)
        self.assertNotContains(fragment, '<!doctype html>', html=False)

    def test_external_user_is_denied_from_the_search_url(self):
        self.client.force_login(self.external_user)

        response = self.client.get(reverse('customer_web:search'), {'q': 'Northwind'})

        self.assertEqual(response.status_code, 403)
