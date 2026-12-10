"""Сервисы админки: статистика, CRUD курсов/уроков, экспорт и импорт."""
import json
import time

from django.db import transaction
from django.db.models import Count, ExpressionWrapper, F, FloatField, Q

from accounts.models import User
from accounts.services import level_info
from analytics.models import ReviewItem
from career.models import ProjectSubmission
from classrooms.models import Classroom, ClassroomAssignment, ClassroomMember
from community.models import Comment, Report
from core.utils import now_iso
from exams.models import ExamAttempt
from gamification.services import raid_payload
from learning.models import Attempt, Course, Lesson, Progress
from organizations.models import OrgMember, Organization


# ------------------------------------------------------------------ stats
def stats():
    return {
        "users": User.objects.count(),
        "guests": User.objects.filter(is_guest=True).count(),
        "courses": Course.objects.count(),
        "lessons": Lesson.objects.count(),
        "blocks": sum(len(lesson.blocks or []) for lesson in Lesson.objects.only("blocks")),
        "attempts": Attempt.objects.count(),
        "correct": Attempt.objects.filter(correct=True).count(),
        "completed": Progress.objects.filter(completed=True).count(),
        "runs": sum(int((c or {}).get("runs", 0)) for c in User.objects.values_list("counters", flat=True)),
        "examAttempts": ExamAttempt.objects.count(),
        "reviewItems": ReviewItem.objects.count(),
        "projectSubs": ProjectSubmission.objects.count(),
        "comments": Comment.objects.filter(hidden=False).count(),
        "reports": Report.objects.filter(status="open").count(),
        "classrooms": Classroom.objects.count(),
        "classMembers": ClassroomMember.objects.count(),
        "classAssignments": ClassroomAssignment.objects.count(),
        "organizations": Organization.objects.count(),
        "orgTeachers": OrgMember.objects.filter(
            status="active", role__in=("owner", "teacher")
        ).count(),
    }


def dashboard(user):
    stats_row = stats()

    popular = []
    rows = (
        Attempt.objects.values("lesson_id")
        .annotate(cnt=Count("id"))
        .order_by("-cnt")[:6]
    )
    lessons = Lesson.objects.in_bulk([row["lesson_id"] for row in rows])
    for row in rows:
        lesson = lessons.get(row["lesson_id"])
        if lesson:
            popular.append({"title": lesson.title, "icon": lesson.icon, "cnt": row["cnt"]})

    hard_qs = (
        Attempt.objects.values("lesson_id", "block_id", "kind")
        .annotate(total=Count("id"), fails=Count("id", filter=Q(correct=False)))
        .filter(total__gte=2)
    )
    scored = sorted(hard_qs, key=lambda row: row["fails"] / row["total"], reverse=True)[:6]
    hard_lessons = Lesson.objects.in_bulk([row["lesson_id"] for row in scored])
    hard = [
        {
            "title": hard_lessons[row["lesson_id"]].title if row["lesson_id"] in hard_lessons else "—",
            "block_id": row["block_id"], "kind": row["kind"],
            "total": row["total"], "fails": row["fails"],
        }
        for row in scored
    ]

    recent = [
        {
            "id": u.id, "nick": u.nick, "avatar": u.avatar, "xp": u.xp, "gold": u.gold,
            "is_admin": u.is_admin, "is_guest": u.is_guest, "created_at": u.created_at,
        }
        for u in User.objects.order_by("-id")[:12]
    ]
    return {
        "stats": stats_row, "popular": popular, "hardBlocks": hard,
        "recentUsers": recent, "raid": raid_payload(user),
    }


