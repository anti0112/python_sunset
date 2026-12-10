"""Личная библиотека преподавателя: курсы, уроки и блоки.

Системные курсы живут без организации (org_id IS NULL) и доступны всем.
Курсы преподавателя привязаны к организации, имеют владельца и видимость:
  private — только владелец и владелец организации;
  org     — все преподаватели организации;
  public  — все пользователи (ставится администратором/каталогом).
"""
import html
import re
import secrets
import time
from html.parser import HTMLParser

from django.db.models import Max

from classrooms.models import ClassroomAssignment
from learning.models import Attempt, Course, DIFFICULTIES, Lesson, Progress, VISIBILITIES
from organizations.models import MANAGER_ROLES, OrgMember, Organization
from organizations.services import ensure_personal_org, memberships

MAX_LESSON_BLOCKS = 80
MAX_BLOCK_CHARS = 60_000

ALLOWED_TAGS = {
    "p", "b", "strong", "i", "em", "code", "br", "ul", "ol", "li", "h3", "h4",
    "blockquote", "span", "div", "pre", "a", "table", "thead", "tbody", "tr", "th", "td",
}
VOID_TAGS = {"br"}
DROP_CONTENT_TAGS = {"script", "style", "iframe", "object", "embed", "template"}
ALLOWED_ATTRS = {
    "a": {"href"}, "span": {"class"}, "div": {"class"},
    "code": {"class"}, "pre": {"class"}, "table": {"class"},
    "th": {"class"}, "td": {"class"},
}
SAFE_CLASS = re.compile(r"^[A-Za-z0-9 _-]{0,120}$")
SAFE_HREF = re.compile(r"^(https?://|mailto:|#|/|\.{0,2}/)[^\s\"'<>]*$", re.I)


class _Sanitizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in DROP_CONTENT_TAGS:
            self.skip += 1
            return
        if self.skip or tag not in ALLOWED_TAGS:
            return
        clean = []
        for name, value in attrs:
            name = (name or "").lower()
            if name not in ALLOWED_ATTRS.get(tag, set()):
                continue
            value = str(value or "").strip()
            if name == "href":
                if not SAFE_HREF.match(value):
                    continue
                clean.append((name, value))
            elif name == "class":
                if not SAFE_CLASS.match(value):
                    continue
                clean.append((name, value))
        if tag == "a":
            clean.append(("rel", "noopener noreferrer nofollow"))
        self.out.append("<" + tag + ("".join(f' {k}="{html.escape(v, quote=True)}"' for k, v in clean)) + ">")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag.lower() not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in DROP_CONTENT_TAGS:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip or tag not in ALLOWED_TAGS or tag in VOID_TAGS:
            return
        self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(html.escape(data, quote=False))

    def result(self):
        return "".join(self.out)


def sanitize_html(value):
    parser = _Sanitizer()
    try:
        parser.feed(str(value or "")[:MAX_BLOCK_CHARS])
        parser.close()
        return parser.result().strip()
    except Exception:
        return ""


def _text(value, limit):
    s = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    s = re.sub(r"[ \t]{2,}", " ", s).strip()
    return s[:limit]


def _code(value, limit):
    s = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    return s[:limit]


def _strings(value, limit=20, each=200):
    if not isinstance(value, list):
        return []
    return [_text(x, each) for x in value[:limit] if str(x or "").strip()]


def _html_strings(value, limit=20):
    if not isinstance(value, list):
        return []
    return [sanitize_html(x) for x in value[:limit] if str(x or "").strip()]


def normalize_blocks(raw):
    if not isinstance(raw, list):
        return None, "Блоки урока должны быть списком"
    if len(raw) > MAX_LESSON_BLOCKS:
        return None, f"В уроке максимум {MAX_LESSON_BLOCKS} блоков"
    out = []
    for i, item in enumerate(raw):
        block = _normalize_block(item, i)
        if block:
            out.append(block)
    return out, None


