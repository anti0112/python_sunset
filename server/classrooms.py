"""Классы учителя: группы, задания и прогресс учеников.

Учителем может стать любой зарегистрированный пользователь: он создаёт класс
и получает код приглашения. Ученики вступают по коду, а прогресс по заданиям
считается автоматически по курсам, трекам, практике КЕГЭ и проектам.
"""
import re
import secrets
from datetime import datetime

import db
import exam
import tracks
from community import notify

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_LEN = 6
SUBJECTS = {"python": "Python", "ege": "ЕГЭ", "sql": "SQL", "mixed": "Микс"}
KINDS = {"course": "Курс", "track": "Трек", "exam": "Практика ЕГЭ", "project": "Проект"}
MAX_MEMBERS = 200
MAX_ASSIGNMENTS = 60


def _text(value, limit):
    s = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    s = re.sub(r"[ \t]{2,}", " ", s).strip()
    return s[:limit]


def _new_code():
    for _ in range(80):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LEN))
        if not db.one("SELECT id FROM classrooms WHERE code=?", (code,)):
            return code
    return secrets.token_hex(4).upper()


def _class(cid):
    try:
        return db.one("SELECT * FROM classrooms WHERE id=?", (int(cid),))
    except (TypeError, ValueError):
        return None


def _member(cid, uid):
    return db.one("SELECT * FROM classroom_members WHERE classroom_id=? AND user_id=?", (cid, uid))


def _owner_class(cid, uid):
    row = _class(cid)
    if not row:
        return None, "Класс не найден"
    if row["owner_id"] != uid:
        return None, "Это действие доступно только учителю класса"
    return row, None


def _summary(row, uid, owner):
    members = db.one("SELECT COUNT(*) c FROM classroom_members WHERE classroom_id=?", (row["id"],))["c"]
    assignments = db.one("SELECT COUNT(*) c FROM classroom_assignments WHERE classroom_id=?", (row["id"],))["c"]
    item = {
        "id": row["id"], "name": row["name"], "subject": row["subject"],
        "subjectLabel": SUBJECTS.get(row["subject"], SUBJECTS["python"]),
        "description": row["description"], "createdAt": row["created_at"],
        "members": int(members), "assignments": int(assignments),
        "code": row["code"] if owner else "",
        "role": "owner" if owner else "student",
    }
    owner_row = db.one("SELECT id, nick, avatar FROM users WHERE id=?", (row["owner_id"],))
    if owner_row:
        item["owner"] = {"id": owner_row["id"], "nick": owner_row["nick"], "avatar": owner_row["avatar"]}
    stats = _class_stats(row)
    if owner:
        item["pct"] = stats["avgPct"]
        item["overdue"] = stats["overdue"]
    else:
        own = stats["byUser"].get(uid) or {"pct": 0, "done": 0, "total": 0, "overdue": 0}
        item["pct"] = own["pct"]
        item["done"] = own["done"]
        item["total"] = own["total"]
        item["overdue"] = own["overdue"]
    return item


def create(user, name, subject="python", description=""):
    if user["is_guest"]:
        return None, "Классы доступны только зарегистрированным пользователям"
    name = _text(name, 80)
    if len(name) < 3:
        return None, "Название класса — минимум 3 символа"
    subj = subject if subject in SUBJECTS else "python"
    desc = _text(description, 400)
    cur = db.ex("""INSERT INTO classrooms(owner_id, name, subject, description, code, archived, created_at)
                   VALUES(?,?,?,?,?,0,?)""",
                (user["id"], name, subj, desc, _new_code(), db.now()))
    return get(user["id"], cur.lastrowid)


def join(user, code):
    if user["is_guest"]:
        return None, "Вступить в класс можно только из аккаунта"
    code = re.sub(r"[^A-Z0-9]", "", str(code or "").upper())
    if len(code) < 4:
        return None, "Введи код класса"
    row = db.one("SELECT * FROM classrooms WHERE code=? AND archived=0", (code,))
    if not row:
        return None, "Класс с таким кодом не найден"
    if row["owner_id"] == user["id"]:
        return get(user["id"], row["id"])
    if not _member(row["id"], user["id"]):
        count = db.one("SELECT COUNT(*) c FROM classroom_members WHERE classroom_id=?", (row["id"],))["c"]
        if count >= MAX_MEMBERS:
            return None, "В классе уже максимум учеников"
        db.ex("INSERT INTO classroom_members(classroom_id, user_id, joined_at) VALUES(?,?,?)",
              (row["id"], user["id"], db.now()))
        notify(row["owner_id"], "class", "Новый ученик в классе",
               f"{user['nick']} присоединился к «{row['name']}»", f"classes.html?id={row['id']}")
    return get(user["id"], row["id"])


