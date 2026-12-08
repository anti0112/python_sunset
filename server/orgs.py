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

import db
from community import notify

ROLES = {"owner": "Владелец", "teacher": "Преподаватель", "assistant": "Помощник"}
MANAGER_ROLES = ("owner", "teacher")
SUBJECTS = {"python": "Python", "ege": "ЕГЭ", "sql": "SQL", "mixed": "Микс"}
MAX_TEACHERS = 30
MAX_CLASSES = 200
MAX_NAME = 80

PLAN_LIMITS = {
    "pilot": {"teachers": 5, "classes": 10, "students": 200, "label": "Пилот"},
    "pro": {"teachers": 15, "classes": 60, "students": 800, "label": "Pro"},
    "studio": {"teachers": 30, "classes": 200, "students": 3000, "label": "Studio"},
}


def _text(value, limit):
    s = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    s = re.sub(r"[ \t]{2,}", " ", s).strip()
    return s[:limit]


def _slug(name, uid):
    base = re.sub(r"[^a-z0-9]+", "-", str(name or "").lower()).strip("-")
    if not base:
        base = "org"
    return f"{base[:32]}-{uid}-{secrets.token_hex(2)}"


def _org(oid):
    try:
        return db.one("SELECT * FROM organizations WHERE id=?", (int(oid),))
    except (TypeError, ValueError):
        return None


def _member_row(oid, uid):
    return db.one("SELECT * FROM org_members WHERE org_id=? AND user_id=?", (oid, uid))


def role_for(uid, oid):
    row = _member_row(oid, uid)
    if not row or row["status"] != "active":
        return None
    return row["role"]


def is_manager(uid, oid):
    return role_for(uid, oid) in MANAGER_ROLES


def can_manage_class(uid, classroom):
    """Учитель класса или преподаватель его организации."""
    if not classroom:
        return False
    if classroom["owner_id"] == uid:
        return True
    org_id = classroom["org_id"]
    if not org_id:
        return False
    return role_for(uid, org_id) in MANAGER_ROLES


def _plan(row):
    limits = PLAN_LIMITS.get(row["plan"] or "pilot", PLAN_LIMITS["pilot"])
    return {"key": row["plan"] or "pilot", **limits}


def _new_org(name, owner_id, personal=False):
    name = _text(name, MAX_NAME)
    slug = _slug(name, owner_id)
    cur = db.ex("""INSERT INTO organizations(name, slug, owner_id, plan, is_personal, status, created_at)
                   VALUES(?,?,?,?,?, 'active', ?)""",
                (name, slug, owner_id, "pilot", 1 if personal else 0, db.now()))
    oid = cur.lastrowid
    db.ex("""INSERT OR REPLACE INTO org_members(org_id, user_id, role, status, created_at)
             VALUES(?,?, 'owner', 'active', ?)""", (oid, owner_id, db.now()))
    return oid


def ensure_personal(user):
    """Личная организация пользователя; создаётся при первом обращении."""
    uid = user["id"]
    row = db.one("SELECT * FROM organizations WHERE owner_id=? AND is_personal=1", (uid,))
    if row:
        if not _member_row(row["id"], uid):
            db.ex("""INSERT OR REPLACE INTO org_members(org_id, user_id, role, status, created_at)
                     VALUES(?,?, 'owner', 'active', ?)""", (row["id"], uid, db.now()))
        return row
    oid = _new_org(f"Кабинет {user['nick']}", uid, personal=True)
    return _org(oid)


def backfill():
    """Привязывает старые классы к личным организациям владельцев."""
    rows = db.q("SELECT DISTINCT owner_id FROM classrooms WHERE org_id IS NULL")
    for r in rows:
        user = db.one("SELECT id, nick FROM users WHERE id=?", (r["owner_id"],))
        if not user:
            continue
        org = ensure_personal(user)
        db.ex("UPDATE classrooms SET org_id=? WHERE owner_id=? AND org_id IS NULL",
              (org["id"], user["id"]))
    # На всякий случай — владельцы без записи в org_members.
    for row in db.q("""SELECT o.id, o.owner_id FROM organizations o
                       LEFT JOIN org_members m ON m.org_id=o.id AND m.user_id=o.owner_id
                       WHERE m.user_id IS NULL"""):
        db.ex("""INSERT OR REPLACE INTO org_members(org_id, user_id, role, status, created_at)
                 VALUES(?,?, 'owner', 'active', ?)""", (row["id"], row["owner_id"], db.now()))