def _normalize_block(raw, index):
    if not isinstance(raw, dict):
        return None
    kind = str(raw.get("type") or "")
    data = raw.get("data") if isinstance(raw.get("data"), dict) else {}
    bid = str(raw.get("id") or "")
    if not re.match(r"^[A-Za-z0-9_-]{1,40}$", bid):
        bid = f"b{index + 1}-{secrets.token_hex(2)}"
    if kind == "heading":
        return {"id": bid, "type": kind, "data": {
            "chapter": _text(data.get("chapter"), 40) or f"ШАГ {index + 1}",
            "title": _text(data.get("title"), 140) or "Новый раздел",
            "icon": _text(data.get("icon"), 8) or "📌",
        }}
    if kind == "text":
        content = sanitize_html(data.get("content"))
        if not content:
            return None
        return {"id": bid, "type": kind, "data": {"content": content}}
    if kind == "code":
        code = _code(data.get("code"), 8000)
        if not code.strip():
            return None
        return {"id": bid, "type": kind, "data": {
            "title": _text(data.get("title"), 120),
            "code": code,
            "note": _text(data.get("note"), 400),
        }}
    if kind == "quiz_choice":
        options = _html_strings(data.get("options"), 8)
        if len(options) < 2:
            return None
        try:
            correct = int(data.get("correctIdx") or 0)
        except (TypeError, ValueError):
            correct = 0
        return {"id": bid, "type": kind, "data": {
            "question": sanitize_html(data.get("question")) or "Вопрос",
            "options": options,
            "correctIdx": max(0, min(len(options) - 1, correct)),
            "successMsg": _text(data.get("successMsg"), 240) or "Верно!",
            "errorMsg": _text(data.get("errorMsg"), 240) or "Попробуй ещё раз.",
        }}
    if kind == "quiz_input":
        answer = _text(data.get("answer"), 200)
        if not answer:
            return None
        accept = _strings(data.get("accept"), 12, 200)
        if answer not in accept:
            accept.insert(0, answer)
        return {"id": bid, "type": kind, "data": {
            "question": sanitize_html(data.get("question")) or "Введи ответ",
            "answer": answer,
            "accept": accept,
            "hint": _text(data.get("hint"), 240),
            "successMsg": _text(data.get("successMsg"), 240) or "Верно!",
            "errorMsg": _text(data.get("errorMsg"), 240) or "Попробуй ещё раз.",
        }}
    if kind == "quiz_multi":
        options = _html_strings(data.get("options"), 8)
        if len(options) < 2:
            return None
        idxs = []
        for x in data.get("correctIdxs") or []:
            try:
                n = int(x)
            except (TypeError, ValueError):
                continue
            if 0 <= n < len(options) and n not in idxs:
                idxs.append(n)
        if not idxs:
            idxs = [0]
        return {"id": bid, "type": kind, "data": {
            "question": sanitize_html(data.get("question")) or "Выбери верные варианты",
            "options": options,
            "correctIdxs": idxs,
            "successMsg": _text(data.get("successMsg"), 240) or "Верно!",
            "errorMsg": _text(data.get("errorMsg"), 240) or "Попробуй ещё раз.",
        }}
    return None


# ---------------------------------------------------------------- доступ
def role_for(user, org_id):
    if not user or not user.is_authenticated or not org_id:
        return None
    row = OrgMember.objects.filter(
        org_id=org_id, user=user, status="active"
    ).values_list("role", flat=True).first()
    return row


def can_view(user, course):
    if not course:
        return False
    if not course.org_id:
        return bool(course.published)
    if user and user.is_authenticated and course.owner_id == user.id:
        return True
    role = role_for(user, course.org_id)
    vis = course.visibility or "public"
    if vis == "private":
        return role == "owner"
    if vis == "org":
        return role is not None
    return True


def can_manage(user, course):
    if not course or not course.org_id:
        return False
    if user and user.is_authenticated and course.owner_id == user.id:
        return True
    return role_for(user, course.org_id) in MANAGER_ROLES


def _owner_payload(course):
    if not course.owner_id:
        return None
    return {"id": course.owner_id, "nick": course.owner.nick, "avatar": course.owner.avatar}


def _org_payload(course):
    if not course.org_id:
        return None
    return {"id": course.org_id, "name": course.org.name}


def card(course, user):
    lessons = course.lessons.filter(published=True).count()
    vis = course.visibility or "public"
    return {
        "id": course.id, "title": course.title, "icon": course.icon,
        "description": course.description, "difficulty": course.difficulty,
        "visibility": vis, "visibilityLabel": VISIBILITIES.get(vis, "Публичный"),
        "published": bool(course.published), "lessons": lessons,
        "owner": _owner_payload(course), "org": _org_payload(course),
        "sourceId": course.source_course_id,
        "canManage": can_manage(user, course), "canView": can_view(user, course),
        "createdAt": course.created_at, "updatedAt": course.updated_at,
    }


