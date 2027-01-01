from django.urls import path

from apps.customers.web_views import (
    CustomerCreateView,
    CustomerEditView,
    CustomerListView,
    CustomerSearchView,
)


app_name = 'customer_web'

urlpatterns = [
    path('', CustomerListView.as_view(), name='list'),
    path('search/', CustomerSearchView.as_view(), name='search'),
    path('create/', CustomerCreateView.as_view(), name='create'),
    path('<int:pk>/edit/', CustomerEditView.as_view(), name='edit'),
]