def list_for(uid):
    owned = db.q("""SELECT * FROM classrooms WHERE owner_id=? AND archived=0
                    ORDER BY id DESC""", (uid,))
    joined = db.q("""SELECT c.* FROM classroom_members m JOIN classrooms c ON c.id=m.classroom_id
                     WHERE m.user_id=? AND c.archived=0 ORDER BY c.id DESC""", (uid,))
    return {
        "owned": [_summary(r, uid, True) for r in owned],
        "joined": [_summary(r, uid, False) for r in joined],
    }


# ---------------------------------------------------------------- прогресс
def _course_meta(cid, cache):
    key = ("course", str(cid))
    if key in cache:
        return cache[key]
    row = db.one("SELECT * FROM courses WHERE id=? AND published=1", (int(cid),))
    if not row:
        cache[key] = None
        return None
    lessons = db.q("SELECT id FROM lessons WHERE course_id=? AND published=1", (row["id"],))
    cache[key] = {"title": row["title"], "icon": row["icon"], "ids": [l["id"] for l in lessons],
                  "href": f"course.html?id={row['id']}"}
    return cache[key]


def _project_meta(slug, cache):
    key = ("project", str(slug))
    if key in cache:
        return cache[key]
    row = db.one("SELECT * FROM projects WHERE slug=? AND published=1", (slug,))
    cache[key] = ({"title": row["title"], "icon": row["icon"], "href": f"projects.html?project={row['slug']}"}
                  if row else None)
    return cache[key]


def _track_meta(slug, cache):
    key = ("track", str(slug))
    if key in cache:
        return cache[key]
    row = db.one("SELECT * FROM tracks WHERE slug=? AND published=1", (slug,))
    cache[key] = ({"title": row["title"], "icon": row["icon"], "href": f"tracks.html?slug={row['slug']}"}
                  if row else None)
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
    for row in exam.numbers_payload():
        if int(row["ege"]) == n:
            meta = {"title": row["title"], "href": f"practice.html?number={n}", "label": f"№{n}"}
            break
    if cache is not None:
        cache[key] = meta
    return meta


def _status(done, due_at):
    if done:
        return "done"
    if due_at and due_at < db.today():
        return "overdue"
    return "active"


def _progress(a, uid, cache):
    kind, ref = a["kind"], str(a["ref"])
    title, href, icon = a["title"], "", "📌"
    if kind == "course":
        meta = _course_meta(ref, cache) if ref.isdigit() else None
        if not meta:
            return {"done": 0, "total": 0, "pct": 0, "status": "missing", "href": "courses.html", "icon": "📚", "title": title}
        title, href, icon = meta["title"], meta["href"], meta["icon"]
        ids = meta["ids"]
        done = 0
        if ids:
            marks = ",".join("?" * len(ids))
            done = int(db.one(f"""SELECT COUNT(*) c FROM progress
                                  WHERE user_id=? AND completed=1 AND lesson_id IN ({marks})""",
                              (uid, *ids))["c"])
        total = len(ids)
        pct = round(done / total * 100) if total else 0
        complete = bool(total) and done >= total
    elif kind == "track":
        t = tracks.get_track(ref, uid)
        meta = _track_meta(ref, cache)
        if not t or not meta:
            return {"done": 0, "total": 0, "pct": 0, "status": "missing", "href": "tracks.html", "icon": "🗺️", "title": title}
        title, href, icon = t["title"], meta["href"], t["icon"]
        total, done, pct = t["total"], t["done"], t["pct"]
        complete = bool(total) and pct >= 100
    elif kind == "project":
        meta = _project_meta(ref, cache)
        if not meta:
            return {"done": 0, "total": 1, "pct": 0, "status": "missing", "href": "projects.html", "icon": "🧩", "title": title}
        title, href, icon = meta["title"], meta["href"], meta["icon"]
        p = db.one("SELECT id FROM projects WHERE slug=? AND published=1", (ref,))
        sub = db.one("""SELECT status FROM project_submissions WHERE user_id=? AND project_id=?
                        ORDER BY id DESC LIMIT 1""", (uid, p["id"])) if p else None
        complete = bool(sub and sub["status"] == "accepted")
        pct = 100 if complete else (60 if sub and sub["status"] == "review" else 0)
        total, done = 1, 1 if complete else 0
    else:  # exam
        meta = _exam_meta(ref, cache)
        ege = int(ref)
        if not meta:
            return {"done": 0, "total": 0, "pct": 0, "status": "missing", "href": "practice.html", "icon": "🧠", "title": title}
        target = max(1, int(a["target"] or 1))
        row = db.one("""SELECT COUNT(*) total, COALESCE(SUM(correct),0) correct
                        FROM exam_attempts WHERE user_id=? AND ege=? AND created_at>=?""",
                     (uid, ege, a["created_at"]))
        correct = int(row["correct"] or 0) if row else 0
        attempts = int(row["total"] or 0) if row else 0
        title = title or f"№{ege} · {meta['title']}"
        href, icon = meta["href"], "🧠"
        total, done = target, min(target, correct)
        pct = min(100, round(correct / target * 100)) if target else 0
        complete = correct >= target
        return {"done": done, "total": total, "pct": pct, "status": _status(complete, a["due_at"]),
                "href": href, "icon": icon, "title": title, "attempts": attempts, "correct": correct}
    return {"done": done, "total": total, "pct": pct, "status": _status(complete, a["due_at"]),
            "href": href, "icon": icon, "title": title}


