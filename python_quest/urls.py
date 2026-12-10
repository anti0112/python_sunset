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
    path("", include("core.urls")),
    path("", include("learning.urls")),
    path("", include("gamification.urls")),
    path("", include("exams.urls")),
    path("", include("career.urls")),
    path("", include("classrooms.urls")),
    path("", include("organizations.urls")),
    path("", include("billing.urls")),
    path("", include("community.urls")),
]
