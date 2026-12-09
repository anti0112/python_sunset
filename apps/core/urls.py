"""URL ядра."""
from django.urls import path

from . import views

urlpatterns = [
    path("api/health", views.health, name="health"),
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),
]
