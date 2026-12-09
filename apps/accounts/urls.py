"""URL аккаунтов."""
from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("login/submit/", views.login_submit, name="login_submit"),
    path("register/", views.register_submit, name="register"),
    path("guest/", views.guest_submit, name="guest"),
    path("logout/", views.logout_view, name="logout"),
    path("profile/", views.profile, name="profile"),
    path("profile/save/", views.profile_save, name="profile_save"),
    path("api/me", views.me, name="api_me"),
]
