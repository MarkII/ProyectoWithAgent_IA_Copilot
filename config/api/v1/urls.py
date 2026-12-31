from django.urls import include, path

urlpatterns = []

urlpatterns += [
    path('', include('apps.customers.urls')),
    path('', include('apps.projects.urls')),
]