def list_library(user):
    org_ids = list(memberships(user).values_list("org_id", flat=True))
    mine, shared = [], []
    if org_ids:
        rows = Course.objects.filter(org_id__in=org_ids).select_related(
            "owner", "org"
        ).order_by("-updated_at", "-id")
        for row in rows:
            if not can_view(user, row):
                continue
            (mine if row.owner_id == user.id else shared).append(card(row, user))
    system = [
        card(row, user)
        for row in Course.objects.filter(org__isnull=True, published=True)
        .select_related("owner", "org").order_by("order_idx", "id")
    ]
    creatable = [
        {
            "id": m.org_id, "name": m.org.name, "plan": m.org.plan,
            "isPersonal": m.org.is_personal, "role": m.role, "canManage": True,
        }
        for m in memberships(user).select_related("org")
        if m.role in MANAGER_ROLES and m.org.status == "active"
    ]
    return {
        "mine": mine, "shared": shared, "system": system, "orgs": creatable,
        "visibilities": [{"key": k, "label": v} for k, v in VISIBILITIES.items() if k != "public"],
        "difficulties": [{"key": k, "label": v} for k, v in DIFFICULTIES.items()],
    }


def get_course(user, cid):
    try:
        row = Course.objects.select_related("owner", "org").filter(id=int(cid)).first()
    except (TypeError, ValueError):
        row = None
    if not row:
        return None, "Курс не найден"
    if not can_view(user, row):
        return None, "Нет доступа к этому курсу"
    lessons = []
    for lesson in row.lessons.order_by("order_idx", "id"):
        lessons.append({
            "id": lesson.id, "title": lesson.title, "icon": lesson.icon,
            "description": lesson.description, "difficulty": lesson.difficulty,
            "published": bool(lesson.published), "orderIdx": lesson.order_idx,
            "blocks": lesson.blocks or [],
        })
    return {
        "course": card(row, user), "lessons": lessons,
        "canManage": can_manage(user, row),
    }, None


def assignable_courses(user):
    return [
        row for row in Course.objects.filter(published=True).select_related("owner", "org")
        .order_by("order_idx", "id")
        if can_view(user, row)
    ]


def catalog_courses():
    return Course.objects.filter(published=True).filter(
        org__isnull=True
    ) | Course.objects.filter(published=True, visibility="public")


def _check_org(user, org_id):
    if org_id in (None, "", 0):
        org = ensure_personal_org(user)
        org_id = org.id
    try:
        org_id = int(org_id)
    except (TypeError, ValueError):
        return None, "Организация не найдена"
    if role_for(user, org_id) not in MANAGER_ROLES:
        return None, "Нельзя добавлять материалы в эту организацию"
    if not Organization.objects.filter(id=org_id, status="active").exists():
        return None, "Организация в архиве"
    return org_id, None


def _unique_slug(user):
    return f"u{user.id}-{int(time.time())}-{secrets.token_hex(2)}"


def create(user, data):
    if getattr(user, "is_guest", False):
        return None, "Материалы доступны только зарегистрированным пользователям"
    org_id, err = _check_org(user, data.get("orgId"))
    if err:
        return None, err
    title = _text(data.get("title"), 100)
    if len(title) < 3:
        return None, "Название курса — минимум 3 символа"
    vis = data.get("visibility") if data.get("visibility") in ("private", "org") else "private"
    icon = _text(data.get("icon"), 8) or "📘"
    desc = _text(data.get("description"), 600)
    diff = data.get("difficulty") if data.get("difficulty") in DIFFICULTIES else "EASY"
    order = (Course.objects.filter(org_id=org_id).aggregate(n=Max("order_idx"))["n"] or 0) + 1
    course = Course.objects.create(
        slug=_unique_slug(user), title=title, icon=icon, description=desc,
        difficulty=diff, required_level=int(data.get("requiredLevel") or 1),
        order_idx=order, published=True, org_id=org_id, owner=user,
        visibility=vis,
    )
    return {"course": card(course, user)}, None


def update(user, cid, data):
    try:
        row = Course.objects.select_related("owner", "org").filter(id=int(cid)).first()
    except (TypeError, ValueError):
        row = None
    if not row:
        return None, "Курс не найден"
    if not can_manage(user, row):
        return None, "Редактировать курс может только его автор или преподаватель организации"
    fields = {"title": (100, _text), "icon": (8, _text), "description": (600, _text)}
    for key, (limit, fn) in fields.items():
        if key in data:
            value = fn(data.get(key), limit)
            if key == "title" and len(value) < 3:
                return None, "Название курса — минимум 3 символа"
            setattr(row, key, value)
    if data.get("difficulty") in DIFFICULTIES:
        row.difficulty = data["difficulty"]
    if "visibility" in data and data["visibility"] in ("private", "org"):
        row.visibility = data["visibility"]
    if "published" in data:
        row.published = bool(data["published"])
    row.save()
    res, err = get_course(user, row.id)
    return res, err