# ------------------------------------------------------------------ курсы
def course_payload(course, user):
    lessons = course.lessons.filter(published=True)
    total = lessons.count()
    done = (
        Progress.objects.filter(user=user, lesson__in=lessons, completed=True).count()
        if user
        else 0
    )
    return {
        "id": course.id, "slug": course.slug, "title": course.title, "icon": course.icon,
        "description": course.description, "difficulty": course.difficulty,
        "requiredLevel": course.required_level, "orderIdx": course.order_idx,
        "lessonsCount": total, "completedCount": done,
        "pct": round(done / total * 100) if total else 0,
        "locked": bool(user and level_info(user.xp)["level"] < course.required_level),
        "createdAt": course.created_at, "updatedAt": course.updated_at,
        "published": bool(course.published), "orgId": course.org_id,
        "ownerId": course.owner_id, "visibility": course.visibility or "public",
        "sourceId": course.source_course_id,
    }


def course_list(user):
    return [
        course_payload(course, user)
        for course in Course.objects.order_by("order_idx", "id")
    ]


def _unique_slug(prefix):
    base = f"{prefix}-{int(time.time())}"
    slug, n = base, 1
    while Course.objects.filter(slug=slug).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


def course_create(user, data):
    title = str(data.get("title") or "").strip()
    if not title:
        raise ValueError("Название обязательно")
    order_idx = (Course.objects.order_by("-order_idx").values_list("order_idx", flat=True).first() or 0) + 1
    course = Course.objects.create(
        slug=_unique_slug("course"), title=title, icon=data.get("icon") or "📚",
        description=data.get("description") or "", difficulty=data.get("difficulty") or "EASY",
        required_level=int(data.get("requiredLevel") or 1), order_idx=order_idx,
        published=bool(int(data.get("published", 1))), visibility="public",
        created_at=now_iso(), updated_at=now_iso(),
    )
    return {"id": course.id}


COURSE_FIELDS = {
    "title": "title", "icon": "icon", "description": "description",
    "difficulty": "difficulty", "requiredLevel": "required_level",
    "orderIdx": "order_idx", "published": "published",
}
COURSE_NUMERIC = {"required_level", "order_idx", "published"}


def course_update(course_id, data):
    course = Course.objects.filter(id=course_id).first()
    if course is None:
        raise LookupError("Курс не найден")
    changed = False
    for key, attr in COURSE_FIELDS.items():
        if key in data:
            value = data[key]
            if attr in COURSE_NUMERIC:
                value = int(bool(value)) if attr == "published" else int(value or 0)
            setattr(course, attr, value)
            changed = True
    if changed:
        course.save()
    return {"ok": True}


def course_delete(course_id):
    course = Course.objects.filter(id=course_id).first()
    if course is None:
        raise LookupError("Курс не найден")
    lesson_ids = list(course.lessons.values_list("id", flat=True))
    Progress.objects.filter(lesson_id__in=lesson_ids).delete()
    Attempt.objects.filter(lesson_id__in=lesson_ids).delete()
    course.delete()
    return {"ok": True, "deletedLessons": len(lesson_ids)}


# ------------------------------------------------------------------ уроки
def lesson_list(course_id=None):
    rows = Lesson.objects.select_related("course").order_by("course_id", "order_idx", "id")
    if course_id:
        rows = rows.filter(course_id=int(course_id))
    out = []
    for lesson in rows:
        blocks = list(lesson.blocks or [])
        out.append({
            "id": lesson.id, "title": lesson.title, "icon": lesson.icon,
            "courseId": lesson.course_id,
            "courseTitle": lesson.course.title if lesson.course_id else None,
            "difficulty": lesson.difficulty, "orderIdx": lesson.order_idx,
            "description": lesson.description, "published": bool(lesson.published),
            "blocksCount": len(blocks),
            "quizCount": sum(1 for b in blocks if str(b.get("type") or "").startswith("quiz_")),
            "monsterCount": sum(1 for b in blocks if b.get("type") == "monster"),
            "updatedAt": lesson.updated_at,
        })
    return out


