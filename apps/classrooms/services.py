"""Классы учителя: группы, задания и прогресс учеников."""
import re
import secrets
from datetime import date, datetime

from accounts.services import level_info
from career.models import Project, Track
from career.services import get_track
from community.services import notify
from core.utils import now_iso
from exams.models import ExamAttempt
from exams.services import catalog as exam_catalog
from learning.library import can_view
from learning.models import Course, Lesson, Progress
from organizations.models import MANAGER_ROLES, Organization, OrgMember
from organizations.services import ensure_personal_org

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_LEN = 6
SUBJECTS = {"python": "Python", "ege": "ЕГЭ", "sql": "SQL", "mixed": "Микс"}
KINDS = {
    "course": "Курс", "lesson": "Урок", "track": "Трек",
    "exam": "Практика ЕГЭ", "project": "Проект",
}
MAX_MEMBERS = 200
MAX_ASSIGNMENTS = 60


def _text(value, limit):
    s = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    s = re.sub(r"[ \t]{2,}", " ", s).strip()
    return s[:limit]


def _new_code():
    from classrooms.models import Classroom

    for _ in range(80):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LEN))
        if not Classroom.objects.filter(code=code).exists():
            return code
    return secrets.token_hex(4).upper()


def _class(cid):
    from classrooms.models import Classroom

    try:
        return Classroom.objects.select_related("org", "owner").filter(id=int(cid)).first()
    except (TypeError, ValueError):
        return None


def _member(cid, uid):
    from classrooms.models import ClassroomMember

    return ClassroomMember.objects.filter(classroom_id=cid, user_id=uid).first()


def role_for(user, org_id):
    if not user or not user.is_authenticated or not org_id:
        return None
    return OrgMember.objects.filter(
        org_id=org_id, user=user, status="active"
    ).values_list("role", flat=True).first()


def can_manage_class(user, classroom):
    if not user or not user.is_authenticated:
        return False
    if classroom.owner_id == user.id:
        return True
    return bool(classroom.org_id and role_for(user, classroom.org_id) in MANAGER_ROLES)


def _owner_class(user, cid):
    row = _class(cid)
    if not row:
        return None, "Класс не найден"
    if not can_manage_class(user, row):
        return None, "Это действие доступно только учителю класса"
    return row, None


def _class_owner(user, cid):
    row = _class(cid)
    if not row:
        return None, "Класс не найден"
    if row.owner_id == user.id:
        return row, None
    if row.org_id and role_for(user, row.org_id) == "owner":
        return row, None
    return None, "Удалить класс может только его учитель или владелец организации"


def _summary(row, user, owner):
    from classrooms.models import ClassroomAssignment, ClassroomMember

    members = ClassroomMember.objects.filter(classroom=row).count()
    assignments = ClassroomAssignment.objects.filter(classroom=row).count()
    is_owner = row.owner_id == user.id
    role = "owner" if is_owner else ("teacher" if owner else "student")
    item = {
        "id": row.id, "name": row.name, "subject": row.subject,
        "subjectLabel": SUBJECTS.get(row.subject, SUBJECTS["python"]),
        "description": row.description, "createdAt": row.created_at,
        "members": members, "assignments": assignments,
        "code": row.code if owner else "",
        "role": role, "canManage": bool(owner), "isOwner": is_owner,
    }
    if row.org_id:
        item["org"] = {"id": row.org_id, "name": row.org.name}
    item["owner"] = {
        "id": row.owner_id, "nick": row.owner.nick, "avatar": row.owner.avatar,
    }
    stats = _class_stats(row)
    if owner:
        item["pct"] = stats["avgPct"]
        item["overdue"] = stats["overdue"]
    else:
        own = stats["byUser"].get(user.id) or {"pct": 0, "done": 0, "total": 0, "overdue": 0}
        item["pct"] = own["pct"]
        item["done"] = own["done"]
        item["total"] = own["total"]
        item["overdue"] = own["overdue"]
    return item


def create(user, name, subject="python", description="", org_id=None):
    from classrooms.models import Classroom

    if getattr(user, "is_guest", False):
        return None, "Классы доступны только зарегистрированным пользователям"
    name = _text(name, 80)
    if len(name) < 3:
        return None, "Название класса — минимум 3 символа"
    subj = subject if subject in SUBJECTS else "python"
    desc = _text(description, 400)
    if org_id not in (None, "", 0):
        try:
            org_id = int(org_id)
        except (TypeError, ValueError):
            return None, "Организация не найдена"
        if role_for(user, org_id) not in MANAGER_ROLES:
            return None, "Нельзя создавать классы в этой организации"
        if not Organization.objects.filter(id=org_id, status="active").exists():
            return None, "Организация в архиве — сначала восстанови её"
    else:
        org_id = ensure_personal_org(user).id
    row = Classroom.objects.create(
        org_id=org_id, owner=user, name=name, subject=subj, description=desc,
        code=_new_code(), archived=False, created_at=now_iso(),
    )
    return get(user, row.id)


