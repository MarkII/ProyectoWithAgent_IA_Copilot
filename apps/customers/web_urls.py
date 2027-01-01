from django.urls import path

from apps.customers.web_views import CustomerListView, CustomerSearchView


app_name = 'customer_web'

urlpatterns = [
    path('', CustomerListView.as_view(), name='list'),
    path('search/', CustomerSearchView.as_view(), name='search'),
]