def lesson_get(lesson_id):
    lesson = Lesson.objects.select_related("course").filter(id=lesson_id).first()
    if lesson is None:
        raise LookupError("Урок не найден")
    return {
        "id": lesson.id, "title": lesson.title, "icon": lesson.icon,
        "description": lesson.description, "courseId": lesson.course_id,
        "difficulty": lesson.difficulty, "orderIdx": lesson.order_idx,
        "published": bool(lesson.published), "blocks": list(lesson.blocks or []),
    }


def _lesson_slug(course_id, prefix="lesson"):
    base = f"{prefix}-{int(time.time())}"
    slug, n = base, 1
    while Lesson.objects.filter(course_id=course_id, slug=slug).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


def _next_lesson_order(course_id):
    value = (
        Lesson.objects.filter(course_id=course_id)
        .order_by("-order_idx")
        .values_list("order_idx", flat=True)
        .first()
    )
    return (value if value is not None else -1) + 1


def lesson_create(data):
    title = str(data.get("title") or "").strip()
    if not title:
        raise ValueError("Название обязательно")
    course = Course.objects.filter(id=int(data.get("courseId") or 0)).first()
    if course is None:
        raise LookupError("Курс не найден")
    blocks = data.get("blocks") or []
    for i, block in enumerate(blocks):
        if isinstance(block, dict):
            block.setdefault("id", f"b{i + 1}")
    lesson = Lesson.objects.create(
        course=course, slug=_lesson_slug(course.id), title=title,
        icon=data.get("icon") or "📖", description=data.get("description") or "",
        difficulty=data.get("difficulty") or "EASY", order_idx=_next_lesson_order(course.id),
        blocks=blocks, published=bool(int(data.get("published", 1))),
        created_at=now_iso(), updated_at=now_iso(),
    )
    return {"id": lesson.id}


LESSON_FIELDS = {
    "title": "title", "icon": "icon", "description": "description",
    "difficulty": "difficulty", "courseId": "course_id",
    "orderIdx": "order_idx", "published": "published",
}
LESSON_NUMERIC = {"course_id", "order_idx", "published"}


def lesson_update(lesson_id, data):
    lesson = Lesson.objects.filter(id=lesson_id).first()
    if lesson is None:
        raise LookupError("Урок не найден")
    for key, attr in LESSON_FIELDS.items():
        if key in data:
            value = data[key]
            if attr in LESSON_NUMERIC:
                value = int(bool(value)) if attr == "published" else int(value or 0)
            setattr(lesson, attr, value)
    if "blocks" in data:
        blocks = data["blocks"] or []
        for i, block in enumerate(blocks):
            if isinstance(block, dict):
                block.setdefault("id", f"b{i + 1}")
        lesson.blocks = blocks
    lesson.save()
    return {"ok": True}


def lesson_delete(lesson_id):
    lesson = Lesson.objects.filter(id=lesson_id).first()
    if lesson is None:
        raise LookupError("Урок не найден")
    Progress.objects.filter(lesson_id=lesson_id).delete()
    Attempt.objects.filter(lesson_id=lesson_id).delete()
    lesson.delete()
    return {"ok": True}


def lesson_duplicate(lesson_id):
    lesson = Lesson.objects.select_related("course").filter(id=lesson_id).first()
    if lesson is None:
        raise LookupError("Урок не найден")
    copy = Lesson.objects.create(
        course=lesson.course, slug=_lesson_slug(lesson.course_id, "copy"),
        title=lesson.title + " (копия)", icon=lesson.icon, description=lesson.description,
        difficulty=lesson.difficulty, order_idx=lesson.order_idx + 1,
        blocks=json.loads(json.dumps(lesson.blocks or [], ensure_ascii=False)),
        published=False, created_at=now_iso(), updated_at=now_iso(),
    )
    return {"id": copy.id}