def join(user, code):
    from classrooms.models import Classroom, ClassroomMember

    if getattr(user, "is_guest", False):
        return None, "Вступить в класс можно только из аккаунта"
    code = re.sub(r"[^A-Z0-9]", "", str(code or "").upper())
    if len(code) < 4:
        return None, "Введи код класса"
    row = Classroom.objects.filter(code=code, archived=False).first()
    if not row:
        return None, "Класс с таким кодом не найден"
    if row.owner_id == user.id:
        return get(user, row.id)
    if not _member(row.id, user.id):
        if ClassroomMember.objects.filter(classroom=row).count() >= MAX_MEMBERS:
            return None, "В классе уже максимум учеников"
        ClassroomMember.objects.create(classroom=row, user=user, joined_at=now_iso())
        notify(row.owner_id, "class", "Новый ученик в классе",
               f"{user.nick} присоединился к «{row.name}»", f"/classes/?id={row.id}")
    return get(user, row.id)


def list_for(user):
    from classrooms.models import Classroom, ClassroomMember

    managed = Classroom.objects.filter(archived=False).select_related("owner", "org").filter(
        owner=user
    )
    managed_ids = set(managed.values_list("id", flat=True))
    org_ids = set(
        OrgMember.objects.filter(user=user, status="active", role__in=MANAGER_ROLES)
        .values_list("org_id", flat=True)
    )
    if org_ids:
        for row in Classroom.objects.filter(
            archived=False, org_id__in=org_ids
        ).select_related("owner", "org"):
            if row.id not in managed_ids:
                managed = list(managed) + [row]
                managed_ids.add(row.id)
    rows = list(managed) if not isinstance(managed, list) else managed
    joined_rows = (
        Classroom.objects.filter(members__user=user, archived=False)
        .select_related("owner", "org").order_by("-id")
    )
    return {
        "owned": [_summary(r, user, True) for r in rows],
        "joined": [_summary(r, user, False) for r in joined_rows if r.id not in managed_ids],
    }


# ---------------------------------------------------------------- прогресс
def _course_meta(ref, cache):
    key = ("course", str(ref))
    if key in cache:
        return cache[key]
    try:
        row = Course.objects.filter(id=int(ref), published=True).first()
    except (TypeError, ValueError):
        row = None
    if not row:
        cache[key] = None
        return None
    ids = list(row.lessons.filter(published=True).values_list("id", flat=True))
    cache[key] = {
        "title": row.title, "icon": row.icon, "ids": ids,
        "href": f"/courses/{row.id}/",
    }
    return cache[key]


def _project_meta(slug, cache):
    key = ("project", str(slug))
    if key in cache:
        return cache[key]
    row = Project.objects.filter(slug=slug, published=True).first()
    cache[key] = (
        {"title": row.title, "icon": row.icon, "href": f"/projects/{row.slug}/"}
        if row else None
    )
    return cache[key]


def _track_meta(slug, cache):
    key = ("track", str(slug))
    if key in cache:
        return cache[key]
    row = Track.objects.filter(slug=slug, published=True).first()
    cache[key] = (
        {"title": row.title, "icon": row.icon, "href": f"/tracks/{row.slug}/"}
        if row else None
    )
    return cache[key]


def _exam_meta(ege, cache=None):
    try:
        n = int(ege)
    except (TypeError, ValueError):
        return None
    key = ("exam", n)
    if cache is not None and key in cache:
        return cache[key]
    meta = None
    for row in exam_catalog()["numbers"]:
        if int(row["ege"]) == n:
            meta = {"title": row["title"], "href": f"/practice/?number={n}", "label": f"№{n}"}
            break
    if cache is not None:
        cache[key] = meta
    return meta


def _status(done, due_at):
    if done:
        return "done"
    if due_at and due_at < date.today().isoformat():
        return "overdue"
    return "active"


