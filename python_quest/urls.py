"""Корневые URL Python Quest."""
from django.contrib import admin
from django.urls import include, path

from core import views

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("health/", views.health, name="health"),
    path("api/health", views.health, name="api_health"),
    path("", include("accounts.urls")),
    path("", include("learning.urls")),
    path("tracks/", views.placeholder, {"key": "tracks"}, name="tracks"),
    path("classes/", views.placeholder, {"key": "classes"}, name="classes"),
    path("orgs/", views.placeholder, {"key": "orgs"}, name="orgs"),
    path("library/", views.placeholder, {"key": "library"}, name="library"),
    path("projects/", views.placeholder, {"key": "projects"}, name="projects"),
    path("practice/", views.placeholder, {"key": "practice"}, name="practice"),
    path("errors/", views.placeholder, {"key": "errors"}, name="errors"),
    path("playground/", views.placeholder, {"key": "playground"}, name="playground"),
    path("notifications/", views.placeholder, {"key": "notifications"}, name="notifications"),
]
