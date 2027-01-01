from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.views.generic import ListView

from apps.accounts.permissions import IsInternalBusinessUser
from apps.customers.models import Customer


class InternalBusinessUserRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return IsInternalBusinessUser().has_permission(self.request, self)


class CustomerListView(InternalBusinessUserRequiredMixin, ListView):
    model = Customer
    template_name = 'customers/customer_list.html'
    context_object_name = 'customers'

    def get_queryset(self):
        return Customer.objects.order_by('name', 'pk')


class CustomerSearchView(InternalBusinessUserRequiredMixin, ListView):
    model = Customer
    template_name = 'customers/_customer_results.html'
    context_object_name = 'customers'

    def get_queryset(self):
        queryset = Customer.objects.order_by('name', 'pk')
        query = self.request.GET.get('q', '').strip()
        if query:
            queryset = queryset.filter(
                Q(name__icontains=query) | Q(email__icontains=query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['query'] = self.request.GET.get('q', '').strip()
        return context