def _progress(assignment, user, cache):
    from classrooms.models import ClassroomAssignment

    kind, ref = assignment.kind, str(assignment.ref)
    title, href, icon = assignment.title, "", "📌"
    if kind == "course":
        meta = _course_meta(ref, cache) if ref.isdigit() else None
        if not meta:
            return {"done": 0, "total": 0, "pct": 0, "status": "missing",
                    "href": "/courses/", "icon": "📚", "title": title}
        title, href, icon = meta["title"], meta["href"], meta["icon"]
        ids = meta["ids"]
        done = Progress.objects.filter(
            user=user, completed=True, lesson_id__in=ids
        ).count() if ids else 0
        total = len(ids)
        pct = round(done / total * 100) if total else 0
        complete = bool(total) and done >= total
    elif kind == "lesson":
        try:
            lesson = Lesson.objects.filter(id=int(ref)).first()
        except (TypeError, ValueError):
            lesson = None
        if not lesson:
            return {"done": 0, "total": 1, "pct": 0, "status": "missing",
                    "href": "/courses/", "icon": "📖", "title": title}
        title = title or lesson.title
        href, icon = f"/lessons/{lesson.id}/", lesson.icon or "📖"
        done = Progress.objects.filter(
            user=user, lesson=lesson, completed=True
        ).exists()
        total, done = 1, 1 if done else 0
        pct = 100 if done else 0
        complete = bool(done)
    elif kind == "track":
        data = get_track(ref, user)
        meta = _track_meta(ref, cache)
        if not data or not meta:
            return {"done": 0, "total": 0, "pct": 0, "status": "missing",
                    "href": "/tracks/", "icon": "🗺️", "title": title}
        title, href, icon = data["track"].title, meta["href"], meta["icon"]
        total, done, pct = data["total"], data["done"], data["pct"]
        complete = bool(total) and pct >= 100
    elif kind == "project":
        meta = _project_meta(ref, cache)
        if not meta:
            return {"done": 0, "total": 1, "pct": 0, "status": "missing",
                    "href": "/projects/", "icon": "🧩", "title": title}
        title, href, icon = meta["title"], meta["href"], meta["icon"]
        project = Project.objects.filter(slug=ref, published=True).first()
        submission = None
        if project:
            submission = project.projectsubmission_set.filter(
                user=user
            ).order_by("-id").first()
        complete = bool(submission and submission.status == "accepted")
        pct = 100 if complete else (60 if submission and submission.status == "review" else 0)
        total, done = 1, 1 if complete else 0
    else:
        meta = _exam_meta(ref, cache)
        try:
            ege = int(ref)
        except (TypeError, ValueError):
            ege = 0
        if not meta:
            return {"done": 0, "total": 0, "pct": 0, "status": "missing",
                    "href": "/practice/", "icon": "🧠", "title": title}
        target = max(1, int(assignment.target or 1))
        qs = ExamAttempt.objects.filter(
            user=user, ege=ege, created_at__gte=assignment.created_at or ""
        )
        correct = qs.filter(correct=True).count()
        attempts = qs.count()
        title = title or f"№{ege} · {meta['title']}"
        href, icon = meta["href"], "🧠"
        total, done = target, min(target, correct)
        pct = min(100, round(correct / target * 100)) if target else 0
        complete = correct >= target
        return {"done": done, "total": total, "pct": pct,
                "status": _status(complete, assignment.due_at), "href": href,
                "icon": icon, "title": title, "attempts": attempts, "correct": correct}
    return {"done": done, "total": total, "pct": pct,
            "status": _status(complete, assignment.due_at), "href": href,
            "icon": icon, "title": title}


def _class_stats(row):
    from classrooms.models import ClassroomAssignment, ClassroomMember

    assignment_rows = list(ClassroomAssignment.objects.filter(classroom=row).order_by("id"))
    member_rows = list(
        ClassroomMember.objects.filter(classroom=row).select_related("user")
        .order_by("joined_at")
    )
    cache = {}
    assignments = [{
        "id": a.id, "kind": a.kind, "kindLabel": KINDS.get(a.kind, a.kind),
        "ref": a.ref, "title": a.title, "note": a.note,
        "target": int(a.target or 1), "dueAt": a.due_at or "",
        "createdAt": a.created_at,
    } for a in assignment_rows]
    members, by_user = [], {}
    total_pairs = done_pairs = overdue_pairs = 0
    for member in member_rows:
        progs = [_progress(a, member.user, cache) for a in assignment_rows]
        done = sum(1 for p in progs if p["status"] == "done")
        overdue = sum(1 for p in progs if p["status"] == "overdue")
        pct = round(sum(p["pct"] for p in progs) / len(progs)) if progs else 0
        total_pairs += len(progs)
        done_pairs += done
        overdue_pairs += overdue
        user = member.user
        item = {
            "id": user.id, "nick": user.nick, "avatar": user.avatar,
            "level": level_info(user.xp)["level"], "xp": user.xp,
            "joinedAt": member.joined_at, "lastActive": user.last_active,
            "pct": pct, "done": done, "total": len(progs), "overdue": overdue,
            "progress": [
                {"assignmentId": assignment_rows[i].id, **p}
                for i, p in enumerate(progs)
            ],
        }
        members.append(item)
        by_user[user.id] = item
    avg = round(sum(m["pct"] for m in members) / len(members)) if members else 0
    return {
        "assignments": assignments, "members": members, "byUser": by_user,
        "avgPct": avg, "done": done_pairs, "total": total_pairs,
        "overdue": overdue_pairs,
    }


