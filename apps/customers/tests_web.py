from django.contrib.auth.models import Group
from django.test import Client, TestCase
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

    def test_customer_page_navigation_exposes_list_search_create_and_edit(self):
        self.client.force_login(self.sales_user)

        response = self.client.get(reverse('customer_web:list'))

        self.assertContains(response, 'aria-label="Navegación principal"', html=False)
        self.assertContains(response, 'Clientes')
        self.assertContains(response, 'href="/web/projects/"', html=False)
        self.assertContains(response, 'href="#customer-search"', html=False)
        self.assertContains(response, 'hx-get="/web/customers/create/"', html=False)
        self.assertContains(response, 'Editar')
        self.assertContains(
            response,
            f'hx-get="/web/customers/{self.northwind.pk}/edit/"',
            html=False,
        )

    def test_external_user_is_denied_from_the_search_url(self):
        self.client.force_login(self.external_user)

        response = self.client.get(reverse('customer_web:search'), {'q': 'Northwind'})

        self.assertEqual(response.status_code, 403)

    def test_create_form_is_loaded_as_an_html_fragment(self):
        self.client.force_login(self.sales_user)

        response = self.client.get(
            reverse('customer_web:create'),
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<form', html=False)
        self.assertContains(response, 'hx-post=', html=False)
        self.assertNotContains(response, '<!doctype html>', html=False)
        self.assertContains(response, 'csrfmiddlewaretoken', html=False)
        self.assertNotContains(response, 'is_archived', html=False)

    def test_edit_form_is_loaded_as_a_customer_specific_fragment(self):
        self.client.force_login(self.administrator)

        response = self.client.get(
            reverse('customer_web:edit', kwargs={'pk': self.northwind.pk}),
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Editar cliente')
        self.assertContains(response, 'Northwind Workshop')
        self.assertContains(response, 'hx-post=', html=False)
        self.assertNotContains(response, '<!doctype html>', html=False)

    def test_administrators_and_sales_can_create_and_edit_customers(self):
        for user in (self.administrator, self.sales_user):
            with self.subTest(username=user.username):
                self.client.force_login(user)
                create_response = self.client.post(
                    reverse('customer_web:create'),
                    {
                        'name': f'Created by {user.username}',
                        'email': 'shared@example.test',
                        'phone': '555-1000',
                        'is_archived': 'true',
                    },
                    HTTP_HX_REQUEST='true',
                )
                customer = Customer.objects.get(
                    name=f'Created by {user.username}'
                )
                edit_response = self.client.post(
                    reverse('customer_web:edit', kwargs={'pk': customer.pk}),
                    {
                        'name': f'Updated by {user.username}',
                        'email': 'shared@example.test',
                        'phone': '555-2000',
                    },
                    HTTP_HX_REQUEST='true',
                )

                self.assertEqual(create_response.status_code, 200)
                self.assertContains(create_response, 'hx-swap-oob', html=False)
                self.assertContains(create_response, customer.name)
                self.assertFalse(customer.is_archived)
                self.assertEqual(edit_response.status_code, 200)
                self.assertContains(edit_response, 'hx-swap-oob', html=False)
                self.assertContains(edit_response, f'Updated by {user.username}')
                customer.refresh_from_db()
                self.assertEqual(customer.phone, '555-2000')

    def test_invalid_create_and_edit_return_visible_form_errors(self):
        self.client.force_login(self.sales_user)
        create_response = self.client.post(
            reverse('customer_web:create'),
            {'name': '', 'email': 'not-an-email', 'phone': ''},
            HTTP_HX_REQUEST='true',
        )
        edit_response = self.client.post(
            reverse('customer_web:edit', kwargs={'pk': self.northwind.pk}),
            {
                'name': 'Changed name',
                'email': 'not-an-email',
                'phone': self.northwind.phone,
            },
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(create_response.status_code, 200)
        self.assertContains(create_response, 'This field is required.')
        self.assertContains(create_response, 'Enter a valid email address.')
        self.assertEqual(edit_response.status_code, 200)
        self.assertContains(edit_response, 'Enter a valid email address.')
        self.northwind.refresh_from_db()
        self.assertEqual(self.northwind.name, 'Northwind Workshop')

    def test_users_without_web_permissions_cannot_create_or_edit(self):
        anonymous_create = self.client.get(reverse('customer_web:create'))
        self.client.force_login(self.external_user)
        external_create = self.client.get(reverse('customer_web:create'))
        self.client.force_login(self.staff_only_user)
        staff_edit = self.client.get(
            reverse('customer_web:edit', kwargs={'pk': self.northwind.pk})
        )

        self.assertEqual(anonymous_create.status_code, 302)
        self.assertEqual(external_create.status_code, 403)
        self.assertEqual(staff_edit.status_code, 403)

    def test_customer_form_post_requires_csrf_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.sales_user)

        response = csrf_client.post(
            reverse('customer_web:create'),
            {'name': 'CSRF rejected', 'email': '', 'phone': ''},
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Customer.objects.filter(name='CSRF rejected').exists())

    def test_successful_htmx_post_returns_oob_updated_list_and_status(self):
        self.client.force_login(self.sales_user)

        response = self.client.post(
            reverse('customer_web:create'),
            {
                'name': 'HTMX Created Customer',
                'email': 'htmx@example.test',
                'phone': '',
                'q': 'HTMX',
            },
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'hx-swap-oob="outerHTML"', html=False)
        self.assertContains(response, 'HTMX Created Customer')
        self.assertContains(response, 'creado correctamente')
        self.assertTrue(
            Customer.objects.filter(name='HTMX Created Customer').exists()
        )
