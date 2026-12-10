"""URL тарифов и подписок."""
from django.urls import path

from . import api, views

urlpatterns = [
    path("tariffs/", views.tariffs_page, name="tariffs"),
    path("api/billing", api.index, name="api_billing"),
    path("api/billing/change", api.change, name="api_billing_change"),
]
