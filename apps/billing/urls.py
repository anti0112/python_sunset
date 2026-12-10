"""URL тарифов, счетов и оплаты."""
from django.urls import path

from . import api, views

urlpatterns = [
    path("tariffs/", views.tariffs_page, name="tariffs"),
    path("tariffs/checkout/<int:invoice_id>/", views.checkout_page, name="billing_checkout"),
    path("tariffs/checkout/<int:invoice_id>/pay/", views.checkout_pay, name="billing_checkout_pay"),
    path("tariffs/checkout/<int:invoice_id>/cancel/", views.checkout_cancel, name="billing_checkout_cancel"),
    path("api/billing", api.index, name="api_billing"),
    path("api/billing/change", api.change, name="api_billing_change"),
]
