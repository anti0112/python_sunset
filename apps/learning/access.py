"""Доступ к курсам и урокам."""
from django.db.models import Q

from organizations.models import OrgMember


def _org_ids(user):
    if not user or not user.is_authenticated:
        return []
    return list(
        OrgMember.objects.filter(user=user, status="active").values_list("org_id", flat=True)
    )


def can_view_course(user, course):
    if course is None:
        return False
    if course.org_id is None:
        return bool(course.published)
    if not user or not user.is_authenticated:
        return course.visibility == "public" and course.published
    if course.owner_id == user.id:
        return True
    org_ids = set(_org_ids(user))
    if course.org_id in org_ids:
        if course.visibility == "public":
            return True
        return OrgMember.objects.filter(
            org_id=course.org_id, user=user, status="active",
            role__in=("owner", "teacher"),
        ).exists() or course.visibility == "org"
    return course.visibility == "public" and course.published


def visible_courses(user):
    """Курсы, доступные для каталога и назначения."""
    from learning.models import Course

    q = Q(org__isnull=True, published=True)
    q |= Q(org__isnull=False, visibility="public", published=True)
    if user and user.is_authenticated:
        q |= Q(owner=user)
        org_ids = _org_ids(user)
        if org_ids:
            q |= Q(org_id__in=org_ids, visibility="org")
            q |= Q(
                org_id__in=OrgMember.objects.filter(
                    user=user, status="active", role__in=("owner", "teacher")
                ).values_list("org_id", flat=True),
                visibility="private",
            )
    return Course.objects.filter(q).distinct()
