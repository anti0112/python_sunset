"""Рабочие пространства репетиторов: организации, роли и изоляция данных.

У каждого зарегистрированного пользователя есть личная организация — она
создаётся автоматически и хранит его классы. Репетитор может создать отдельную
организацию, позвать туда других преподавателей и вести классы вместе.

Роли:
  owner     — владелец организации, управляет составом и классами;
  teacher   — преподаватель, ведёт классы организации;
  assistant — помощник, видит классы, но не управляет составом.
"""
import re
import secrets

from django.db.models import Count, Q

from accounts.services import level_info
from classrooms.models import SUBJECTS
from core.utils import now_iso
from organizations.models import (
    MANAGER_ROLES, OrgMember, Organization, PLAN_LIMITS, ROLES,
)

MAX_TEACHERS = 30
MAX_CLASSES = 200
MAX_NAME = 80


def _text(value, limit):
    s = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    s = re.sub(r"[ \t]{2,}", " ", s).strip()
    return s[:limit]


def _slug(name, owner_id):
    base = re.sub(r"[^a-z0-9]+", "-", str(name or "").lower()).strip("-")[:60]
    if not base:
        base = "team"
    slug = f"{base}-{owner_id}"
    while Organization.objects.filter(slug=slug).exists():
        slug = f"{base}-{owner_id}-{secrets.token_hex(2)}"
    return slug


def _org(oid):
    try:
        return Organization.objects.select_related("owner").filter(id=int(oid)).first()
    except (TypeError, ValueError):
        return None


def _member_row(oid, uid):
    return OrgMember.objects.filter(org_id=oid, user_id=uid).first()


def role_for(user, org_id):
    if not user or not getattr(user, "is_authenticated", False) or not org_id:
        return None
    return OrgMember.objects.filter(
        org_id=org_id, user=user, status="active"
    ).values_list("role", flat=True).first()


def is_manager(user, org_id):
    return role_for(user, org_id) in MANAGER_ROLES


def can_manage_org(user, org):
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if org.owner_id == user.id:
        return True
    return OrgMember.objects.filter(
        org=org, user=user, status="active", role__in=MANAGER_ROLES
    ).exists()


def can_manage_class(user, classroom):
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if classroom.owner_id == user.id:
        return True
    return bool(classroom.org_id and role_for(user, classroom.org_id) in MANAGER_ROLES)


def _new_org(name, owner_id, personal=False):
    name = _text(name, MAX_NAME)
    org = Organization.objects.create(
        name=name, slug=_slug(name, owner_id), owner_id=owner_id, plan="pilot",
        is_personal=personal, status="active", created_at=now_iso(),
    )
    OrgMember.objects.create(
        org=org, user_id=owner_id, role="owner", status="active", created_at=now_iso()
    )
    return org.id


def ensure_personal_org(user):
    org = Organization.objects.filter(owner=user, is_personal=True).first()
    if org is None:
        _new_org(f"Кабинет {user.nick}", user.id, personal=True)
        org = Organization.objects.get(owner=user, is_personal=True)
    OrgMember.objects.get_or_create(
        org=org, user=user, defaults={"role": "owner", "status": "active"}
    )
    return org


def memberships(user):
    if not user or not getattr(user, "is_authenticated", False):
        return OrgMember.objects.none()
    return OrgMember.objects.filter(user=user, status="active").select_related("org")


def _plan(org):
    limits = PLAN_LIMITS.get(org.plan or "pilot", PLAN_LIMITS["pilot"])
    return {"key": org.plan or "pilot", **limits}


def _counts(oid):
    from classrooms.models import Classroom, ClassroomMember

    classes = Classroom.objects.filter(org_id=oid, archived=False).count()
    teachers = OrgMember.objects.filter(
        org_id=oid, status="active", role__in=MANAGER_ROLES
    ).count()
    students = ClassroomMember.objects.filter(
        classroom__org_id=oid, classroom__archived=False
    ).values("user_id").distinct().count()
    return {"classes": classes, "teachers": teachers, "students": students}


def usage(oid):
    """Публичный счётчик использования лимитов тарифа."""
    return _counts(oid)


def _summary(org, user):
    role = role_for(user, org.id)
    counts = _counts(org.id)
    plan = _plan(org)
    return {
        "id": org.id, "name": org.name, "slug": org.slug,
        "plan": plan, "isPersonal": bool(org.is_personal),
        "status": org.status, "role": role, "roleLabel": ROLES.get(role, role),
        "canManage": role in MANAGER_ROLES,
        "createdAt": org.created_at, **counts,
    }


def list_for(user):
    if user and getattr(user, "is_authenticated", False) and not getattr(user, "is_guest", False):
        ensure_personal_org(user)
    rows = Organization.objects.filter(
        members__user=user, members__status="active", status="active"
    ).distinct().order_by("-is_personal", "id")
    archived = Organization.objects.filter(
        members__user=user, members__status="active", status="archived"
    ).distinct().order_by("-id")
    return {
        "orgs": [_summary(org, user) for org in rows],
        "archived": [_summary(org, user) for org in archived],
    }