def _class_stats(row):
    assignment_rows = db.q("""SELECT * FROM classroom_assignments WHERE classroom_id=?
                              ORDER BY id""", (row["id"],))
    member_rows = db.q("""SELECT m.joined_at, u.id, u.nick, u.avatar, u.xp, u.last_active
                          FROM classroom_members m JOIN users u ON u.id=m.user_id
                          WHERE m.classroom_id=? ORDER BY m.joined_at, u.nick""", (row["id"],))
    cache = {}
    assignments = []
    for a in assignment_rows:
        assignments.append({
            "id": a["id"], "kind": a["kind"], "kindLabel": KINDS.get(a["kind"], a["kind"]),
            "ref": a["ref"], "title": a["title"], "note": a["note"],
            "target": int(a["target"] or 1), "dueAt": a["due_at"] or "",
            "createdAt": a["created_at"],
        })
    members, by_user = [], {}
    total_pairs = done_pairs = overdue_pairs = 0
    for m in member_rows:
        progs = [_progress(a, m["id"], cache) for a in assignment_rows]
        done = sum(1 for p in progs if p["status"] == "done")
        overdue = sum(1 for p in progs if p["status"] == "overdue")
        pct = round(sum(p["pct"] for p in progs) / len(progs)) if progs else 0
        total_pairs += len(progs)
        done_pairs += done
        overdue_pairs += overdue
        item = {
            "id": m["id"], "nick": m["nick"], "avatar": m["avatar"],
            "level": db.level_info(m["xp"])["level"], "xp": m["xp"],
            "joinedAt": m["joined_at"], "lastActive": m["last_active"],
            "pct": pct, "done": done, "total": len(progs), "overdue": overdue,
            "progress": [{"assignmentId": assignment_rows[i]["id"], **p} for i, p in enumerate(progs)],
        }
        members.append(item)
        by_user[m["id"]] = item
    avg = round(sum(m["pct"] for m in members) / len(members)) if members else 0
    return {"assignments": assignments, "members": members, "byUser": by_user,
            "avgPct": avg, "done": done_pairs, "total": total_pairs, "overdue": overdue_pairs}


