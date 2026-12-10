"""Тарифы, подписки организаций и журнал изменений."""
from django.conf import settings
from django.db import models

from core.utils import now_iso


class Plan(models.Model):
    code = models.CharField(max_length=20, unique=True)
    label = models.CharField(max_length=60)
    tagline = models.CharField(max_length=160, blank=True, default="")
    price_monthly = models.PositiveIntegerField(default=0)
    price_yearly = models.PositiveIntegerField(default=0)
    currency = models.CharField(max_length=8, default="RUB")
    teachers = models.PositiveIntegerField(default=1)
    classes = models.PositiveIntegerField(default=1)
    students = models.PositiveIntegerField(default=10)
    features = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    order_idx = models.PositiveIntegerField(default=0)
    created_at = models.CharField(max_length=19, default="")

    class Meta:
        db_table = "billing_plans"
        ordering = ("order_idx", "id")

    def __str__(self):
        return f"{self.label} ({self.code})"


class Subscription(models.Model):
    STATUSES = {
        "active": "Активна",
        "trialing": "Пробный период",
        "canceled": "Отменена",
        "expired": "Истекла",
    }

    org = models.OneToOneField(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="subscription",
    )
    plan_code = models.CharField(max_length=20, default="pilot")
    status = models.CharField(max_length=12, default="active")
    started_at = models.CharField(max_length=19, default="")
    current_period_start = models.DateField(null=True, blank=True)
    current_period_end = models.DateField(null=True, blank=True)
    trial_ends_at = models.DateField(null=True, blank=True)
    canceled_at = models.CharField(max_length=19, blank=True, default="")
    note = models.CharField(max_length=200, blank=True, default="")
    updated_at = models.CharField(max_length=19, default="")

    class Meta:
        db_table = "billing_subscriptions"

    @property
    def status_label(self):
        return self.STATUSES.get(self.status, self.status)

    def __str__(self):
        return f"{self.org_id}: {self.plan_code} ({self.status})"


class Invoice(models.Model):
    STATUSES = {
        "open": "Ожидает оплаты",
        "paid": "Оплачен",
        "canceled": "Отменён",
    }

    org = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="invoices",
    )
    number = models.CharField(max_length=24, unique=True, blank=True, default="")
    plan_code = models.CharField(max_length=20)
    amount = models.PositiveIntegerField(default=0)
    currency = models.CharField(max_length=8, default="RUB")
    period_days = models.PositiveIntegerField(default=30)
    status = models.CharField(max_length=12, default="open")
    provider = models.CharField(max_length=20, default="demo")
    provider_id = models.CharField(max_length=100, blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.CharField(max_length=19, default="")
    paid_at = models.CharField(max_length=19, blank=True, default="")
    note = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        db_table = "billing_invoices"
        ordering = ("-id",)

    @property
    def status_label(self):
        return self.STATUSES.get(self.status, self.status)

    def __str__(self):
        return self.number or f"Invoice {self.pk}"


class BillingEvent(models.Model):
    org = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="billing_events",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    action = models.CharField(max_length=20, default="plan_changed")
    from_plan = models.CharField(max_length=20, blank=True, default="")
    to_plan = models.CharField(max_length=20, blank=True, default="")
    payload = models.JSONField(default=dict, blank=True)
    created_at = models.CharField(max_length=19, default="")

    class Meta:
        db_table = "billing_events"
        ordering = ("-id",)