def get(user, cid):
    row = _class(cid)
    if not row:
        return None, "Класс не найден"
    manage = can_manage_class(user, row)
    if not manage and not _member(row.id, user.id):
        return None, "Нет доступа к этому классу"
    is_owner = row.owner_id == user.id
    org_role = role_for(user, row.org_id) if row.org_id else None
    stats = _class_stats(row)
    base = {
        "id": row.id, "name": row.name, "subject": row.subject,
        "subjectLabel": SUBJECTS.get(row.subject, SUBJECTS["python"]),
        "description": row.description, "createdAt": row.created_at,
        "archived": bool(row.archived), "code": row.code if manage else "",
        "role": "owner" if is_owner else ("teacher" if manage else "student"),
        "canManage": manage, "isOwner": is_owner,
        "canDelete": is_owner or org_role == "owner",
        "owner": {"id": row.owner_id, "nick": row.owner.nick, "avatar": row.owner.avatar},
        "membersCount": len(stats["members"]),
        "assignmentsCount": len(stats["assignments"]),
    }
    if row.org_id:
        base["org"] = {"id": row.org_id, "name": row.org.name, "role": org_role}
    if manage:
        return {
            "classroom": base, "role": base["role"], "canManage": True,
            "isOwner": is_owner, "canDelete": base["canDelete"],
            "assignments": stats["assignments"], "members": stats["members"],
            "stats": {
                "members": len(stats["members"]), "assignments": len(stats["assignments"]),
                "avgPct": stats["avgPct"], "done": stats["done"],
                "total": stats["total"], "overdue": stats["overdue"],
            },
        }, None
    me = stats["byUser"].get(user.id)
    my_progress = {p["assignmentId"]: p for p in (me["progress"] if me else [])}
    assignments = []
    for a in stats["assignments"]:
        p = my_progress.get(a["id"], {
            "done": 0, "total": 0, "pct": 0, "status": "active",
            "href": "", "icon": "📌", "title": a["title"],
        })
        assignments.append({**a, "progress": p})
    return {
        "classroom": base, "role": "student", "canManage": False, "isOwner": False,
        "assignments": assignments,
        "leaderboard": [
            {"id": m["id"], "nick": m["nick"], "avatar": m["avatar"],
             "level": m["level"], "pct": m["pct"]}
            for m in sorted(stats["members"], key=lambda x: (-x["pct"], x["nick"]))
        ],
        "stats": {
            "members": len(stats["members"]), "assignments": len(stats["assignments"]),
            "myPct": me["pct"] if me else 0, "done": me["done"] if me else 0,
            "total": me["total"] if me else 0, "overdue": me["overdue"] if me else 0,
        },
    }, None


def update(user, cid, data):
    row, err = _owner_class(user, cid)
    if err:
        return None, err
    if "name" in data:
        name = _text(data.get("name"), 80)
        if len(name) < 3:
            return None, "Название класса — минимум 3 символа"
        row.name = name
    if "description" in data:
        row.description = _text(data.get("description"), 400)
    if "subject" in data and data.get("subject") in SUBJECTS:
        row.subject = data["subject"]
    if "archived" in data:
        row.archived = bool(data.get("archived"))
    row.save()
    return get(user, row.id)


def rotate_code(user, cid):
    row, err = _owner_class(user, cid)
    if err:
        return None, err
    row.code = _new_code()
    row.save(update_fields=["code"])
    return {"code": row.code}, None


def delete(user, cid):
    row, err = _class_owner(user, cid)
    if err:
        return None, err
    deleted = row.id
    row.delete()
    return {"ok": True, "deleted": deleted}, None


def leave(user, cid):
    from classrooms.models import ClassroomMember

    row = _class(cid)
    if not row:
        return None, "Класс не найден"
    if row.owner_id == user.id:
        return None, "Учитель не может выйти из своего класса — его можно удалить"
    if not _member(row.id, user.id):
        return None, "Ты не состоишь в этом классе"
    ClassroomMember.objects.filter(classroom=row, user=user).delete()
    return {"ok": True}, None