def _counts(oid):
    classes = db.one("SELECT COUNT(*) c FROM classrooms WHERE org_id=? AND archived=0", (oid,))["c"]
    teachers = db.one("""SELECT COUNT(*) c FROM org_members
                         WHERE org_id=? AND status='active' AND role IN ('owner','teacher')""",
                      (oid,))["c"]
    students = db.one("""SELECT COUNT(DISTINCT m.user_id) c
                         FROM classrooms c JOIN classroom_members m ON m.classroom_id=c.id
                         WHERE c.org_id=? AND c.archived=0""", (oid,))["c"]
    return {"classes": int(classes), "teachers": int(teachers), "students": int(students)}


def _summary(row, uid):
    role = role_for(uid, row["id"])
    counts = _counts(row["id"])
    plan = _plan(row)
    return {
        "id": row["id"], "name": row["name"], "slug": row["slug"],
        "plan": plan, "isPersonal": bool(row["is_personal"]),
        "status": row["status"], "role": role, "roleLabel": ROLES.get(role, role),
        "canManage": role in MANAGER_ROLES,
        "createdAt": row["created_at"], **counts,
    }


def list_for(uid):
    user = db.one("SELECT id, nick, is_guest FROM users WHERE id=?", (uid,))
    if user and not user["is_guest"]:
        ensure_personal(user)
    rows = db.q("""SELECT o.* FROM organizations o
                   JOIN org_members m ON m.org_id=o.id
                   WHERE m.user_id=? AND m.status='active' AND o.status='active'
                   ORDER BY o.is_personal DESC, o.id""", (uid,))
    archived = db.q("""SELECT o.* FROM organizations o
                       JOIN org_members m ON m.org_id=o.id
                       WHERE m.user_id=? AND m.status='active' AND o.status='archived'
                       ORDER BY o.id DESC""", (uid,))
    return {"orgs": [_summary(r, uid) for r in rows],
            "archived": [_summary(r, uid) for r in archived]}


def options():
    return {"roles": [{"key": k, "label": v} for k, v in ROLES.items() if k != "owner"],
            "plans": [{"key": k, "label": v["label"], **v} for k, v in PLAN_LIMITS.items()]}


def create(user, name, plan="pilot"):
    if user["is_guest"]:
        return None, "Организации доступны только зарегистрированным пользователям"
    name = _text(name, MAX_NAME)
    if len(name) < 3:
        return None, "Название организации — минимум 3 символа"
    if plan not in PLAN_LIMITS:
        plan = "pilot"
    oid = _new_org(name, user["id"], personal=False)
    db.ex("UPDATE organizations SET plan=? WHERE id=?", (plan, oid))
    return get(user["id"], oid)


def get(uid, oid):
    row = _org(oid)
    if not row:
        return None, "Организация не найдена"
    role = role_for(uid, row["id"])
    if not role:
        # Не раскрываем существование чужой организации.
        return None, "Нет доступа к этой организации"
    owner = db.one("SELECT id, nick, avatar FROM users WHERE id=?", (row["owner_id"],))
    member_rows = db.q("""SELECT m.user_id, m.role, m.status, m.created_at, u.nick, u.avatar, u.xp,
                                 (SELECT COUNT(*) FROM classrooms c
                                  WHERE c.org_id=m.org_id AND c.owner_id=m.user_id AND c.archived=0) classes
                          FROM org_members m JOIN users u ON u.id=m.user_id
                          WHERE m.org_id=? ORDER BY CASE m.role WHEN 'owner' THEN 0
                                  WHEN 'teacher' THEN 1 ELSE 2 END, u.nick""", (row["id"],))
    members = [{
        "id": m["user_id"], "nick": m["nick"], "avatar": m["avatar"],
        "role": m["role"], "roleLabel": ROLES.get(m["role"], m["role"]),
        "status": m["status"], "joinedAt": m["created_at"],
        "level": db.level_info(m["xp"] or 0)["level"], "classes": int(m["classes"] or 0),
    } for m in member_rows]
    class_rows = db.q("""SELECT c.*, u.nick owner_nick, u.avatar owner_avatar,
                                (SELECT COUNT(*) FROM classroom_members cm
                                 WHERE cm.classroom_id=c.id) members
                         FROM classrooms c JOIN users u ON u.id=c.owner_id
                         WHERE c.org_id=? AND c.archived=0 ORDER BY c.id DESC""", (row["id"],))
    classes = [{
        "id": c["id"], "name": c["name"], "subject": c["subject"],
        "subjectLabel": SUBJECTS.get(c["subject"], SUBJECTS["python"]),
        "members": int(c["members"] or 0),
        "owner": {"id": c["owner_id"], "nick": c["owner_nick"], "avatar": c["owner_avatar"]},
    } for c in class_rows]
    counts = _counts(row["id"])
    plan = _plan(row)
    over = {
        "teachers": counts["teachers"] > plan["teachers"],
        "classes": counts["classes"] > plan["classes"],
        "students": counts["students"] > plan["students"],
    }
    return {
        "organization": {
            "id": row["id"], "name": row["name"], "slug": row["slug"],
            "plan": plan, "isPersonal": bool(row["is_personal"]),
            "status": row["status"], "createdAt": row["created_at"],
            "owner": {"id": owner["id"], "nick": owner["nick"], "avatar": owner["avatar"]} if owner else None,
        },
        "role": role, "roleLabel": ROLES.get(role, role),
        "canManage": role in MANAGER_ROLES,
        "isOwner": role == "owner",
        "members": members, "classes": classes, "counts": counts, "limits": plan,
        "overLimit": over,
    }, None