def get(uid, cid):
    row = _class(cid)
    if not row:
        return None, "Класс не найден"
    owner = row["owner_id"] == uid
    if not owner and not _member(row["id"], uid):
        return None, "Нет доступа к этому классу"
    owner_row = db.one("SELECT id, nick, avatar FROM users WHERE id=?", (row["owner_id"],))
    stats = _class_stats(row)
    base = {
        "id": row["id"], "name": row["name"], "subject": row["subject"],
        "subjectLabel": SUBJECTS.get(row["subject"], SUBJECTS["python"]),
        "description": row["description"], "createdAt": row["created_at"],
        "archived": bool(row["archived"]),
        "code": row["code"] if owner else "",
        "owner": {"id": owner_row["id"], "nick": owner_row["nick"], "avatar": owner_row["avatar"]} if owner_row else None,
        "membersCount": len(stats["members"]), "assignmentsCount": len(stats["assignments"]),
    }
    if owner:
        return {
            "classroom": base, "role": "owner",
            "assignments": stats["assignments"], "members": stats["members"],
            "stats": {"members": len(stats["members"]), "assignments": len(stats["assignments"]),
                      "avgPct": stats["avgPct"], "done": stats["done"], "total": stats["total"],
                      "overdue": stats["overdue"]},
        }, None
    me = stats["byUser"].get(uid)
    my_progress = {p["assignmentId"]: p for p in (me["progress"] if me else [])}
    assignments = []
    for a in stats["assignments"]:
        p = my_progress.get(a["id"], {"done": 0, "total": 0, "pct": 0, "status": "active",
                                      "href": "", "icon": "📌", "title": a["title"]})
        assignments.append({**a, "progress": p})
    return {
        "classroom": base, "role": "student",
        "assignments": assignments,
        "leaderboard": [{"id": m["id"], "nick": m["nick"], "avatar": m["avatar"],
                         "level": m["level"], "pct": m["pct"]}
                        for m in sorted(stats["members"], key=lambda x: (-x["pct"], x["nick"]))],
        "stats": {"members": len(stats["members"]), "assignments": len(stats["assignments"]),
                  "myPct": me["pct"] if me else 0, "done": me["done"] if me else 0,
                  "total": me["total"] if me else 0, "overdue": me["overdue"] if me else 0},
    }, None


def update(uid, cid, data):
    row, err = _owner_class(cid, uid)
    if err:
        return None, err
    if "name" in data:
        name = _text(data.get("name"), 80)
        if len(name) < 3:
            return None, "Название класса — минимум 3 символа"
        db.ex("UPDATE classrooms SET name=? WHERE id=?", (name, row["id"]))
    if "description" in data:
        db.ex("UPDATE classrooms SET description=? WHERE id=?", (_text(data.get("description"), 400), row["id"]))
    if "subject" in data and data.get("subject") in SUBJECTS:
        db.ex("UPDATE classrooms SET subject=? WHERE id=?", (data["subject"], row["id"]))
    if "archived" in data:
        db.ex("UPDATE classrooms SET archived=? WHERE id=?", (1 if data.get("archived") else 0, row["id"]))
    return get(uid, row["id"])


def rotate_code(uid, cid):
    row, err = _owner_class(cid, uid)
    if err:
        return None, err
    code = _new_code()
    db.ex("UPDATE classrooms SET code=? WHERE id=?", (code, row["id"]))
    return {"code": code}, None


def _delete_class(cid):
    db.ex("DELETE FROM classroom_members WHERE classroom_id=?", (cid,))
    db.ex("DELETE FROM classroom_assignments WHERE classroom_id=?", (cid,))
    db.ex("DELETE FROM classrooms WHERE id=?", (cid,))


def delete(uid, cid):
    row, err = _owner_class(cid, uid)
    if err:
        return None, err
    _delete_class(row["id"])
    return {"ok": True, "deleted": row["id"]}, None


def leave(uid, cid):
    row = _class(cid)
    if not row:
        return None, "Класс не найден"
    if row["owner_id"] == uid:
        return None, "Учитель не может выйти из своего класса — его можно удалить"
    if not _member(row["id"], uid):
        return None, "Ты не состоишь в этом классе"
    db.ex("DELETE FROM classroom_members WHERE classroom_id=? AND user_id=?", (row["id"], uid))
    return {"ok": True}, None


def remove_member(uid, cid, member_uid):
    row, err = _owner_class(cid, uid)
    if err:
        return None, err
    target = _member(row["id"], member_uid)
    if not target:
        return None, "Ученик не найден в классе"
    db.ex("DELETE FROM classroom_members WHERE classroom_id=? AND user_id=?", (row["id"], member_uid))
    notify(member_uid, "class", "Ты больше не в классе",
           f"Учитель убрал тебя из класса «{row['name']}»", "classes.html")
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


