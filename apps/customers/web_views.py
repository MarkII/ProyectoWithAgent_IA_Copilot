from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views import View
from django.views.generic import ListView

from apps.accounts.permissions import IsInternalBusinessUser
from apps.customers.forms import CustomerForm
from apps.customers.models import Customer


def customer_queryset(query=''):
    queryset = Customer.objects.order_by('name', 'pk')
    if query:
        queryset = queryset.filter(
            Q(name__icontains=query) | Q(email__icontains=query)
        )
    return queryset


class InternalBusinessUserRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return IsInternalBusinessUser().has_permission(self.request, self)


class CustomerListView(InternalBusinessUserRequiredMixin, ListView):
    model = Customer
    template_name = 'customers/customer_list.html'
    context_object_name = 'customers'

    def get_queryset(self):
        return customer_queryset()


class CustomerSearchView(InternalBusinessUserRequiredMixin, ListView):
    model = Customer
    template_name = 'customers/_customer_results.html'
    context_object_name = 'customers'

    def get_queryset(self):
        return customer_queryset(self.request.GET.get('q', '').strip())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['query'] = self.request.GET.get('q', '').strip()
        return context


class CustomerFormView(InternalBusinessUserRequiredMixin, View):
    def get_query(self):
        return self.request.GET.get('q', self.request.POST.get('q', '')).strip()

    def get_form_action(self, customer):
        if customer:
            return reverse('customer_web:edit', kwargs={'pk': customer.pk})
        return reverse('customer_web:create')

    def render_form(self, form, customer=None):
        return render(
            self.request,
            'customers/_customer_form.html',
            {
                'form': form,
                'customer': customer,
                'form_action': self.get_form_action(customer),
                'form_title': 'Editar cliente' if customer else 'Nuevo cliente',
                'submit_label': 'Guardar cambios' if customer else 'Crear cliente',
                'query': self.get_query(),
            },
        )

    def render_success(self, customer, message):
        return render(
            self.request,
            'customers/_customer_form_success.html',
            {
                'customers': customer_queryset(self.get_query()),
                'query': self.get_query(),
                'success_message': message,
            },
        )


class CustomerCreateView(CustomerFormView):
    def get(self, request: HttpRequest) -> HttpResponse:
        return self.render_form(CustomerForm())

    def post(self, request: HttpRequest) -> HttpResponse:
        form = CustomerForm(request.POST)
        if form.is_valid():
            customer = form.save()
            return self.render_success(
                customer,
                f'Cliente «{customer.name}» creado correctamente.',
            )
        return self.render_form(form)


class CustomerEditView(CustomerFormView):
    def get_customer(self):
        return get_object_or_404(Customer.objects.all(), pk=self.kwargs['pk'])

    def get(self, request: HttpRequest, pk: int) -> HttpResponse:
        customer = self.get_customer()
        return self.render_form(CustomerForm(instance=customer), customer)

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        customer = self.get_customer()
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            customer = form.save()
            return self.render_success(
                customer,
                f'Cliente «{customer.name}» actualizado correctamente.',
            )
        return self.render_form(form, customer)