def update(uid, oid, data):
    row = _org(oid)
    if not row:
        return None, "Организация не найдена"
    if role_for(uid, row["id"]) != "owner":
        return None, "Настройки организации доступны только владельцу"
    if "name" in data:
        name = _text(data.get("name"), MAX_NAME)
        if len(name) < 3:
            return None, "Название организации — минимум 3 символа"
        db.ex("UPDATE organizations SET name=? WHERE id=?", (name, row["id"]))
    if "plan" in data and data.get("plan") in PLAN_LIMITS:
        db.ex("UPDATE organizations SET plan=? WHERE id=?", (data["plan"], row["id"]))
    return get(uid, row["id"])


def add_member(uid, oid, nick, role="teacher"):
    row = _org(oid)
    if not row:
        return None, "Организация не найдена"
    if role_for(uid, row["id"]) != "owner":
        return None, "Приглашать преподавателей может только владелец"
    if role not in ("teacher", "assistant"):
        return None, "Неизвестная роль"
    nick = _text(nick, 40)
    if not nick:
        return None, "Укажи ник пользователя"
    target = db.one("SELECT id, nick, is_guest FROM users WHERE nick=? COLLATE NOCASE", (nick,))
    if not target:
        return None, "Пользователь с таким ником не найден"
    if target["is_guest"]:
        return None, "Гостевой аккаунт нельзя добавить в организацию"
    if target["id"] == uid:
        return None, "Ты уже владелец организации"
    existing = _member_row(row["id"], target["id"])
    if existing and existing["status"] == "active":
        return None, "Этот пользователь уже в организации"
    plan = _plan(row)
    teachers = _counts(row["id"])["teachers"]
    if teachers >= min(MAX_TEACHERS, plan["teachers"]):
        return None, f"Достигнут лимит преподавателей тарифа «{plan['label']}»"
    db.ex("""INSERT OR REPLACE INTO org_members(org_id, user_id, role, status, created_at)
             VALUES(?,?,?, 'active', ?)""", (row["id"], target["id"], role, db.now()))
    notify(target["id"], "class", "Приглашение в организацию",
           f"{user_nick(uid)} добавил(а) тебя в «{row['name']}» как {ROLES[role].lower()}",
           "classes.html")
    return get(uid, row["id"])


def update_member(uid, oid, member_id, role):
    row = _org(oid)
    if not row:
        return None, "Организация не найдена"
    if role_for(uid, row["id"]) != "owner":
        return None, "Менять роли может только владелец"
    if role not in ("teacher", "assistant"):
        return None, "Неизвестная роль"
    m = _member_row(row["id"], int(member_id))
    if not m:
        return None, "Участник не найден"
    if m["role"] == "owner":
        return None, "Роль владельца изменить нельзя"
    db.ex("UPDATE org_members SET role=? WHERE org_id=? AND user_id=?",
          (role, row["id"], int(member_id)))
    notify(int(member_id), "class", "Роль в организации",
           f"В «{row['name']}» твоя роль теперь — {ROLES[role].lower()}", "classes.html")
    return get(uid, row["id"])


