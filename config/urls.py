from django.contrib import admin
from django.contrib.auth.views import LoginView
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path(
        'accounts/login/',
        LoginView.as_view(
            template_name='registration/login.html',
            next_page='customer_web:list',
        ),
        name='login',
    ),
    path('web/customers/', include('apps.customers.web_urls')),
    path('web/projects/', include('apps.projects.web_urls')),
    path('api/v1/', include('config.api.v1.urls')),
]