def remove_member(user, cid, member_uid):
    from classrooms.models import ClassroomMember

    row, err = _owner_class(user, cid)
    if err:
        return None, err
    target = ClassroomMember.objects.filter(classroom=row, user_id=member_uid).first()
    if not target:
        return None, "Ученик не найден в классе"
    target.delete()
    notify(member_uid, "class", "Ты больше не в классе",
           f"Учитель убрал тебя из класса «{row.name}»", "/classes/")
    return {"ok": True}, None


# ---------------------------------------------------------------- задания
def _due(value):
    s = str(value or "").strip()
    if not s:
        return "", None
    try:
        dt = datetime.strptime(s, "%Y-%m-%d")
    except ValueError:
        return None, "Дата дедлайна должна быть в формате ГГГГ-ММ-ДД"
    return dt.date().isoformat(), None


def add_assignment(user, cid, data):
    from classrooms.models import ClassroomAssignment, ClassroomMember

    row, err = _owner_class(user, cid)
    if err:
        return None, err
    kind = str(data.get("kind") or "")
    if kind not in KINDS:
        return None, "Неизвестный тип задания"
    ref = str(data.get("ref") or "").strip()
    if not ref:
        return None, "Выбери, что назначить"
    title = ""
    if kind == "course":
        try:
            course_id = int(ref)
        except ValueError:
            return None, "Курс не найден"
        course = Course.objects.filter(id=course_id, published=True).first()
        if not course:
            return None, "Курс не найден"
        if not can_view(user, course):
            return None, "Нет доступа к этому курсу"
        title, ref = course.title, str(course_id)
    elif kind == "lesson":
        try:
            lesson_id = int(ref)
        except ValueError:
            return None, "Урок не найден"
        lesson = Lesson.objects.select_related("course").filter(
            id=lesson_id, published=True, course__published=True,
        ).first()
        if not lesson:
            return None, "Урок не найден"
        if not can_view(user, lesson.course):
            return None, "Нет доступа к этому уроку"
        title, ref = lesson.title, str(lesson.id)
    elif kind == "track":
        track = Track.objects.filter(slug=ref, published=True).first()
        if not track:
            return None, "Трек не найден"
        title = track.title
    elif kind == "project":
        project = Project.objects.filter(slug=ref, published=True).first()
        if not project:
            return None, "Проект не найден"
        title = project.title
    else:
        try:
            ege = int(ref)
        except ValueError:
            return None, "Номер задания должен быть числом"
        meta = _exam_meta(ege)
        if not meta:
            return None, "Такого номера нет в тренажёре"
        title, ref = f"№{ege} · {meta['title']}", str(ege)
    note = _text(data.get("note"), 300)
    due, err = _due(data.get("dueAt"))
    if err:
        return None, err
    target = 1
    if kind == "exam":
        try:
            target = max(1, min(20, int(data.get("target") or 1)))
        except (TypeError, ValueError):
            target = 1
    if ClassroomAssignment.objects.filter(classroom=row, kind=kind, ref=ref).exists():
        return None, "Такое задание уже есть в классе"
    if ClassroomAssignment.objects.filter(classroom=row).count() >= MAX_ASSIGNMENTS:
        return None, "В классе уже максимум заданий"
    assignment = ClassroomAssignment.objects.create(
        classroom=row, kind=kind, ref=ref, title=title, note=note, target=target,
        due_at=due or None, created_by=user, created_at=now_iso(),
    )
    for user_id in ClassroomMember.objects.filter(classroom=row).values_list("user_id", flat=True):
        notify(user_id, "class", "Новое задание в классе",
               f"«{row.name}» · {title}" + (f" · до {due}" if due else ""),
               f"/classes/?id={row.id}")
    return {"ok": True, "id": assignment.id, "title": title}, None


def delete_assignment(user, cid, aid):
    from classrooms.models import ClassroomAssignment

    row, err = _owner_class(user, cid)
    if err:
        return None, err
    target = ClassroomAssignment.objects.filter(id=aid, classroom=row).first()
    if not target:
        return None, "Задание не найдено"
    target.delete()
    return {"ok": True, "deleted": aid}, None