def options():
    return {
        "roles": [{"key": k, "label": v} for k, v in ROLES.items() if k != "owner"],
        "plans": [{"key": k, "label": v["label"], **v} for k, v in PLAN_LIMITS.items()],
    }


def create(user, name, plan="pilot"):
    if getattr(user, "is_guest", False):
        return None, "Организации доступны только зарегистрированным пользователям"
    name = _text(name, MAX_NAME)
    if len(name) < 3:
        return None, "Название организации — минимум 3 символа"
    if plan not in PLAN_LIMITS:
        plan = "pilot"
    org = Organization.objects.create(
        name=name, slug=_slug(name, user.id), owner=user, plan=plan,
        is_personal=False, status="active", created_at=now_iso(),
    )
    OrgMember.objects.create(
        org=org, user=user, role="owner", status="active", created_at=now_iso()
    )
    return get(user, org.id)


def get(user, oid):
    from classrooms.models import Classroom

    org = _org(oid)
    if not org:
        return None, "Организация не найдена"
    role = role_for(user, org.id)
    if not role:
        return None, "Нет доступа к этой организации"
    members = []
    for m in (
        OrgMember.objects.filter(org=org).select_related("user")
        .order_by("created_at")
    ):
        members.append({
            "id": m.user_id, "nick": m.user.nick, "avatar": m.user.avatar,
            "role": m.role, "roleLabel": ROLES.get(m.role, m.role),
            "status": m.status, "joinedAt": m.created_at,
            "level": level_info(m.user.xp or 0)["level"],
            "classes": Classroom.objects.filter(
                org=org, owner_id=m.user_id, archived=False
            ).count(),
        })
    members.sort(key=lambda m: ({"owner": 0, "teacher": 1}.get(m["role"], 2), m["nick"]))
    classes = [{
        "id": c.id, "name": c.name, "subject": c.subject,
        "subjectLabel": SUBJECTS.get(c.subject, "Python"),
        "members": c.members.count(),
        "owner": {"id": c.owner_id, "nick": c.owner.nick, "avatar": c.owner.avatar},
    } for c in Classroom.objects.filter(org=org, archived=False).select_related("owner")]
    counts = _counts(org.id)
    plan = _plan(org)
    over = {
        "teachers": counts["teachers"] > plan["teachers"],
        "classes": counts["classes"] > plan["classes"],
        "students": counts["students"] > plan["students"],
    }
    return {
        "organization": {
            "id": org.id, "name": org.name, "slug": org.slug,
            "plan": plan, "isPersonal": bool(org.is_personal),
            "status": org.status, "createdAt": org.created_at,
            "owner": {"id": org.owner_id, "nick": org.owner.nick, "avatar": org.owner.avatar},
        },
        "role": role, "roleLabel": ROLES.get(role, role),
        "canManage": role in MANAGER_ROLES, "isOwner": role == "owner",
        "members": members, "classes": classes, "counts": counts,
        "limits": plan, "overLimit": over,
    }, None


def update(user, oid, data):
    org = _org(oid)
    if not org:
        return None, "Организация не найдена"
    if role_for(user, org.id) != "owner":
        return None, "Настройки организации доступны только владельцу"
    if "name" in data:
        name = _text(data.get("name"), MAX_NAME)
        if len(name) < 3:
            return None, "Название организации — минимум 3 символа"
        org.name = name
    new_plan = data.get("plan")
    if new_plan in PLAN_LIMITS and new_plan != org.plan:
        from billing.services import sync_plan

        sync_plan(user, org, new_plan, action="org_plan_changed")
    org.save()
    return get(user, org.id)


def _nick(uid):
    from django.contrib.auth import get_user_model

    row = get_user_model().objects.filter(id=uid).values_list("nick", flat=True).first()
    return row or "Учитель"


def add_member(user, oid, nick, role="teacher"):
    from django.contrib.auth import get_user_model
    from community.services import notify

    org = _org(oid)
    if not org:
        return None, "Организация не найдена"
    if role_for(user, org.id) != "owner":
        return None, "Приглашать преподавателей может только владелец"
    if role not in ("teacher", "assistant"):
        return None, "Неизвестная роль"
    nick = _text(nick, 40)
    if not nick:
        return None, "Укажи ник пользователя"
    target = get_user_model().objects.filter(nick__iexact=nick).first()
    if not target:
        return None, "Пользователь с таким ником не найден"
    if target.is_guest:
        return None, "Гостевой аккаунт нельзя добавить в организацию"
    if target.id == user.id:
        return None, "Ты уже владелец организации"
    existing = _member_row(org.id, target.id)
    if existing and existing.status == "active":
        return None, "Этот пользователь уже в организации"
    plan = _plan(org)
    if _counts(org.id)["teachers"] >= min(MAX_TEACHERS, plan["teachers"]):
        return None, f"Достигнут лимит преподавателей тарифа «{plan['label']}»"
    OrgMember.objects.update_or_create(
        org=org, user=target,
        defaults={"role": role, "status": "active", "created_at": now_iso()},
    )
    notify(target.id, "class", "Приглашение в организацию",
           f"{_nick(user.id)} добавил(а) тебя в «{org.name}» как {ROLES[role].lower()}",
           "/classes/")
    return get(user, org.id)


