"""Личная библиотека преподавателя: курсы, уроки и импорт материалов.

Системные курсы живут без организации (org_id IS NULL) и доступны всем.
Курсы преподавателя привязаны к организации, имеют владельца и видимость:
  private — только владелец и владелец организации;
  org     — все преподаватели организации;
  public  — все пользователи (ставится администратором/каталогом).
"""
import html
import json
import re
import secrets
import time
from html.parser import HTMLParser

import db
import orgs

VISIBILITIES = {"private": "Только я", "org": "Организация", "public": "Публичный"}
DIFFICULTIES = {"EASY": "Лёгкий", "MEDIUM": "Средний", "HARD": "Сложный"}
MAX_LESSON_BLOCKS = 80
MAX_BLOCK_CHARS = 60_000

ALLOWED_TAGS = {
    "p", "b", "strong", "i", "em", "code", "br", "ul", "ol", "li", "h3", "h4",
    "blockquote", "span", "div", "pre", "a", "table", "thead", "tbody", "tr", "th", "td",
}
VOID_TAGS = {"br"}
DROP_CONTENT_TAGS = {"script", "style", "iframe", "object", "embed", "template"}
ALLOWED_ATTRS = {"a": {"href"}, "span": {"class"}, "div": {"class"},
                 "code": {"class"}, "pre": {"class"}, "table": {"class"},
                 "th": {"class"}, "td": {"class"}}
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


def _course(cid):
    try:
        return db.one("SELECT * FROM courses WHERE id=?", (int(cid),))
    except (TypeError, ValueError):
        return None


def _lesson(lid):
    try:
        return db.one("""SELECT l.*, c.org_id, c.owner_id, c.title course_title, c.visibility
                         FROM lessons l JOIN courses c ON c.id=l.course_id
                         WHERE l.id=?""", (int(lid),))
    except (TypeError, ValueError):
        return None


def _visibility(row):
    return row["visibility"] or "public"


def can_view(uid, course):
    if not course:
        return False
    if not course["org_id"]:
        return bool(course["published"])
    if course["owner_id"] == uid:
        return True
    role = orgs.role_for(uid, course["org_id"])
    vis = _visibility(course)
    if vis == "private":
        return role == "owner"
    if vis == "org":
        return role is not None
    return True


def can_manage(uid, course):
    if not course or not course["org_id"]:
        return False
    if course["owner_id"] == uid:
        return True
    return orgs.role_for(uid, course["org_id"]) in orgs.MANAGER_ROLES


def _owner(row):
    if not row["owner_id"]:
        return None
    u = db.one("SELECT id, nick, avatar FROM users WHERE id=?", (row["owner_id"],))
    return {"id": u["id"], "nick": u["nick"], "avatar": u["avatar"]} if u else None


def _org(row):
    if not row["org_id"]:
        return None
    o = db.one("SELECT id, name FROM organizations WHERE id=?", (row["org_id"],))
    return {"id": o["id"], "name": o["name"]} if o else None


def card(row, uid):
    lessons = db.one("SELECT COUNT(*) c FROM lessons WHERE course_id=? AND published=1", (row["id"],))["c"]
    return {
        "id": row["id"], "title": row["title"], "icon": row["icon"],
        "description": row["description"], "difficulty": row["difficulty"],
        "visibility": _visibility(row), "visibilityLabel": VISIBILITIES.get(_visibility(row), "Публичный"),
        "published": bool(row["published"]), "lessons": int(lessons or 0),
        "owner": _owner(row), "org": _org(row), "sourceId": row["source_course_id"],
        "canManage": can_manage(uid, row), "canView": can_view(uid, row),
        "createdAt": row["created_at"], "updatedAt": row["updated_at"],
    }


def _org_ids(uid):
    return [r["org_id"] for r in db.q(
        "SELECT org_id FROM org_members WHERE user_id=? AND status='active'", (uid,))]


def list_library(uid):
    org_ids = _org_ids(uid)
    mine, shared = [], []
    if org_ids:
        marks = ",".join("?" * len(org_ids))
        rows = db.q(f"SELECT * FROM courses WHERE org_id IN ({marks}) ORDER BY updated_at DESC, id DESC",
                    tuple(org_ids))
        for row in rows:
            if not can_view(uid, row):
                continue
            (mine if row["owner_id"] == uid else shared).append(card(row, uid))
    system = [card(r, uid) for r in db.q(
        """SELECT * FROM courses WHERE org_id IS NULL AND published=1
           ORDER BY order_idx, id""")]
    creatable = [o for o in orgs.list_for(uid)["orgs"] if o["canManage"]]
    return {"mine": mine, "shared": shared, "system": system, "orgs": creatable,
            "visibilities": [{"key": k, "label": v} for k, v in VISIBILITIES.items() if k != "public"],
            "difficulties": [{"key": k, "label": v} for k, v in DIFFICULTIES.items()]}