# ---------------------------------------------------------------- опции и админ
def options(user=None):
    from classrooms.models import Classroom, ClassroomAssignment, ClassroomMember

    if user:
        course_rows = [
            row for row in Course.objects.filter(published=True).select_related("owner", "org")
            if can_view(user, row)
        ]
    else:
        course_rows = Course.objects.filter(published=True, org__isnull=True)
    courses = [
        {"id": row.id, "title": row.title, "icon": row.icon,
         "lessons": row.lessons.filter(published=True).count()}
        for row in course_rows
    ]
    course_ids = [row["id"] for row in courses]
    lessons = [
        {"id": row.id, "title": row.title, "icon": row.icon,
         "courseId": row.course_id, "course": row.course.title}
        for row in Lesson.objects.filter(course_id__in=course_ids, published=True)
        .select_related("course").order_by("course_id", "order_idx", "id")[:500]
    ]
    numbers = [
        {"ege": n["ege"], "title": n["title"], "real": n.get("count", 0), "topic": n.get("topic", "")}
        for n in exam_catalog()["numbers"]
    ]
    return {
        "courses": courses,
        "lessons": lessons,
        "tracks": [
            {"slug": row.slug, "title": row.title, "icon": row.icon}
            for row in Track.objects.filter(published=True)
        ],
        "projects": [
            {"slug": row.slug, "title": row.title, "icon": row.icon}
            for row in Project.objects.filter(published=True)
        ],
        "exam": numbers,
        "kinds": [{"id": k, "label": v} for k, v in KINDS.items()],
        "subjects": [{"id": k, "label": v} for k, v in SUBJECTS.items()],
    }


def admin_list():
    from classrooms.models import Classroom

    out = []
    for row in Classroom.objects.select_related("owner", "org")[:200]:
        out.append({
            "id": row.id, "name": row.name, "subject": row.subject,
            "subjectLabel": SUBJECTS.get(row.subject, SUBJECTS["python"]),
            "code": row.code, "archived": bool(row.archived),
            "created_at": row.created_at, "owner_id": row.owner_id,
            "owner_nick": row.owner.nick, "owner_avatar": row.owner.avatar,
            "org_name": row.org.name if row.org_id else None,
            "members": row.members.count(), "assignments": row.assignments.count(),
        })
    return out


def admin_delete(cid):
    row = _class(cid)
    if not row:
        return None, "Класс не найден"
    deleted = row.id
    row.delete()
    return {"ok": True, "deleted": deleted}, None


# ---------------------------------------------------------------- домашки
HOMEWORK_MAX = 60


def _homework(hid):
    from classrooms.models import Homework

    try:
        return (
            Homework.objects.select_related("classroom", "classroom__owner", "created_by")
            .filter(id=int(hid))
            .first()
        )
    except (TypeError, ValueError):
        return None


def _homework_access(user, homework):
    """(can_manage, is_member, error) для домашки и её класса."""
    if not user or not getattr(user, "is_authenticated", False):
        return False, False, "Требуется вход"
    if can_manage_class(user, homework.classroom):
        return True, True, None
    if _member(homework.classroom_id, user.id):
        return False, True, None
    return False, False, "Нет доступа к этому заданию"


def _submission_payload(sub):
    if not sub:
        return None
    return {
        "id": sub.id,
        "user": {"id": sub.user_id, "nick": sub.user.nick, "avatar": sub.user.avatar},
        "body": sub.body, "link": sub.link, "status": sub.status,
        "statusLabel": sub.status_label, "score": sub.score,
        "feedback": sub.feedback, "createdAt": sub.created_at,
        "updatedAt": sub.updated_at,
    }


def _homework_status(homework, submission=None, submissions=None):
    if submissions is not None:
        pending = sum(1 for s in submissions if s.status == "submitted")
        accepted = sum(1 for s in submissions if s.status == "accepted")
        returned = sum(1 for s in submissions if s.status == "returned")
        if pending:
            return "review", "Проверить"
        if submissions and accepted == len(submissions):
            return "accepted", "Все сдали"
        if returned:
            return "returned", "На доработке"
        if submissions:
            return "inwork", "В работе"
        if homework.due_at and homework.due_at < date.today().isoformat():
            return "overdue", "Просрочено"
        return "active", "Активно"
    if submission:
        if submission.status == "accepted":
            return "accepted", "Принято"
        if submission.status == "returned":
            return "returned", "На доработку"
        if submission.status == "submitted":
            return "submitted", "На проверке"
    if homework.due_at and homework.due_at < date.today().isoformat():
        return "overdue", "Просрочено"
    return "active", "Активно"