def update_member(user, oid, member_id, role):
    from community.services import notify

    org = _org(oid)
    if not org:
        return None, "Организация не найдена"
    if role_for(user, org.id) != "owner":
        return None, "Менять роли может только владелец"
    if role not in ("teacher", "assistant"):
        return None, "Неизвестная роль"
    member = _member_row(org.id, int(member_id))
    if not member:
        return None, "Участник не найден"
    if member.role == "owner":
        return None, "Роль владельца изменить нельзя"
    member.role = role
    member.save(update_fields=["role"])
    notify(int(member_id), "class", "Роль в организации",
           f"В «{org.name}» твоя роль теперь — {ROLES[role].lower()}", "/classes/")
    return get(user, org.id)


def remove_member(user, oid, member_id):
    from classrooms.models import Classroom
    from community.services import notify

    org = _org(oid)
    if not org:
        return None, "Организация не найдена"
    if role_for(user, org.id) != "owner":
        return None, "Убирать участников может только владелец"
    member = _member_row(org.id, int(member_id))
    if not member:
        return None, "Участник не найден"
    if member.role == "owner":
        return None, "Нельзя убрать владельца организации"
    if Classroom.objects.filter(org=org, owner_id=int(member_id), archived=False).exists():
        return None, "Сначала передай его классы другому преподавателю"
    member.delete()
    notify(int(member_id), "class", "Доступ к организации",
           f"Ты больше не участник «{org.name}»", "/classes/")
    return get(user, org.id)


def transfer_class(user, oid, class_id, new_owner_id):
    from classrooms.models import Classroom
    from community.services import notify

    org = _org(oid)
    if not org:
        return None, "Организация не найдена"
    if role_for(user, org.id) != "owner":
        return None, "Передавать классы может только владелец организации"
    classroom = Classroom.objects.filter(id=int(class_id), org_id=org.id).first()
    if not classroom:
        return None, "Класс не найден в этой организации"
    new_owner_id = int(new_owner_id)
    from django.contrib.auth import get_user_model

    new_owner = get_user_model().objects.filter(id=new_owner_id).first()
    if not new_owner or role_for(new_owner, org.id) not in MANAGER_ROLES:
        return None, "Новый учитель должен быть преподавателем организации"
    old_owner = classroom.owner_id
    classroom.owner_id = new_owner_id
    classroom.save(update_fields=["owner_id"])
    if old_owner != new_owner_id:
        notify(new_owner_id, "class", "Новый класс",
               f"Тебе передали класс «{classroom.name}» в «{org.name}»",
               f"/classes/?id={classroom.id}")
        notify(old_owner, "class", "Класс передан",
               f"Класс «{classroom.name}» теперь ведёт другой преподаватель", "/classes/")
    return get(user, org.id)


def archive(user, oid):
    org = _org(oid)
    if not org:
        return None, "Организация не найдена"
    if role_for(user, org.id) != "owner":
        return None, "Архивировать организацию может только владелец"
    if org.is_personal:
        return None, "Личный кабинет нельзя архивировать"
    org.status = "archived"
    org.save(update_fields=["status"])
    return {"ok": True, "id": org.id}, None


def restore(user, oid):
    org = _org(oid)
    if not org:
        return None, "Организация не найдена"
    if role_for(user, org.id) != "owner":
        return None, "Восстановить организацию может только владелец"
    org.status = "active"
    org.save(update_fields=["status"])
    return get(user, org.id)


def delete(user, oid):
    from classrooms.models import Classroom

    org = _org(oid)
    if not org:
        return None, "Организация не найдена"
    if role_for(user, org.id) != "owner":
        return None, "Удалить организацию может только владелец"
    if org.is_personal:
        return None, "Личный кабинет нельзя удалить"
    if Classroom.objects.filter(org=org).exists():
        return None, "Сначала удали или передай классы организации"
    if OrgMember.objects.filter(org=org).exclude(role="owner").exists():
        return None, "Сначала убери всех участников"
    org.delete()
    return {"ok": True, "id": oid}, None


def user_nick(uid):
    return _nick(uid)


def stats():
    return {
        "organizations": Organization.objects.count(),
        "personalOrgs": Organization.objects.filter(is_personal=True).count(),
        "orgMembers": OrgMember.objects.filter(status="active").count(),
        "orgTeachers": OrgMember.objects.filter(
            status="active", role__in=MANAGER_ROLES
        ).count(),
    }