# ------------------------------------------------------------------ пользователи
def user_list():
    rows = User.objects.order_by("-id")[:100]
    out = []
    for user in rows:
        out.append({
            "id": user.id, "nick": user.nick, "avatar": user.avatar, "xp": user.xp,
            "gold": user.gold, "level": level_info(user.xp)["level"],
            "isAdmin": user.is_admin, "isGuest": user.is_guest,
            "createdAt": user.created_at,
            "lessons": Progress.objects.filter(user=user, completed=True).count(),
        })
    return out


def user_update(user_id, data):
    user = User.objects.filter(id=user_id).first()
    if user is None:
        raise LookupError("Герой не найден")
    if "isAdmin" in data:
        flag = bool(data["isAdmin"])
        user.is_admin_legacy = flag
        if not flag:
            user.is_staff = False
    if "gold" in data:
        user.gold = max(0, int(data["gold"] or 0))
    if "xp" in data:
        user.xp = max(0, int(data["xp"] or 0))
    user.save()
    return {"ok": True}


# ------------------------------------------------------------------ экспорт/импорт
def export_all():
    courses = [
        {
            "id": c.id, "slug": c.slug, "title": c.title, "icon": c.icon,
            "description": c.description, "difficulty": c.difficulty,
            "required_level": c.required_level, "order_idx": c.order_idx,
            "published": int(c.published), "org_id": c.org_id, "owner_id": c.owner_id,
            "visibility": c.visibility, "source_course_id": c.source_course_id,
            "created_at": c.created_at, "updated_at": c.updated_at,
        }
        for c in Course.objects.order_by("order_idx")
    ]
    lessons = [
        {
            "id": l.id, "course_id": l.course_id, "slug": l.slug, "title": l.title,
            "icon": l.icon, "description": l.description, "difficulty": l.difficulty,
            "order_idx": l.order_idx, "blocks": list(l.blocks or []),
            "published": int(l.published), "created_at": l.created_at,
            "updated_at": l.updated_at,
        }
        for l in Lesson.objects.order_by("course_id", "order_idx")
    ]
    return {"courses": courses, "lessons": lessons, "exportedAt": now_iso()}


@transaction.atomic
def import_payload(data):
    if isinstance(data, str):
        data = json.loads(data)
    payload = data.get("course") or {}
    lessons = data.get("lessons") or ([data["lesson"]] if data.get("lesson") else [])
    if not lessons:
        raise ValueError("В файле нет уроков")

    course_id = payload.get("id")
    if payload.get("title") and not course_id:
        course = Course.objects.create(
            slug=_unique_slug("import"), title=payload["title"],
            icon=payload.get("icon") or "📚", description=payload.get("description") or "",
            difficulty=payload.get("difficulty") or "EASY",
            required_level=int(payload.get("requiredLevel") or 1), order_idx=99,
            published=True, visibility="public", created_at=now_iso(), updated_at=now_iso(),
        )
        course_id = course.id
    if not course_id:
        first = Course.objects.order_by("order_idx").values_list("id", flat=True).first()
        course_id = first
    if not course_id or not Course.objects.filter(id=course_id).exists():
        raise ValueError("Некуда импортировать: создайте курс")

    ids = []
    for index, item in enumerate(lessons):
        blocks = item.get("blocks") or []
        for i, block in enumerate(blocks):
            if isinstance(block, dict):
                block.setdefault("id", f"b{i + 1}")
        lesson = Lesson.objects.create(
            course_id=course_id, slug=_lesson_slug(course_id, "import"),
            title=item.get("title") or "Урок", icon=item.get("icon") or "📖",
            description=item.get("description") or "",
            difficulty=item.get("difficulty") or "EASY", order_idx=50 + index,
            blocks=blocks, published=True, created_at=now_iso(), updated_at=now_iso(),
        )
        ids.append(lesson.id)
    return {"ok": True, "courseId": course_id, "lessonIds": ids}


def reseed():
    from io import StringIO

    from django.core.management import call_command

    call_command("seed_content", force=True, stdout=StringIO())
    return {"ok": True, "lessons": Lesson.objects.count()}