def _homework_item(homework, user, manage):
    from classrooms.models import HomeworkSubmission

    submissions = None
    own = None
    if manage:
        submissions = list(
            HomeworkSubmission.objects.filter(homework=homework).select_related("user").order_by("id")
        )
    else:
        own = HomeworkSubmission.objects.filter(homework=homework, user=user).select_related("user").first()
    status, status_label = _homework_status(homework, own, submissions)
    item = {
        "id": homework.id,
        "classroomId": homework.classroom_id,
        "classroomName": homework.classroom.name,
        "classroomSubject": SUBJECTS.get(homework.classroom.subject, homework.classroom.subject),
        "title": homework.title,
        "description": homework.description,
        "dueAt": homework.due_at or "",
        "maxScore": homework.max_score,
        "createdAt": homework.created_at,
        "author": {
            "id": homework.created_by_id or 0,
            "nick": homework.created_by.nick if homework.created_by else "Учитель",
            "avatar": homework.created_by.avatar if homework.created_by else "🧑‍🏫",
        },
        "canManage": bool(manage),
        "status": status, "statusLabel": status_label,
        "mySubmission": _submission_payload(own),
    }
    if manage:
        item["submissions"] = [_submission_payload(s) for s in submissions]
        item["submissionsCount"] = len(submissions)
        item["pendingCount"] = sum(1 for s in submissions if s.status == "submitted")
        item["acceptedCount"] = sum(1 for s in submissions if s.status == "accepted")
        item["returnedCount"] = sum(1 for s in submissions if s.status == "returned")
    return item


def _managed_class_ids(user):
    from classrooms.models import Classroom

    ids = set(Classroom.objects.filter(owner=user).values_list("id", flat=True))
    org_ids = OrgMember.objects.filter(
        user=user, status="active", role__in=MANAGER_ROLES
    ).values_list("org_id", flat=True)
    if org_ids:
        ids |= set(Classroom.objects.filter(org_id__in=list(org_ids)).values_list("id", flat=True))
    return ids


def homework_list(user):
    from classrooms.models import Classroom, ClassroomMember, Homework

    managed = _managed_class_ids(user)
    joined = set(
        ClassroomMember.objects.filter(user=user).values_list("classroom_id", flat=True)
    )
    ids = managed | joined
    empty = {
        "items": [], "classes": [],
        "stats": {"total": 0, "active": 0, "overdue": 0, "submitted": 0,
                  "accepted": 0, "returned": 0, "toReview": 0},
        "role": "teacher" if managed else "student",
    }
    if not ids:
        return empty
    rows = (
        Homework.objects.filter(classroom_id__in=list(ids))
        .select_related("classroom", "created_by")
        .order_by("id")
    )
    items = [_homework_item(row, user, row.classroom_id in managed) for row in rows]
    items.sort(key=lambda x: (x["dueAt"] or "9999-99-99", -x["id"]))
    stats = {
        "total": len(items),
        "active": sum(1 for x in items if x["status"] in ("active", "inwork")),
        "overdue": sum(1 for x in items if x["status"] == "overdue"),
        "submitted": sum(1 for x in items if x["status"] == "submitted"),
        "accepted": sum(1 for x in items if x["status"] == "accepted"),
        "returned": sum(1 for x in items if x["status"] == "returned"),
        "toReview": sum(x.get("pendingCount", 0) for x in items if x["canManage"]),
    }
    classes = [
        {"id": row.id, "name": row.name, "subject": row.subject,
         "subjectLabel": SUBJECTS.get(row.subject, row.subject)}
        for row in Classroom.objects.filter(id__in=list(managed)).order_by("name")
    ]
    return {
        "items": items, "classes": classes, "stats": stats,
        "role": "teacher" if managed else "student",
    }


def homework_overview(user, limit=3):
    data = homework_list(user)
    pending = [
        x for x in data["items"]
        if x["canManage"] and x.get("pendingCount")
    ]
    own = [
        x for x in data["items"]
        if not x["canManage"] and x["status"] in ("active", "overdue", "returned", "submitted")
    ]
    return {
        "stats": data["stats"],
        "items": own[:limit],
        "toReview": pending[:limit],
        "active": data["stats"]["active"] + data["stats"]["overdue"],
        "toReviewCount": data["stats"]["toReview"],
    }


def homework_get(user, hid):
    homework = _homework(hid)
    if not homework:
        return None, "Домашка не найдена"
    manage, _member_ok, err = _homework_access(user, homework)
    if err:
        return None, err
    return {"homework": _homework_item(homework, user, manage)}, None


