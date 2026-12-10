"""Организации репетиторов и роли команды."""
from django.conf import settings
from django.db import models
from django.db.models import Q

from core.utils import now_iso

ROLES = {"owner": "Владелец", "teacher": "Преподаватель", "assistant": "Помощник"}
MANAGER_ROLES = ("owner", "teacher")
PLAN_LIMITS = {
    "pilot": {"label": "Пилот", "teachers": 5, "classes": 10, "students": 200},
    "pro": {"label": "Pro", "teachers": 15, "classes": 60, "students": 800},
    "studio": {"label": "Studio", "teachers": 30, "classes": 200, "students": 3000},
}


class Organization(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True, null=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_orgs", db_column="owner_id"
    )
    plan = models.CharField(max_length=20, default="pilot")
    is_personal = models.BooleanField(default=True)
    status = models.CharField(max_length=20, default="active")
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "organizations"
        constraints = [
            models.UniqueConstraint(fields=["owner"], condition=Q(is_personal=True), name="uniq_personal_org"),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.created_at:
            self.created_at = now_iso()
        super().save(*args, **kwargs)


class OrgMember(models.Model):
    org = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="members", db_column="org_id")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="org_memberships", db_column="user_id"
    )
    role = models.CharField(max_length=20, default="teacher")
    status = models.CharField(max_length=20, default="active")
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "org_members"
        constraints = [models.UniqueConstraint(fields=["org", "user"], name="uniq_org_member")]

    def __str__(self):
        return f"{self.user} @ {self.org} ({self.role})"

    @property
    def role_label(self):
        return ROLES.get(self.role, self.role)

    @property
    def can_manage(self):
        return self.role in MANAGER_ROLES
