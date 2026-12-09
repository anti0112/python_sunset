"""Организации: личный кабинет, роли и проверки доступа."""
from django.db.models import Q

from organizations.models import OrgMember, Organization


def ensure_personal_org(user):
    org = Organization.objects.filter(owner=user, is_personal=True).first()
    if org is None:
        org = Organization.objects.create(
            owner=user, name=f"Кабинет {user.nick}", is_personal=True,
            plan="pilot", status="active",
        )
    OrgMember.objects.get_or_create(
        org=org, user=user, defaults={"role": "owner", "status": "active"}
    )
    return org


def memberships(user):
    if not user or not user.is_authenticated:
        return OrgMember.objects.none()
    return OrgMember.objects.filter(user=user, status="active").select_related("org")


def manage_org_ids(user):
    return set(
        memberships(user).filter(role__in=("owner", "teacher"))
        .values_list("org_id", flat=True)
    )


def can_manage_org(user, org):
    if not user or not user.is_authenticated:
        return False
    if org.owner_id == user.id:
        return True
    return OrgMember.objects.filter(
        org=org, user=user, status="active", role__in=("owner", "teacher")
    ).exists()