def add_assignment(uid, cid, data):
    row, err = _owner_class(cid, uid)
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
        course = db.one("SELECT * FROM courses WHERE id=? AND published=1", (course_id,))
        if not course:
            return None, "Курс не найден"
        title, ref = course["title"], str(course_id)
    elif kind == "track":
        track = tracks.get_track(ref, None)
        if not track:
            return None, "Трек не найден"
        title = track["title"]
    elif kind == "project":
        project = db.one("SELECT * FROM projects WHERE slug=? AND published=1", (ref,))
        if not project:
            return None, "Проект не найден"
        title = project["title"]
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
    duplicate = db.one("""SELECT id FROM classroom_assignments
                          WHERE classroom_id=? AND kind=? AND ref=?""", (row["id"], kind, ref))
    if duplicate:
        return None, "Такое задание уже есть в классе"
    count = db.one("SELECT COUNT(*) c FROM classroom_assignments WHERE classroom_id=?", (row["id"],))["c"]
    if count >= MAX_ASSIGNMENTS:
        return None, "В классе уже максимум заданий"
    cur = db.ex("""INSERT INTO classroom_assignments(classroom_id, kind, ref, title, note, target,
                                                   due_at, created_by, created_at)
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (row["id"], kind, ref, title, note, target, due or None, uid, db.now()))
    for m in db.q("SELECT user_id FROM classroom_members WHERE classroom_id=?", (row["id"],)):
        notify(m["user_id"], "class", "Новое задание в классе",
               f"«{row['name']}» · {title}" + (f" · до {due}" if due else ""),
               f"classes.html?id={row['id']}")
    return {"ok": True, "id": cur.lastrowid, "title": title}, None


def delete_assignment(uid, cid, aid):
    row, err = _owner_class(cid, uid)
    if err:
        return None, err
    target = db.one("SELECT * FROM classroom_assignments WHERE id=? AND classroom_id=?", (aid, row["id"]))
    if not target:
        return None, "Задание не найдено"
    db.ex("DELETE FROM classroom_assignments WHERE id=?", (target["id"],))
    return {"ok": True, "deleted": target["id"]}, None


# ---------------------------------------------------------------- опции и админ
def options():
    courses = db.q("""SELECT c.id, c.title, c.icon,
                             (SELECT COUNT(*) FROM lessons l WHERE l.course_id=c.id AND l.published=1) lessons
                      FROM courses c WHERE c.published=1 ORDER BY c.order_idx, c.id""")
    track_rows = db.q("SELECT slug, title, icon FROM tracks WHERE published=1 ORDER BY order_idx, id")
    project_rows = db.q("SELECT slug, title, icon FROM projects WHERE published=1 ORDER BY order_idx, id")
    numbers = [{"ege": n["ege"], "title": n["title"], "real": n["real"], "topic": n["topic"]}
               for n in exam.numbers_payload() if n["real"] or n["generated"]]
    return {
        "courses": [{"id": r["id"], "title": r["title"], "icon": r["icon"], "lessons": r["lessons"]}
                    for r in courses],
        "tracks": [{"slug": r["slug"], "title": r["title"], "icon": r["icon"]} for r in track_rows],
        "projects": [{"slug": r["slug"], "title": r["title"], "icon": r["icon"]} for r in project_rows],
        "exam": numbers,
        "kinds": [{"id": k, "label": v} for k, v in KINDS.items()],
        "subjects": [{"id": k, "label": v} for k, v in SUBJECTS.items()],
    }


def admin_list():
    rows = db.q("""SELECT c.*, u.nick AS owner_nick, u.avatar AS owner_avatar,
                     (SELECT COUNT(*) FROM classroom_members m WHERE m.classroom_id=c.id) AS members,
                     (SELECT COUNT(*) FROM classroom_assignments a WHERE a.classroom_id=c.id) AS assignments
                   FROM classrooms c JOIN users u ON u.id=c.owner_id
                   ORDER BY c.id DESC LIMIT 200""")
    out = []
    for r in rows:
        d = dict(r)
        d["subjectLabel"] = SUBJECTS.get(r["subject"], SUBJECTS["python"])
        d["archived"] = bool(r["archived"])
        out.append(d)
    return out


def admin_delete(cid):
    row = _class(cid)
    if not row:
        return None, "Класс не найден"
    _delete_class(row["id"])
    return {"ok": True, "deleted": row["id"]}, None