def get(uid, cid):
    row = _course(cid)
    if not row:
        return None, "Курс не найден"
    if not can_view(uid, row):
        return None, "Нет доступа к этому курсу"
    lessons = []
    for l in db.q("SELECT * FROM lessons WHERE course_id=? ORDER BY order_idx, id", (row["id"],)):
        lessons.append({
            "id": l["id"], "title": l["title"], "icon": l["icon"],
            "description": l["description"], "difficulty": l["difficulty"],
            "published": bool(l["published"]), "orderIdx": l["order_idx"],
            "blocks": db.jload(l["blocks"], []),
        })
    return {"course": card(row, uid), "lessons": lessons,
            "canManage": can_manage(uid, row)}, None


def assignable_courses(uid):
    rows = db.q("SELECT * FROM courses WHERE published=1 ORDER BY order_idx, id")
    return [r for r in rows if can_view(uid, r)]


def catalog_courses():
    return db.q("""SELECT * FROM courses WHERE published=1
                   AND (org_id IS NULL OR visibility='public')
                   ORDER BY order_idx, id""")


def _check_org(uid, org_id):
    if org_id in (None, "", 0):
        org = orgs.ensure_personal(db.one("SELECT * FROM users WHERE id=?", (uid,)))
        org_id = org["id"]
    try:
        org_id = int(org_id)
    except (TypeError, ValueError):
        return None, "Организация не найдена"
    if orgs.role_for(uid, org_id) not in orgs.MANAGER_ROLES:
        return None, "Нельзя добавлять материалы в эту организацию"
    if not db.one("SELECT id FROM organizations WHERE id=? AND status='active'", (org_id,)):
        return None, "Организация в архиве"
    return org_id, None


def create(user, data):
    if user["is_guest"]:
        return None, "Материалы доступны только зарегистрированным пользователям"
    org_id, err = _check_org(user["id"], data.get("orgId"))
    if err:
        return None, err
    title = _text(data.get("title"), 100)
    if len(title) < 3:
        return None, "Название курса — минимум 3 символа"
    vis = data.get("visibility") if data.get("visibility") in ("private", "org") else "private"
    icon = _text(data.get("icon"), 8) or "📘"
    desc = _text(data.get("description"), 600)
    diff = data.get("difficulty") if data.get("difficulty") in DIFFICULTIES else "EASY"
    order = db.one("SELECT COALESCE(MAX(order_idx),0)+1 n FROM courses WHERE org_id=?", (org_id,))["n"]
    slug = f"u{user['id']}-{int(time.time())}-{secrets.token_hex(2)}"
    cur = db.ex("""INSERT INTO courses(slug, title, icon, description, difficulty, required_level,
                                order_idx, published, org_id, owner_id, visibility, created_at, updated_at)
                   VALUES(?,?,?,?,?,?,?,1,?,?,?,?,?)""",
                (slug, title, icon, desc, diff, int(data.get("requiredLevel") or 1),
                 order, org_id, user["id"], vis, db.now(), db.now()))
    course = _course(cur.lastrowid)
    return {"course": card(course, user["id"])}, None


def update(uid, cid, data):
    row = _course(cid)
    if not row:
        return None, "Курс не найден"
    if not can_manage(uid, row):
        return None, "Редактировать курс может только его автор или преподаватель организации"
    fields = {
        "title": ("title", 100, _text),
        "icon": ("icon", 8, _text),
        "description": ("description", 600, _text),
    }
    sets, vals = [], []
    for key, (col, limit, fn) in fields.items():
        if key in data:
            value = fn(data.get(key), limit)
            if key == "title" and len(value) < 3:
                return None, "Название курса — минимум 3 символа"
            sets.append(f"{col}=?")
            vals.append(value)
    if data.get("difficulty") in DIFFICULTIES:
        sets.append("difficulty=?")
        vals.append(data["difficulty"])
    if "visibility" in data and data["visibility"] in ("private", "org"):
        sets.append("visibility=?")
        vals.append(data["visibility"])
    if "published" in data:
        sets.append("published=?")
        vals.append(1 if data["published"] else 0)
    if sets:
        sets.append("updated_at=?")
        vals += [db.now(), row["id"]]
        db.ex(f"UPDATE courses SET {','.join(sets)} WHERE id=?", vals)
    res, err = get(uid, row["id"])
    return res, err


def delete(uid, cid):
    row = _course(cid)
    if not row:
        return None, "Курс не найден"
    if not can_manage(uid, row):
        return None, "Удалить курс может только его автор или преподаватель организации"
    lids = [r["id"] for r in db.q("SELECT id FROM lessons WHERE course_id=?", (row["id"],))]
    for lid in lids:
        db.ex("DELETE FROM progress WHERE lesson_id=?", (lid,))
        db.ex("DELETE FROM attempts WHERE lesson_id=?", (lid,))
    db.ex("DELETE FROM lessons WHERE course_id=?", (row["id"],))
    db.ex("DELETE FROM classroom_assignments WHERE kind='course' AND ref=?", (str(row["id"]),))
    db.ex("DELETE FROM courses WHERE id=?", (row["id"],))
    return {"ok": True, "deletedLessons": len(lids)}, None


