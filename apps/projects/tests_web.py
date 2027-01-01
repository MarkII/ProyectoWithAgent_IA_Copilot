from django.contrib.auth.models import Group
from django.test import Client, TestCase
from django.urls import reverse

from apps.accounts.models import User, UserType
from apps.customers.models import Customer, CustomerContact
from apps.projects.models import Project, ProjectStatus
from apps.projects.web_views import project_queryset


class ProjectWebViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        administrators = Group.objects.create(name='administrators')
        sales = Group.objects.create(name='sales')

        cls.administrator = User.objects.create_user(
            username='web-project-administrator',
            password='test-password',
            user_type=UserType.INTERNAL,
        )
        cls.administrator.groups.add(administrators)
        cls.sales_user = User.objects.create_user(
            username='web-project-sales',
            password='test-password',
            user_type=UserType.INTERNAL,
        )
        cls.sales_user.groups.add(sales)
        cls.unassigned_user = User.objects.create_user(
            username='web-project-unassigned',
            password='test-password',
            user_type=UserType.INTERNAL,
        )
        cls.staff_only_user = User.objects.create_user(
            username='web-project-staff-only',
            password='test-password',
            user_type=UserType.INTERNAL,
            is_staff=True,
        )
        cls.inactive_sales_user = User.objects.create_user(
            username='web-project-inactive-sales',
            password='test-password',
            user_type=UserType.INTERNAL,
            is_active=False,
        )
        cls.inactive_sales_user.groups.add(sales)
        cls.external_user = User.objects.create_user(
            username='web-project-external',
            password='test-password',
            user_type=UserType.EXTERNAL,
        )

        cls.customer = Customer.objects.create(name='Northwind Workshop')
        cls.other_customer = Customer.objects.create(name='Contoso Repairs')
        CustomerContact.objects.create(
            customer=cls.customer,
            user=cls.external_user,
        )

        cls.active_project = Project.objects.create(
            name='Northwind Roof Renovation',
            description='Replace the workshop roof.',
            customer=cls.customer,
        )
        cls.archived_project = Project.objects.create(
            name='Archived Northwind Project',
            customer=cls.customer,
            is_archived=True,
        )
        cls.completed_project = cls.create_project_with_status(
            'Completed Contoso Project',
            cls.other_customer,
            ProjectStatus.COMPLETED,
        )
        cls.cancelled_project = cls.create_project_with_status(
            'Cancelled Contoso Project',
            cls.other_customer,
            ProjectStatus.CANCELLED,
        )

    @classmethod
    def create_project_with_status(cls, name, customer, target_status):
        project = Project.objects.create(name=name, customer=customer)
        project.status = target_status
        project.save(update_fields=('status',))
        return project

    def test_anonymous_user_is_redirected_and_authorized_users_can_list(self):
        anonymous_response = self.client.get(reverse('project_web:list'))

        self.assertRedirects(
            anonymous_response,
            f'{reverse("login")}?next={reverse("project_web:list")}',
            fetch_redirect_response=False,
        )

        for user in (self.administrator, self.sales_user):
            with self.subTest(username=user.username):
                self.client.force_login(user)
                response = self.client.get(reverse('project_web:list'))

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'Northwind Roof Renovation')
                self.assertContains(response, 'Northwind Workshop')

    def test_external_unassigned_staff_only_and_inactive_users_are_denied(self):
        for user in (
            self.external_user,
            self.unassigned_user,
            self.staff_only_user,
            self.inactive_sales_user,
        ):
            with self.subTest(username=user.username):
                self.client.force_login(user)
                response = self.client.get(reverse('project_web:list'))

                self.assertIn(response.status_code, (302, 403))

    def test_list_renders_fields_and_archived_indicator(self):
        self.client.force_login(self.sales_user)

        response = self.client.get(reverse('project_web:list'))

        self.assertContains(response, 'Northwind Roof Renovation')
        self.assertContains(response, 'Northwind Workshop')
        self.assertContains(response, 'Replace the workshop roof.')
        self.assertContains(response, 'Activo')
        self.assertContains(response, 'Archivado')
        self.assertContains(response, 'Completado')
        self.assertContains(response, 'Cancelado')

    def test_search_filters_by_project_name_or_customer_name(self):
        self.client.force_login(self.sales_user)
        url = reverse('project_web:search')

        by_project = self.client.get(url, {'q': 'roof renovation'})
        by_customer = self.client.get(url, {'q': 'contoso'})

        self.assertContains(by_project, 'Northwind Roof Renovation')
        self.assertNotContains(by_project, 'Completed Contoso Project')
        self.assertContains(by_customer, 'Completed Contoso Project')
        self.assertContains(by_customer, 'Cancelled Contoso Project')
        self.assertNotContains(by_customer, 'Northwind Roof Renovation')

    def test_project_list_loads_customer_relations_without_n_plus_one(self):
        with self.assertNumQueries(1):
            projects = list(project_queryset())
            customer_names = [project.customer.name for project in projects]

        self.assertEqual(len(customer_names), 4)

    def test_page_navigation_exposes_customer_project_search_and_create_views(self):
        self.client.force_login(self.sales_user)

        response = self.client.get(reverse('project_web:list'))

        self.assertContains(response, 'href="/web/customers/"', html=False)
        self.assertContains(response, 'href="/web/projects/"', html=False)
        self.assertContains(response, 'href="#project-search"', html=False)
        self.assertContains(
            response,
            'hx-get="/web/projects/create/"',
            html=False,
        )
        self.assertContains(
            response,
            f'hx-get="/web/projects/{self.active_project.pk}/edit/"',
            html=False,
        )

    def test_create_and_edit_forms_are_htmx_fragments_without_status_fields(self):
        self.client.force_login(self.administrator)
        create_response = self.client.get(
            reverse('project_web:create'),
            HTTP_HX_REQUEST='true',
        )
        edit_response = self.client.get(
            reverse(
                'project_web:edit',
                kwargs={'pk': self.active_project.pk},
            ),
            HTTP_HX_REQUEST='true',
        )

        for response in (create_response, edit_response):
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, '<form', html=False)
            self.assertContains(response, 'hx-post=', html=False)
            self.assertContains(response, 'name="name"', html=False)
            self.assertContains(response, 'name="description"', html=False)
            self.assertContains(response, 'name="customer"', html=False)
            self.assertNotContains(response, 'name="status"', html=False)
            self.assertNotContains(response, 'name="is_archived"', html=False)
            self.assertNotContains(response, '<!doctype html>', html=False)

    def test_administrators_and_sales_can_create_projects_with_active_defaults(self):
        for user in (self.administrator, self.sales_user):
            with self.subTest(username=user.username):
                self.client.force_login(user)
                response = self.client.post(
                    reverse('project_web:create'),
                    {
                        'name': f'Created by {user.username}',
                        'description': 'Created from web.',
                        'customer': self.other_customer.pk,
                        'status': ProjectStatus.COMPLETED,
                        'is_archived': 'true',
                    },
                    HTTP_HX_REQUEST='true',
                )
                project = Project.objects.get(
                    name=f'Created by {user.username}'
                )

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'hx-swap-oob', html=False)
                self.assertEqual(project.customer, self.other_customer)
                self.assertEqual(project.status, ProjectStatus.ACTIVE)
                self.assertFalse(project.is_archived)

    def test_edit_updates_project_fields_and_customer_but_not_status(self):
        self.client.force_login(self.sales_user)

        response = self.client.post(
            reverse(
                'project_web:edit',
                kwargs={'pk': self.active_project.pk},
            ),
            {
                'name': 'Renamed Roof Project',
                'description': 'Updated description.',
                'customer': self.other_customer.pk,
                'status': ProjectStatus.COMPLETED,
                'is_archived': 'true',
            },
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'hx-swap-oob', html=False)
        self.active_project.refresh_from_db()
        self.assertEqual(self.active_project.name, 'Renamed Roof Project')
        self.assertEqual(
            self.active_project.description,
            'Updated description.',
        )
        self.assertEqual(self.active_project.customer, self.other_customer)
        self.assertEqual(self.active_project.status, ProjectStatus.ACTIVE)
        self.assertFalse(self.active_project.is_archived)

    def test_invalid_project_forms_return_visible_errors_without_saving(self):
        self.client.force_login(self.sales_user)
        create_response = self.client.post(
            reverse('project_web:create'),
            {'name': '', 'description': '', 'customer': ''},
            HTTP_HX_REQUEST='true',
        )
        edit_response = self.client.post(
            reverse(
                'project_web:edit',
                kwargs={'pk': self.active_project.pk},
            ),
            {
                'name': 'Should not save',
                'description': '',
                'customer': '999999',
            },
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(create_response.status_code, 200)
        self.assertContains(create_response, 'This field is required.')
        self.assertEqual(edit_response.status_code, 200)
        self.assertContains(edit_response, 'Select a valid choice.')
        self.active_project.refresh_from_db()
        self.assertEqual(
            self.active_project.name,
            'Northwind Roof Renovation',
        )

    def test_only_active_projects_show_state_actions_with_confirmation(self):
        self.client.force_login(self.sales_user)

        response = self.client.get(reverse('project_web:list'))

        self.assertContains(
            response,
            f'hx-post="/web/projects/{self.active_project.pk}/complete/"',
            html=False,
        )
        self.assertContains(
            response,
            f'hx-post="/web/projects/{self.active_project.pk}/cancel/"',
            html=False,
        )
        self.assertContains(
            response,
            f'hx-post="/web/projects/{self.archived_project.pk}/complete/"',
            html=False,
        )
        self.assertContains(response, 'hx-confirm=', html=False)
        self.assertNotContains(
            response,
            f'hx-post="/web/projects/{self.completed_project.pk}/complete/"',
            html=False,
        )
        self.assertNotContains(
            response,
            f'hx-post="/web/projects/{self.cancelled_project.pk}/cancel/"',
            html=False,
        )

    def test_only_administrators_see_the_archive_action(self):
        self.client.force_login(self.administrator)
        administrator_response = self.client.get(reverse('project_web:list'))

        self.client.force_login(self.sales_user)
        sales_response = self.client.get(reverse('project_web:list'))

        self.assertContains(
            administrator_response,
            f'hx-post="/web/projects/{self.active_project.pk}/archive/"',
            html=False,
        )
        self.assertNotContains(
            sales_response,
            f'hx-post="/web/projects/{self.active_project.pk}/archive/"',
            html=False,
        )

    def test_web_actions_complete_and_cancel_active_projects(self):
        self.client.force_login(self.sales_user)

        completed_response = self.client.post(
            reverse(
                'project_web:complete',
                kwargs={'pk': self.active_project.pk},
            ),
            HTTP_HX_REQUEST='true',
        )
        cancelled_response = self.client.post(
            reverse(
                'project_web:cancel',
                kwargs={'pk': self.archived_project.pk},
            ),
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(completed_response.status_code, 200)
        self.assertContains(completed_response, 'hx-swap-oob', html=False)
        self.assertContains(completed_response, 'completado correctamente')
        self.assertEqual(cancelled_response.status_code, 200)
        self.assertContains(cancelled_response, 'cancelado correctamente')
        self.active_project.refresh_from_db()
        self.archived_project.refresh_from_db()
        self.assertEqual(self.active_project.status, ProjectStatus.COMPLETED)
        self.assertEqual(self.archived_project.status, ProjectStatus.CANCELLED)
        self.assertTrue(self.archived_project.is_archived)

    def test_terminal_projects_cannot_be_reopened_or_transitioned_again(self):
        self.client.force_login(self.administrator)

        completed_response = self.client.post(
            reverse(
                'project_web:cancel',
                kwargs={'pk': self.completed_project.pk},
            ),
            HTTP_HX_REQUEST='true',
        )
        cancelled_response = self.client.post(
            reverse(
                'project_web:complete',
                kwargs={'pk': self.cancelled_project.pk},
            ),
            HTTP_HX_REQUEST='true',
        )

        self.assertContains(
            completed_response,
            'Solo se puede cambiar el estado de un proyecto activo.',
        )
        self.assertContains(
            cancelled_response,
            'Solo se puede cambiar el estado de un proyecto activo.',
        )
        self.completed_project.refresh_from_db()
        self.cancelled_project.refresh_from_db()
        self.assertEqual(self.completed_project.status, ProjectStatus.COMPLETED)
        self.assertEqual(self.cancelled_project.status, ProjectStatus.CANCELLED)

    def test_state_actions_require_authorization_and_post(self):
        anonymous_response = self.client.post(
            reverse(
                'project_web:complete',
                kwargs={'pk': self.active_project.pk},
            )
        )
        self.client.force_login(self.external_user)
        external_response = self.client.post(
            reverse(
                'project_web:complete',
                kwargs={'pk': self.active_project.pk},
            )
        )
        self.client.force_login(self.sales_user)
        get_response = self.client.get(
            reverse(
                'project_web:complete',
                kwargs={'pk': self.active_project.pk},
            )
        )

        self.assertEqual(anonymous_response.status_code, 302)
        self.assertEqual(external_response.status_code, 403)
        self.assertEqual(get_response.status_code, 405)

    def test_state_action_requires_csrf_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.sales_user)

        response = csrf_client.post(
            reverse(
                'project_web:complete',
                kwargs={'pk': self.active_project.pk},
            ),
            {'q': ''},
        )

        self.assertEqual(response.status_code, 403)
        self.active_project.refresh_from_db()
        self.assertEqual(self.active_project.status, ProjectStatus.ACTIVE)

    def test_administrator_can_archive_without_deleting_or_changing_status(self):
        self.client.force_login(self.administrator)

        response = self.client.post(
            reverse(
                'project_web:archive',
                kwargs={'pk': self.active_project.pk},
            ),
            {'q': 'Northwind'},
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'hx-swap-oob="outerHTML"', html=False)
        self.assertContains(response, 'archivado correctamente')
        self.active_project.refresh_from_db()
        self.assertTrue(self.active_project.is_archived)
        self.assertEqual(self.active_project.status, ProjectStatus.ACTIVE)
        self.assertTrue(
            Project.objects.filter(pk=self.active_project.pk).exists()
        )
        self.assertContains(response, 'Archivado')

    def test_sales_cannot_archive_projects(self):
        self.client.force_login(self.sales_user)

        response = self.client.post(
            reverse(
                'project_web:archive',
                kwargs={'pk': self.active_project.pk},
            ),
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response.status_code, 403)
        self.active_project.refresh_from_db()
        self.assertFalse(self.active_project.is_archived)

    def test_external_and_anonymous_users_cannot_archive_projects(self):
        url = reverse(
            'project_web:archive',
            kwargs={'pk': self.active_project.pk},
        )
        anonymous_response = self.client.post(url)
        self.client.force_login(self.external_user)
        external_response = self.client.post(url)

        self.assertEqual(anonymous_response.status_code, 302)
        self.assertEqual(external_response.status_code, 403)
        self.active_project.refresh_from_db()
        self.assertFalse(self.active_project.is_archived)

    def test_archive_action_rejects_get_requests(self):
        self.client.force_login(self.administrator)

        response = self.client.get(
            reverse(
                'project_web:archive',
                kwargs={'pk': self.active_project.pk},
            )
        )

        self.assertEqual(response.status_code, 405)
        self.active_project.refresh_from_db()
        self.assertFalse(self.active_project.is_archived)

    def test_archive_action_requires_csrf_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.administrator)

        response = csrf_client.post(
            reverse(
                'project_web:archive',
                kwargs={'pk': self.active_project.pk},
            ),
            {'q': ''},
        )

        self.assertEqual(response.status_code, 403)
        self.active_project.refresh_from_db()
        self.assertFalse(self.active_project.is_archived)