def remove_member(uid, oid, member_id):
    row = _org(oid)
    if not row:
        return None, "Организация не найдена"
    if role_for(uid, row["id"]) != "owner":
        return None, "Убирать участников может только владелец"
    m = _member_row(row["id"], int(member_id))
    if not m:
        return None, "Участник не найден"
    if m["role"] == "owner":
        return None, "Нельзя убрать владельца организации"
    owned = db.one("""SELECT COUNT(*) c FROM classrooms
                      WHERE org_id=? AND owner_id=? AND archived=0""",
                   (row["id"], int(member_id)))["c"]
    if owned:
        return None, "Сначала передай его классы другому преподавателю"
    db.ex("DELETE FROM org_members WHERE org_id=? AND user_id=?", (row["id"], int(member_id)))
    notify(int(member_id), "class", "Доступ к организации",
           f"Ты больше не участник «{row['name']}»", "classes.html")
    return get(uid, row["id"])


def transfer_class(uid, oid, class_id, new_owner_id):
    row = _org(oid)
    if not row:
        return None, "Организация не найдена"
    if role_for(uid, row["id"]) != "owner":
        return None, "Передавать классы может только владелец организации"
    cls = db.one("SELECT * FROM classrooms WHERE id=? AND org_id=?", (int(class_id), row["id"]))
    if not cls:
        return None, "Класс не найден в этой организации"
    new_owner_id = int(new_owner_id)
    if role_for(new_owner_id, row["id"]) not in MANAGER_ROLES:
        return None, "Новый учитель должен быть преподавателем организации"
    db.ex("UPDATE classrooms SET owner_id=? WHERE id=?", (new_owner_id, cls["id"]))
    if cls["owner_id"] != new_owner_id:
        notify(new_owner_id, "class", "Новый класс",
               f"Тебе передали класс «{cls['name']}» в «{row['name']}»",
               f"classes.html?id={cls['id']}")
        notify(cls["owner_id"], "class", "Класс передан",
               f"Класс «{cls['name']}» теперь ведёт другой преподаватель",
               "classes.html")
    return get(uid, row["id"])


def archive(uid, oid):
    row = _org(oid)
    if not row:
        return None, "Организация не найдена"
    if role_for(uid, row["id"]) != "owner":
        return None, "Архивировать организацию может только владелец"
    if row["is_personal"]:
        return None, "Личный кабинет нельзя архивировать"
    db.ex("UPDATE organizations SET status='archived' WHERE id=?", (row["id"],))
    return {"ok": True, "id": row["id"]}, None


def restore(uid, oid):
    row = _org(oid)
    if not row:
        return None, "Организация не найдена"
    if role_for(uid, row["id"]) != "owner":
        return None, "Восстановить организацию может только владелец"
    db.ex("UPDATE organizations SET status='active' WHERE id=?", (row["id"],))
    return get(uid, row["id"])


def delete(uid, oid):
    row = _org(oid)
    if not row:
        return None, "Организация не найдена"
    if role_for(uid, row["id"]) != "owner":
        return None, "Удалить организацию может только владелец"
    if row["is_personal"]:
        return None, "Личный кабинет нельзя удалить"
    if db.one("SELECT COUNT(*) c FROM classrooms WHERE org_id=?", (row["id"],))["c"]:
        return None, "Сначала удали или передай классы организации"
    if db.one("""SELECT COUNT(*) c FROM org_members
                 WHERE org_id=? AND role!='owner'""", (row["id"],))["c"]:
        return None, "Сначала убери всех участников"
    db.ex("DELETE FROM org_members WHERE org_id=?", (row["id"],))
    db.ex("DELETE FROM organizations WHERE id=?", (row["id"],))
    return {"ok": True, "id": row["id"]}, None


def user_nick(uid):
    row = db.one("SELECT nick FROM users WHERE id=?", (uid,))
    return row["nick"] if row else "Учитель"


def stats():
    return {
        "organizations": db.one("SELECT COUNT(*) c FROM organizations")["c"],
        "personalOrgs": db.one("SELECT COUNT(*) c FROM organizations WHERE is_personal=1")["c"],
        "orgMembers": db.one("SELECT COUNT(*) c FROM org_members WHERE status='active'")["c"],
        "orgTeachers": db.one("SELECT COUNT(*) c FROM org_members WHERE status='active' AND role IN ('owner','teacher')")["c"],
    }