def duplicate(user, cid, data):
    source = _course(cid)
    if not source:
        return None, "Курс не найден"
    if not can_view(user["id"], source):
        return None, "Нет доступа к этому курсу"
    org_id, err = _check_org(user["id"], data.get("orgId"))
    if err:
        return None, err
    title = _text(data.get("title"), 100) or f"{source['title']} · копия"
    if len(title) < 3:
        return None, "Название курса — минимум 3 символа"
    vis = data.get("visibility") if data.get("visibility") in ("private", "org") else "private"
    order = db.one("SELECT COALESCE(MAX(order_idx),0)+1 n FROM courses WHERE org_id=?", (org_id,))["n"]
    slug = f"u{user['id']}-{int(time.time())}-{secrets.token_hex(2)}"
    cur = db.ex("""INSERT INTO courses(slug, title, icon, description, difficulty, required_level,
                                order_idx, published, org_id, owner_id, visibility, source_course_id,
                                created_at, updated_at)
                   VALUES(?,?,?,?,?,?,?,1,?,?,?,?,?,?)""",
                (slug, title, source["icon"], source["description"], source["difficulty"],
                 source["required_level"], order, org_id, user["id"], vis, source["id"],
                 db.now(), db.now()))
    new_id = cur.lastrowid
    for l in db.q("SELECT * FROM lessons WHERE course_id=? ORDER BY order_idx, id", (source["id"],)):
        db.ex("""INSERT INTO lessons(course_id, slug, title, icon, description, difficulty, order_idx,
                                    blocks, published, created_at, updated_at)
                 VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
              (new_id, f"copy-{new_id}-{l['id']}", l["title"], l["icon"], l["description"],
               l["difficulty"], l["order_idx"], l["blocks"], l["published"], db.now(), db.now()))
    res, err = get(user["id"], new_id)
    return res, err


# ---------------------------------------------------------------- уроки
def add_lesson(uid, cid, data):
    row = _course(cid)
    if not row:
        return None, "Курс не найден"
    if not can_manage(uid, row):
        return None, "Добавлять уроки может только автор курса или преподаватель организации"
    title = _text(data.get("title"), 120)
    if len(title) < 2:
        return None, "Название урока — минимум 2 символа"
    icon = _text(data.get("icon"), 8) or "📖"
    desc = _text(data.get("description"), 400)
    diff = data.get("difficulty") if data.get("difficulty") in DIFFICULTIES else "EASY"
    order = db.one("SELECT COALESCE(MAX(order_idx),0)+1 n FROM lessons WHERE course_id=?", (row["id"],))["n"]
    cur = db.ex("""INSERT INTO lessons(course_id, slug, title, icon, description, difficulty, order_idx,
                                blocks, published, created_at, updated_at)
                   VALUES(?,?,?,?,?,?,?,?,1,?,?)""",
                (row["id"], f"lesson-{row['id']}-{int(time.time())}", title, icon, desc, diff,
                 order, "[]", db.now(), db.now()))
    return {"id": cur.lastrowid, "title": title}, None


def update_lesson(uid, lid, data):
    row = _lesson(lid)
    if not row:
        return None, "Урок не найден"
    course = _course(row["course_id"])
    if not can_manage(uid, course):
        return None, "Редактировать урок может только автор курса или преподаватель организации"
    sets, vals = [], []
    for key, col, limit in (("title", "title", 120), ("icon", "icon", 8),
                            ("description", "description", 400)):
        if key in data:
            value = _text(data.get(key), limit)
            if key == "title" and len(value) < 2:
                return None, "Название урока — минимум 2 символа"
            sets.append(f"{col}=?")
            vals.append(value)
    if data.get("difficulty") in DIFFICULTIES:
        sets.append("difficulty=?")
        vals.append(data["difficulty"])
    if "published" in data:
        sets.append("published=?")
        vals.append(1 if data["published"] else 0)
    if "blocks" in data:
        blocks, err = normalize_blocks(data.get("blocks"))
        if err:
            return None, err
        sets.append("blocks=?")
        vals.append(json.dumps(blocks, ensure_ascii=False))
    if sets:
        sets.append("updated_at=?")
        vals += [db.now(), row["id"]]
        db.ex(f"UPDATE lessons SET {','.join(sets)} WHERE id=?", vals)
    return {"ok": True, "id": row["id"]}, None


def delete_lesson(uid, lid):
    row = _lesson(lid)
    if not row:
        return None, "Урок не найден"
    course = _course(row["course_id"])
    if not can_manage(uid, course):
        return None, "Удалить урок может только автор курса или преподаватель организации"
    db.ex("DELETE FROM progress WHERE lesson_id=?", (row["id"],))
    db.ex("DELETE FROM attempts WHERE lesson_id=?", (row["id"],))
    db.ex("DELETE FROM lessons WHERE id=?", (row["id"],))
    return {"ok": True, "id": row["id"]}, None


# ---------------------------------------------------------------- блоки
def _strings(value, limit=20, each=200):
    if not isinstance(value, list):
        return []
    return [_text(x, each) for x in value[:limit] if str(x or "").strip()]


def _html_strings(value, limit=20):
    if not isinstance(value, list):
        return []
    return [sanitize_html(x) for x in value[:limit] if str(x or "").strip()]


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
