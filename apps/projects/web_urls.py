from django.urls import path

from apps.projects.web_views import (
    ProjectArchiveView,
    ProjectCancelView,
    ProjectCompleteView,
    ProjectCreateView,
    ProjectEditView,
    ProjectListView,
    ProjectSearchView,
)


app_name = 'project_web'

urlpatterns = [
    path('', ProjectListView.as_view(), name='list'),
    path('search/', ProjectSearchView.as_view(), name='search'),
    path('create/', ProjectCreateView.as_view(), name='create'),
    path('<int:pk>/edit/', ProjectEditView.as_view(), name='edit'),
    path('<int:pk>/complete/', ProjectCompleteView.as_view(), name='complete'),
    path('<int:pk>/cancel/', ProjectCancelView.as_view(), name='cancel'),
    path('<int:pk>/archive/', ProjectArchiveView.as_view(), name='archive'),
]