def delete(user, cid):
    try:
        row = Course.objects.filter(id=int(cid)).first()
    except (TypeError, ValueError):
        row = None
    if not row:
        return None, "Курс не найден"
    if not can_manage(user, row):
        return None, "Удалить курс может только его автор или преподаватель организации"
    lesson_ids = list(row.lessons.values_list("id", flat=True))
    Progress.objects.filter(lesson_id__in=lesson_ids).delete()
    Attempt.objects.filter(lesson_id__in=lesson_ids).delete()
    ClassroomAssignment.objects.filter(kind="course", ref=str(row.id)).delete()
    row.delete()
    return {"ok": True, "deletedLessons": len(lesson_ids)}, None


def duplicate(user, cid, data):
    try:
        source = Course.objects.select_related("owner", "org").filter(id=int(cid)).first()
    except (TypeError, ValueError):
        source = None
    if not source:
        return None, "Курс не найден"
    if not can_view(user, source):
        return None, "Нет доступа к этому курсу"
    org_id, err = _check_org(user, data.get("orgId"))
    if err:
        return None, err
    title = _text(data.get("title"), 100) or f"{source.title} · копия"
    if len(title) < 3:
        return None, "Название курса — минимум 3 символа"
    vis = data.get("visibility") if data.get("visibility") in ("private", "org") else "private"
    order = (Course.objects.filter(org_id=org_id).aggregate(n=Max("order_idx"))["n"] or 0) + 1
    copy = Course.objects.create(
        slug=_unique_slug(user), title=title, icon=source.icon,
        description=source.description, difficulty=source.difficulty,
        required_level=source.required_level, order_idx=order, published=True,
        org_id=org_id, owner=user, visibility=vis, source_course=source,
    )
    for lesson in source.lessons.order_by("order_idx", "id"):
        Lesson.objects.create(
            course=copy, slug=f"copy-{copy.id}-{lesson.id}", title=lesson.title,
            icon=lesson.icon, description=lesson.description, difficulty=lesson.difficulty,
            order_idx=lesson.order_idx, blocks=lesson.blocks, published=lesson.published,
        )
    res, err = get_course(user, copy.id)
    return res, err


# ---------------------------------------------------------------- уроки
def add_lesson(user, cid, data):
    try:
        row = Course.objects.filter(id=int(cid)).first()
    except (TypeError, ValueError):
        row = None
    if not row:
        return None, "Курс не найден"
    if not can_manage(user, row):
        return None, "Добавлять уроки может только автор курса или преподаватель организации"
    title = _text(data.get("title"), 120)
    if len(title) < 2:
        return None, "Название урока — минимум 2 символа"
    icon = _text(data.get("icon"), 8) or "📖"
    desc = _text(data.get("description"), 400)
    diff = data.get("difficulty") if data.get("difficulty") in DIFFICULTIES else "EASY"
    order = (Lesson.objects.filter(course=row).aggregate(n=Max("order_idx"))["n"] or 0) + 1
    lesson = Lesson.objects.create(
        course=row, slug=f"lesson-{row.id}-{int(time.time())}", title=title,
        icon=icon, description=desc, difficulty=diff, order_idx=order, blocks=[],
        published=True,
    )
    return {"id": lesson.id, "title": title}, None


def update_lesson(user, lid, data):
    try:
        row = Lesson.objects.select_related("course").filter(id=int(lid)).first()
    except (TypeError, ValueError):
        row = None
    if not row:
        return None, "Урок не найден"
    if not can_manage(user, row.course):
        return None, "Редактировать урок может только автор курса или преподаватель организации"
    for key, limit in (("title", 120), ("icon", 8), ("description", 400)):
        if key in data:
            value = _text(data.get(key), limit)
            if key == "title" and len(value) < 2:
                return None, "Название урока — минимум 2 символа"
            setattr(row, key, value)
    if data.get("difficulty") in DIFFICULTIES:
        row.difficulty = data["difficulty"]
    if "published" in data:
        row.published = bool(data["published"])
    if "blocks" in data:
        blocks, err = normalize_blocks(data.get("blocks"))
        if err:
            return None, err
        row.blocks = blocks
    row.save()
    return {"ok": True, "id": row.id}, None


def delete_lesson(user, lid):
    try:
        row = Lesson.objects.select_related("course").filter(id=int(lid)).first()
    except (TypeError, ValueError):
        row = None
    if not row:
        return None, "Урок не найден"
    if not can_manage(user, row.course):
        return None, "Удалить урок может только автор курса или преподаватель организации"
    Progress.objects.filter(lesson=row).delete()
    Attempt.objects.filter(lesson=row).delete()
    row.delete()
    return {"ok": True, "id": lid}, None