def homework_create(user, data):
    from classrooms.models import Homework, ClassroomMember

    classroom, err = _owner_class(user, data.get("classroomId"))
    if err:
        return None, err
    title = _text(data.get("title"), 160)
    if len(title) < 3:
        return None, "Название домашки — минимум 3 символа"
    description = _text(data.get("description"), 3000)
    due, err = _due(data.get("dueAt"))
    if err:
        return None, err
    try:
        max_score = max(1, min(1000, int(data.get("maxScore") or 100)))
    except (TypeError, ValueError):
        return None, "Максимальный балл должен быть числом"
    if Homework.objects.filter(classroom=classroom).count() >= HOMEWORK_MAX:
        return None, "В классе уже максимум домашних заданий"
    homework = Homework.objects.create(
        classroom=classroom, title=title, description=description,
        due_at=due or None, max_score=max_score, created_by=user,
        created_at=now_iso(),
    )
    for user_id in ClassroomMember.objects.filter(classroom=classroom).values_list("user_id", flat=True):
        notify(user_id, "class", "Новая домашка",
               f"«{classroom.name}» · {title}" + (f" · до {due}" if due else ""),
               "/homework/")
    return {"ok": True, "homework": _homework_item(homework, user, True)}, None


def homework_update(user, hid, data):
    homework = _homework(hid)
    if not homework:
        return None, "Домашка не найдена"
    manage, _member_ok, err = _homework_access(user, homework)
    if err:
        return None, err
    if not manage:
        return None, "Менять домашку может только учитель класса"
    if "title" in data:
        title = _text(data.get("title"), 160)
        if len(title) < 3:
            return None, "Название домашки — минимум 3 символа"
        homework.title = title
    if "description" in data:
        homework.description = _text(data.get("description"), 3000)
    if "dueAt" in data:
        due, err = _due(data.get("dueAt"))
        if err:
            return None, err
        homework.due_at = due or None
    if "maxScore" in data:
        try:
            homework.max_score = max(1, min(1000, int(data.get("maxScore") or 100)))
        except (TypeError, ValueError):
            return None, "Максимальный балл должен быть числом"
    homework.save()
    return {"ok": True, "homework": _homework_item(homework, user, True)}, None


def homework_delete(user, hid):
    homework = _homework(hid)
    if not homework:
        return None, "Домашка не найдена"
    manage, _member_ok, err = _homework_access(user, homework)
    if err:
        return None, err
    if not manage:
        return None, "Удалить домашку может только учитель класса"
    deleted = homework.id
    homework.delete()
    return {"ok": True, "deleted": deleted}, None


def homework_submit(user, hid, data):
    from classrooms.models import HomeworkSubmission

    homework = _homework(hid)
    if not homework:
        return None, "Домашка не найдена"
    manage, member, err = _homework_access(user, homework)
    if err:
        return None, err
    if manage:
        return None, "Учитель не сдаёт домашку — её сдают ученики"
    body = _text(data.get("body"), 4000)
    link = _text(data.get("link"), 500)
    if not body and not link:
        return None, "Добавь ответ или ссылку на работу"
    stamp = now_iso()
    submission, created = HomeworkSubmission.objects.update_or_create(
        homework=homework, user=user,
        defaults={
            "body": body, "link": link, "status": "submitted", "score": 0,
            "feedback": "", "updated_at": stamp,
        },
    )
    if created:
        submission.created_at = stamp
        submission.save(update_fields=["created_at"])
    notify(homework.created_by_id, "class", "Домашка сдана",
           f"{user.nick} · «{homework.title}»", "/homework/")
    submission = HomeworkSubmission.objects.select_related("user").get(id=submission.id)
    return {"ok": True, "submission": _submission_payload(submission)}, None


def homework_review(user, hid, sid, data):
    from classrooms.models import HomeworkSubmission

    homework = _homework(hid)
    if not homework:
        return None, "Домашка не найдена"
    manage, _member_ok, err = _homework_access(user, homework)
    if err:
        return None, err
    if not manage:
        return None, "Проверять домашку может только учитель класса"
    try:
        submission = HomeworkSubmission.objects.select_related("user").filter(
            id=int(sid), homework=homework
        ).first()
    except (TypeError, ValueError):
        submission = None
    if not submission:
        return None, "Работа не найдена"
    status = str(data.get("status") or submission.status)
    if status not in HomeworkSubmission.STATUSES:
        return None, "Неизвестный статус проверки"
    try:
        score = max(0, min(homework.max_score, int(data.get("score") or 0)))
    except (TypeError, ValueError):
        return None, "Балл должен быть числом"
    feedback = _text(data.get("feedback"), 3000)
    submission.status = status
    submission.score = score
    submission.feedback = feedback
    submission.updated_at = now_iso()
    submission.save(update_fields=["status", "score", "feedback", "updated_at"])
    title = "Домашка принята" if status == "accepted" else (
        "Домашка на доработку" if status == "returned" else "Домашка обновлена")
    notify(submission.user_id, "class", title,
           f"«{homework.title}» · {score}/{homework.max_score} баллов", "/homework/")
    return {"ok": True, "submission": _submission_payload(submission)}, None
