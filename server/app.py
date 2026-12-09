"""Python Quest — веб-сервер и API на стандартной библиотеке Python.

Запуск:  python3 server/app.py         (порт 8000, адрес 0.0.0.0)
Зависимостей нет: sqlite3 + http.server + собственный безопасный запуск кода.
"""
import json
import os
import random
import re
import sys
import threading
import time
import traceback
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))
sys.path.insert(0, os.path.join(ROOT, "content"))

import ai        # noqa: E402
import analytics  # noqa: E402
import auth      # noqa: E402
import classrooms  # noqa: E402
import community  # noqa: E402
import db        # noqa: E402
import exam      # noqa: E402
import exam_bank  # noqa: E402
import game      # noqa: E402
import library   # noqa: E402
import orgs      # noqa: E402
import progression  # noqa: E402
import projects  # noqa: E402
import runner    # noqa: E402
import scene     # noqa: E402
import seed      # noqa: E402
import tracks    # noqa: E402
from catalog import AVATARS, EXAMPLES   # noqa: E402

PUBLIC = os.path.join(ROOT, "public")
MIME = {
    ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".ico": "image/x-icon",
    ".woff2": "font/woff2", ".woff": "font/woff", ".txt": "text/plain; charset=utf-8",
    ".webmanifest": "application/manifest+json",
}


class HttpError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


ROUTES = []


def route(method, pattern, auth_required=False, admin=False):
    def deco(fn):
        ROUTES.append((method, re.compile("^" + pattern + "$"), fn, auth_required, admin))
        return fn
    return deco


class Ctx:
    def __init__(self, handler, params, query, body, user):
        self.h, self.params, self.query, self.body, self.user = handler, params, query, body, user

    def uid(self):
        return self.user["id"]

    def need(self, *keys):
        for k in keys:
            if k not in self.body:
                raise HttpError(400, f"Не передано поле «{k}»")
        return [self.body[k] for k in keys]

    def fresh(self):
        return db.one("SELECT * FROM users WHERE id=?", (self.uid(),))


def me_payload(u):
    return db.public_user(u)


# ============================================================ AUTH
@route("POST", r"/api/auth/register")
def r_register(c):
    data, err = auth.register(c.body.get("nick"), c.body.get("password"), c.body.get("avatar") or "🐍")
    if err:
        raise HttpError(400, err)
    return data


@route("POST", r"/api/auth/login")
def r_login(c):
    data, err = auth.login(c.body.get("nick"), c.body.get("password"))
    if err:
        raise HttpError(400, err)
    return data


@route("POST", r"/api/auth/guest")
def r_guest(c):
    return auth.guest()


@route("POST", r"/api/auth/logout", auth_required=True)
def r_logout(c):
    auth.drop_token(c.h.token)
    return {"ok": True}


@route("GET", r"/api/me", auth_required=True)
def r_me(c):
    return {"user": me_payload(c.user)}


@route("PATCH", r"/api/me", auth_required=True)
def r_me_patch(c):
    avatar = c.body.get("avatar")
    hero_class = c.body.get("heroClass")
    if avatar is not None:
        owned_avatars = set(AVATARS[:6])
        for row in db.q("""SELECT p.effect FROM inventory i JOIN products p ON p.id=i.product_id
                           WHERE i.user_id=? AND p.category='cosmetic'""", (c.uid(),)):
            eff = db.jload(row["effect"], {})
            if eff.get("avatar"):
                owned_avatars.add(eff["avatar"])
        if avatar not in owned_avatars:
            raise HttpError(400, "Этот аватар нужно купить в магазине")
        db.ex("UPDATE users SET avatar=? WHERE id=?", (avatar, c.uid()))
    if hero_class:
        db.ex("UPDATE users SET hero_class=? WHERE id=?", (str(hero_class)[:24], c.uid()))
    return {"user": me_payload(c.fresh())}


@route("POST", r"/api/me/reset", auth_required=True)
def r_me_reset(c):
    for t in ("progress", "attempts", "activity", "user_achievements", "user_quests", "dailies",
              "inventory", "raid_hits", "exam_attempts", "review_items", "user_skills",
              "project_submissions", "track_enrollments", "notifications"):
        db.ex(f"DELETE FROM {t} WHERE user_id=?", (c.uid(),))
    db.ex("""UPDATE users SET xp=0, gold=300, gems=5, hp=100, mp=60, streak=0, counters='{}',
             boosters='{}', equipped='{}', last_active=? WHERE id=?""", (db.today(), c.uid()))
    db.touch_activity(c.uid())
    return {"user": me_payload(c.fresh())}


@route("POST", r"/api/ping", auth_required=True)
def r_ping(c):
    db.touch_activity(c.uid(), minutes=1)
    return {"ok": True}


# ============================================================ CONTENT
def course_payload(row, user=None):
    lessons = db.q("SELECT id FROM lessons WHERE course_id=? AND published=1", (row["id"],))
    done = 0
    if user:
        ids = [l["id"] for l in lessons]
        if ids:
            marks = ",".join("?" * len(ids))
            done = db.one(f"SELECT COUNT(*) c FROM progress WHERE user_id=? AND completed=1 AND lesson_id IN ({marks})",
                          (user["id"], *ids))["c"]
    lvl = db.level_info(user["xp"])["level"] if user else 1
    return {
        "id": row["id"], "slug": row["slug"], "title": row["title"], "icon": row["icon"],
        "description": row["description"], "difficulty": row["difficulty"],
        "requiredLevel": row["required_level"], "orderIdx": row["order_idx"],
        "lessonsCount": len(lessons), "completedCount": done,
        "pct": round(done / len(lessons) * 100) if lessons else 0,
        "locked": bool(user and lvl < row["required_level"]),
        "createdAt": row["created_at"], "updatedAt": row["updated_at"], "published": bool(row["published"]),
        "orgId": row["org_id"], "ownerId": row["owner_id"],
        "visibility": row["visibility"] or "public", "sourceId": row["source_course_id"],
    }


@route("GET", r"/api/courses")
def r_courses(c):
    rows = library.catalog_courses()
    return {"courses": [course_payload(r, c.user) for r in rows]}


@route("GET", r"/api/courses/(\d+)")
def r_course(c):
    row = db.one("SELECT * FROM courses WHERE id=?", (int(c.params[0]),))
    if not row:
        raise HttpError(404, "Курс не найден")
    course = course_payload(row, c.user)
    lessons = []
    for i, l in enumerate(db.q("SELECT * FROM lessons WHERE course_id=? AND published=1 ORDER BY order_idx, id", (row["id"],))):
        blocks = game.lesson_blocks(l)
        pr = game.progress_dict(c.uid(), l) if c.user else {"pct": 0, "done": 0, "total": 0, "completed": False}
        lessons.append({
            "id": l["id"], "title": l["title"], "icon": l["icon"], "description": l["description"],
            "difficulty": l["difficulty"], "orderIdx": i,
            "quizCount": sum(1 for b in blocks if game.is_quiz(b["type"])),
            "monsterCount": sum(1 for b in blocks if b["type"] == "monster"),
            "blocksCount": len(blocks), "progress": pr,
            "xpTotal": sum(game.XP_BY_TYPE.get(b["type"], 0) for b in blocks if game.is_quiz(b["type"]))
                       + sum(b["data"].get("reward", {}).get("xp", 0) for b in blocks
                             if b["type"] in ("monster", "canvas", "maze")),
        })
    return {"course": course, "lessons": lessons}


def get_lesson_or_404(lid):
    row = db.one("SELECT * FROM lessons WHERE id=?", (int(lid),))
    if not row:
        raise HttpError(404, "Урок не найден")
    return row


@route("GET", r"/api/lessons/(\d+)")
def r_lesson(c):
    l = get_lesson_or_404(c.params[0])
    course = db.one("SELECT * FROM courses WHERE id=?", (l["course_id"],))
    blocks = game.lesson_blocks(l)
    siblings = db.q("SELECT id FROM lessons WHERE course_id=? AND published=1 ORDER BY order_idx, id", (l["course_id"],))
    ids = [s["id"] for s in siblings]
    idx = ids.index(l["id"]) if l["id"] in ids else 0
    pr = game.progress_dict(c.uid(), l) if c.user else None
    if c.user:
        db.touch_activity(c.uid())
    lvl = db.level_info(c.user["xp"])["level"] if c.user else 1
    return {
        "lesson": {
            "id": l["id"], "title": l["title"], "icon": l["icon"], "description": l["description"],
            "difficulty": l["difficulty"], "courseId": l["course_id"],
            "blocks": [game.sanitize_block(b) for b in blocks],
            "quizCount": sum(1 for b in blocks if game.is_quiz(b["type"])),
            "monsterCount": sum(1 for b in blocks if b["type"] == "monster"),
        },
        "course": course_payload(course, c.user) if course else None,
        "progress": pr,
        "prevId": ids[idx - 1] if idx > 0 else None,
        "nextId": ids[idx + 1] if idx + 1 < len(ids) else None,
        "locked": bool(course and lvl < course["required_level"]),
        "position": {"index": idx + 1, "total": len(ids)},
    }


@route("POST", r"/api/lessons/(\d+)/check", auth_required=True)
def r_check(c):
    l = get_lesson_or_404(c.params[0])
    block_id, answer = c.need("blockId", "answer")
    blocks = game.lesson_blocks(l)
    block = game.find_block(blocks, block_id)
    if not block:
        raise HttpError(404, "Блок не найден")
    if not game.is_quiz(block["type"]):
        raise HttpError(400, "Этот блок проверяется запуском кода")
    pr = game.progress_row(c.uid(), l["id"])
    already = block_id in db.jload(pr["solved"], [])
    correct, message = game.check_answer(block, answer)
    db.ex("INSERT INTO attempts(user_id,lesson_id,block_id,kind,correct,created_at) VALUES(?,?,?,?,?,?)",
          (c.uid(), l["id"], str(block_id), block["type"], int(correct), db.now()))
    analytics.record_lesson_attempt(c.uid(), l["id"], block, correct,
                                    seconds=int(c.body.get("seconds") or 0))
    rewards, unlocked = {"xp": 0, "gold": 0}, []
    if correct and not already:
        xp = game.XP_BY_TYPE.get(block["type"], 10)
        game.mark_solved(c.uid(), l["id"], block_id)
        rewards = db.grant(c.uid(), xp=xp, gold=game.GOLD_BY_TYPE.get(block["type"], 5), hp=2, mp=1, tasks=1)
        db.bump(c.uid(), "quizzes", 1)
        db.raid_damage(c.uid(), 2)
        unlocked = db.check_achievements(c.uid())
    elif not correct and block["type"] != "quiz_blitz":
        # Блиц — без штрафа за ошибку: он проверяет скорость, а не наказывает за промах.
        bonuses = game.equipped_bonuses(c.fresh())
        loss = max(1, int(round(3 * (1 - min(0.9, bonuses["defense"])))))
        db.grant(c.uid(), hp=-loss)
        rewards = {"xp": 0, "gold": 0, "hp": -loss}
    u = c.fresh()
    return {"correct": correct, "already": already, "message": message, "rewards": rewards,
            "unlocked": unlocked, "user": db.public_user(u), "progress": game.progress_dict(c.uid(), l)}


@route("POST", r"/api/lessons/(\d+)/blitz", auth_required=True)
def r_blitz_check(c):
    """Мгновенная проверка одного утверждения блица — ответы остаются на сервере."""
    l = get_lesson_or_404(c.params[0])
    block_id, index, value = c.need("blockId", "index", "value")
    block = game.find_block(game.lesson_blocks(l), block_id)
    if not block or block["type"] != "quiz_blitz":
        raise HttpError(404, "Блиц не найден")
    items = (block.get("data") or {}).get("items") or []
    try:
        idx = int(index)
    except Exception:
        raise HttpError(400, "Неверный номер утверждения")
    if idx < 0 or idx >= len(items):
        raise HttpError(400, "Неверный номер утверждения")
    correct = bool(value) == bool(items[idx].get("answer"))
    return {"correct": correct}


@route("POST", r"/api/lessons/(\d+)/run", auth_required=True)
def r_lesson_run(c):
    l = get_lesson_or_404(c.params[0])
    code = c.body.get("code", "")
    block_id = c.body.get("blockId")
    blocks = game.lesson_blocks(l)
    block = game.find_block(blocks, block_id) if block_id else None
    db.bump(c.uid(), "runs", 1)
    if block and block["type"] in ("monster", "canvas", "maze"):
        d = block["data"]
        if block["type"] == "canvas":
            res = scene.canvas_check(d, code)
        elif block["type"] == "maze":
            res = scene.maze_check(d, code)
        else:
            res = runner.run_safe(code, stdin=c.body.get("stdin", d.get("stdin", "")), tests=d.get("tests"),
                                  expected_output=d.get("expectedOutput"), required_pattern=d.get("requiredPattern"),
                                  forbidden_pattern=d.get("forbiddenPattern"))
        pr = game.progress_row(c.uid(), l["id"])
        already = block_id in db.jload(pr["defeated"], [])
        rewards, unlocked, defeated, raid = {"xp": 0, "gold": 0}, [], False, None
        if res.get("success") and not already:
            bonuses = game.equipped_bonuses(c.fresh())
            base_xp = d.get("reward", {}).get("xp", 60)
            xp = base_xp
            gold = d.get("reward", {}).get("gold", 15)
            game.mark_solved(c.uid(), l["id"], block_id, monster=True)
            rewards = db.grant(c.uid(), xp=xp, gold=gold, hp=5, mp=2, tasks=1)
            if block["type"] == "monster":
                db.bump(c.uid(), "monsters", 1)
                damage = int(round(base_xp * (1 + bonuses["damage"])))
                raid = db.raid_damage(c.uid(), damage)
                res["raidDamage"] = damage
                res["raid"] = raid
            unlocked = db.check_achievements(c.uid())
            defeated = True
        # черновик кода сохраняем всегда
        drafts = db.jload(pr["drafts"], {})
        drafts[str(block_id)] = code[:20000]
        db.ex("UPDATE progress SET drafts=?, updated_at=? WHERE user_id=? AND lesson_id=?",
              (json.dumps(drafts, ensure_ascii=False), db.now(), c.uid(), l["id"]))
        payload = {"result": res, "defeated": defeated, "already": already, "rewards": rewards,
                   "unlocked": unlocked, "user": db.public_user(c.fresh()), "progress": game.progress_dict(c.uid(), l)}
        if raid is not None:
            payload["raid"] = raid
        return payload
    res = runner.run_safe(code, stdin=c.body.get("stdin", ""))
    return {"result": res, "user": db.public_user(c.fresh())}


@route("POST", r"/api/lessons/(\d+)/hint", auth_required=True)
def r_hint(c):
    l = get_lesson_or_404(c.params[0])
    (block_id,) = c.need("blockId")
    block = game.find_block(game.lesson_blocks(l), block_id)
    if not block:
        raise HttpError(404, "Блок не найден")
    hint = (block.get("data") or {}).get("hint") or "Подсказки к этому блоку нет — перечитай теорию выше."
    pr = game.progress_row(c.uid(), l["id"])
    used = db.jload(pr["hints"], [])
    u = c.fresh()
    free = 0
    inv = db.one("SELECT qty FROM inventory WHERE user_id=? AND product_id='cheatsheet'", (c.uid(),))
    if inv and inv["qty"] > 0:
        free = inv["qty"]
    if str(block_id) in used:
        return {"hint": hint, "cost": 0, "user": db.public_user(u), "repeated": True}
    if free:
        db.ex("UPDATE inventory SET qty=qty-1 WHERE user_id=? AND product_id='cheatsheet'", (c.uid(),))
        cost = 0
    else:
        if u["mp"] < 10:
            raise HttpError(400, "Недостаточно энергии. Она восстанавливается за правильные ответы и новую активность.")
        db.grant(c.uid(), mp=-10)
        cost = 10
    used.append(str(block_id))
    db.ex("UPDATE progress SET hints=? WHERE user_id=? AND lesson_id=?", (json.dumps(used), c.uid(), l["id"]))
    db.bump(c.uid(), "hints", 1)
    return {"hint": hint, "cost": cost, "freeTicket": bool(free), "user": db.public_user(c.fresh())}


@route("POST", r"/api/lessons/(\d+)/draft", auth_required=True)
def r_draft(c):
    l = get_lesson_or_404(c.params[0])
    block_id, code = c.need("blockId", "code")
    pr = game.progress_row(c.uid(), l["id"])
    drafts = db.jload(pr["drafts"], {})
    drafts[str(block_id)] = str(code)[:20000]
    db.ex("UPDATE progress SET drafts=?, updated_at=? WHERE user_id=? AND lesson_id=?",
          (json.dumps(drafts, ensure_ascii=False), db.now(), c.uid(), l["id"]))
    return {"ok": True}


@route("POST", r"/api/lessons/(\d+)/complete", auth_required=True)
def r_complete(c):
    l = get_lesson_or_404(c.params[0])
    data, err = game.try_complete(c.uid(), l)
    if err:
        raise HttpError(400, err)
    data["user"] = db.public_user(c.fresh())
    data["progress"] = game.progress_dict(c.uid(), l)
    nxt = db.one("""SELECT id FROM lessons WHERE course_id=? AND published=1 AND order_idx>
                    (SELECT order_idx FROM lessons WHERE id=?) ORDER BY order_idx LIMIT 1""",
                 (l["course_id"], l["id"]))
    data["nextId"] = nxt["id"] if nxt else None
    return data


@route("POST", r"/api/run")
def r_playground(c):
    code = c.body.get("code", "")
    res = runner.run_safe(code, stdin=c.body.get("stdin", ""))
    rewards = {"xp": 0, "gold": 0}
    if c.user:
        db.bump(c.uid(), "runs", 1)
        act = db.one("SELECT tasks FROM activity WHERE user_id=? AND day=?", (c.uid(), db.today()))
        if res.get("ok") and (act["tasks"] if act else 0) < 40:
            rewards = db.grant(c.uid(), xp=2)
        db.check_achievements(c.uid())
    return {"result": res, "rewards": rewards, "user": db.public_user(c.fresh()) if c.user else None}


@route("GET", r"/api/examples")
def r_examples(c):
    return {"examples": [{"title": t, "code": code} for t, code in EXAMPLES]}


# ============================================================ EXAM CONSTRUCTOR
EXAM_TTL = 60 * 60 * 2
EXAM_CACHE = {}
EXAM_LOCK = threading.Lock()


def _study_payload(uid):
    try:
        return analytics.study_payload(uid)
    except Exception:
        return None


def _exam_put(task, session_id=""):
    token = uuid.uuid4().hex
    now = time.time()
    with EXAM_LOCK:
        for key, entry in list(EXAM_CACHE.items()):
            if now - entry["ts"] > EXAM_TTL:
                EXAM_CACHE.pop(key, None)
        EXAM_CACHE[token] = {"ts": now, "task": task, "solved": False,
                             "session_id": str(session_id or "")[:64],
                             "attempted": False, "revealed": False}
    return token


def _exam_entry(token):
    with EXAM_LOCK:
        entry = EXAM_CACHE.get(token)
    if not entry:
        raise HttpError(404, "Задача устарела — сгенерируйте новую")
    return entry


def _exam_public(task, token):
    return {"token": token, "type": task["type"], "ege": task["ege"], "title": task["title"],
            "topic": task["topic"], "difficulty": task["difficulty"], "prompt": task["prompt"],
            "answerKind": task["answer_kind"], "checks": task["checks"], "attempts": task["attempts"],
            "source": task.get("source", "generated"), "sourceUrl": task.get("source_url", "")}


@route("GET", r"/api/exam/types")
def r_exam_types(c):
    solved = 0
    if c.user:
        solved = int(db.jload(c.user["counters"], {}).get("exam", 0))
    return {"types": exam.types_payload(), "solved": solved, "bank": exam_bank.counts_payload(),
            "numbers": exam.numbers_payload()}


@route("POST", r"/api/exam/session")
def r_exam_session(c):
    mode = c.body.get("mode") or "single"
    source = c.body.get("source") or "mixed"
    number = c.body.get("number")
    count = c.body.get("count") or 1
    session_id = c.body.get("sessionId") or uuid.uuid4().hex
    try:
        requested = int(count)
    except (TypeError, ValueError):
        requested = 1
    try:
        if mode == "review":
            if not c.user:
                raise HttpError(401, "Войди в аккаунт, чтобы повторять ошибки")
            items = analytics.review_items(c.uid(), max(1, min(requested, 50)), include_future=False)
            if not items:
                items = analytics.review_items(c.uid(), max(1, min(requested, 50)), include_future=True)
            tasks = [x["task"] for x in items]
            if not tasks:
                raise ValueError("Очередь повторения пуста — сначала реши несколько заданий")
        elif mode == "adaptive":
            pool = exam.available_numbers(source)
            if not pool:
                raise ValueError("Нет доступных заданий")
            n = max(1, min(requested, len(pool), 27))
            picked = (analytics.pick_adaptive_numbers(c.uid(), n, pool) if c.user
                      else random.sample(pool, min(n, len(pool))))
            tasks = exam.build_tasks("variant", None, n, source, numbers=picked)
        else:
            tasks = exam.build_tasks(mode, number, count, source)
    except ValueError as e:
        raise HttpError(400, str(e))
    out = []
    for i, task in enumerate(tasks):
        token = _exam_put(task, session_id)
        pub = _exam_public(task, token)
        pub["index"] = i
        out.append(pub)
    return {"tasks": out, "mode": mode, "source": source,
            "requested": requested, "count": len(out), "sessionId": session_id}


@route("POST", r"/api/exam/generate")
def r_exam_generate(c):
    type_id = c.body.get("typeId")
    if not type_id or type_id == "random":
        type_id = exam.random_type_id()
    if type_id not in exam.BY_ID:
        raise HttpError(400, "Неизвестный тип задания")
    try:
        task = exam.generate_verified(type_id)
    except ValueError as e:
        raise HttpError(503, str(e))
    token = _exam_put(task)
    return {"task": _exam_public(task, token)}


@route("POST", r"/api/exam/check")
def r_exam_check(c):
    token, given = c.need("token", "answer")
    entry = _exam_entry(token)
    task = entry["task"]
    correct = exam.answers_match(task["answer"], given)
    with EXAM_LOCK:
        revealed_before = bool(entry.get("solved"))
    try:
        seconds = int(c.body.get("seconds") or (time.time() - entry["ts"]))
    except (TypeError, ValueError):
        seconds = int(time.time() - entry["ts"])
    out = {"correct": correct}
    if c.user:
        analytics.record_exam_attempt(c.uid(), task, correct, given, seconds,
                                      hint_used=1 if revealed_before else 0,
                                      session_id=entry.get("session_id", ""))
        entry["attempted"] = True
    if correct:
        out["answer"] = str(task["answer"])
        out["explanation"] = task["explanation"]
        rewards = {"xp": 0, "gold": 0}
        with EXAM_LOCK:
            first_time = not entry["solved"]
            entry["solved"] = True
        if c.user and first_time:
            rewards = db.grant(c.uid(), xp=6, gold=2, tasks=1)
            db.bump(c.uid(), "exam", 1)
            out["unlocked"] = db.check_achievements(c.uid())
        out["rewards"] = rewards
        out["user"] = db.public_user(c.fresh()) if c.user else None
    else:
        out["hint"] = "Ответ не совпал. Проверьте вычисления или откройте разбор."
    if c.user:
        out["review"] = analytics.review_stats(c.uid())
    return out


@route("POST", r"/api/exam/reveal")
def r_exam_reveal(c):
    (token,) = c.need("token")
    entry = _exam_entry(token)
    task = entry["task"]
    with EXAM_LOCK:
        entry["solved"] = True   # разбор открыт — награда за задачу уже не начисляется
        entry["revealed"] = True
        attempted = bool(entry.get("attempted"))
    if c.user and not attempted:
        try:
            seconds = int(c.body.get("seconds") or (time.time() - entry["ts"]))
        except (TypeError, ValueError):
            seconds = int(time.time() - entry["ts"])
        analytics.record_exam_attempt(c.uid(), task, False, "", seconds, hint_used=1,
                                      session_id=entry.get("session_id", ""))
        entry["attempted"] = True
    out = {"answer": str(task["answer"]), "explanation": task["explanation"]}
    if c.user:
        out["review"] = analytics.review_stats(c.uid())
    return out


# ------------------------------------------------------------ ПОВТОРЕНИЕ И АНАЛИТИКА
@route("GET", r"/api/review/queue", auth_required=True)
def r_review_queue(c):
    try:
        limit = int(c.query.get("limit") or 20)
    except (TypeError, ValueError):
        limit = 20
    items = analytics.review_items(c.uid(), limit, include_future=True)
    out = []
    for x in items:
        t, r = x["task"], x["row"]
        out.append({
            "key": x["key"], "ege": int(r["ege"] or t.get("ege") or 0),
            "title": t.get("title") or f"Задание №{r['ege']}",
            "topic": t.get("topic") or "ЕГЭ", "prompt": t.get("prompt") or "",
            "answerKind": t.get("answer_kind") or "str", "source": t.get("source") or "real",
            "dueAt": r["due_at"], "reps": r["reps"], "lapses": r["lapses"],
            "overdue": bool(r["due_at"] and r["due_at"] <= db.today()),
        })
    return {"items": out, "stats": analytics.review_stats(c.uid())}


@route("GET", r"/api/errors", auth_required=True)
def r_errors(c):
    try:
        limit = int(c.query.get("limit") or 40)
    except (TypeError, ValueError):
        limit = 40
    return {
        "ege": analytics.ege_errors(c.uid(), limit),
        "lessons": analytics.active_lesson_errors(c.uid(), 30),
        "stats": analytics.review_stats(c.uid()),
        "overview": analytics.overview(c.uid()),
    }


@route("GET", r"/api/analytics/overview", auth_required=True)
def r_analytics_overview(c):
    return analytics.overview(c.uid())


# ------------------------------------------------------------ AI-ТЬЮТОР
@route("GET", r"/api/ai/status")
def r_ai_status(c):
    cfg = ai.config()
    used = ai.usage(c.uid()) if c.user else {"used": 0, "limit": ai.DAILY_LIMIT}
    return {"enabled": cfg["enabled"], "model": cfg["model"] if cfg["enabled"] else "",
            "used": used["used"], "limit": used["limit"]}


@route("POST", r"/api/ai/explain", auth_required=True)
def r_ai_explain(c):
    token = c.body.get("token")
    given = c.body.get("answer") or ""
    task = None
    if token:
        entry = _exam_entry(token)
        task = entry["task"]
    elif c.body.get("lessonId") and c.body.get("blockId"):
        l = get_lesson_or_404(c.body["lessonId"])
        block = game.find_block(game.lesson_blocks(l), c.body["blockId"])
        if not block:
            raise HttpError(404, "Задание урока не найдено")
        d = block.get("data") or {}
        task = {
            "prompt": d.get("question") or d.get("task") or "Задание урока",
            "answer": d.get("answer") if d.get("answer") is not None else d.get("correctIdx"),
            "explanation": d.get("hint") or d.get("successMsg") or "",
            "topic": l["title"], "answer_kind": "str",
        }
    if not task:
        raise HttpError(400, "Не передано задание для объяснения")
    return ai.explain_error(c.uid(), task, given)


# ============================================================ GAME
@route("GET", r"/api/dashboard", auth_required=True)
def r_dashboard(c):
    u = c.fresh()
    act = db.one("SELECT * FROM activity WHERE user_id=? AND day=?", (c.uid(), db.today()))
    cont = db.one("""SELECT p.lesson_id, p.completed FROM progress p WHERE p.user_id=? AND p.completed=0
                     ORDER BY p.updated_at DESC LIMIT 1""", (c.uid(),))
    continue_data = None
    if cont:
        l = db.one("SELECT * FROM lessons WHERE id=?", (cont["lesson_id"],))
        if l:
            course = db.one("SELECT * FROM courses WHERE id=?", (l["course_id"],))
            pr = game.progress_dict(c.uid(), l)
            pos = db.one("SELECT COUNT(*) c FROM lessons WHERE course_id=? AND order_idx<=?",
                         (l["course_id"], l["order_idx"]))["c"]
            total = db.one("SELECT COUNT(*) c FROM lessons WHERE course_id=?", (l["course_id"],))["c"]
            continue_data = {"lessonId": l["id"], "lessonTitle": l["title"], "lessonIcon": l["icon"],
                             "courseTitle": course["title"] if course else "", "courseIcon": course["icon"] if course else "📚",
                             "position": pos, "total": total, "pct": pr["pct"], "done": pr["done"], "totalBlocks": pr["total"]}
    if not continue_data:
        first = db.one("""SELECT l.* FROM lessons l JOIN courses co ON co.id=l.course_id
                          WHERE co.published=1 AND l.published=1 ORDER BY co.order_idx, l.order_idx LIMIT 1""")
        if first:
            course = db.one("SELECT * FROM courses WHERE id=?", (first["course_id"],))
            continue_data = {"lessonId": first["id"], "lessonTitle": first["title"], "lessonIcon": first["icon"],
                             "courseTitle": course["title"], "courseIcon": course["icon"], "position": 1,
                             "total": db.one("SELECT COUNT(*) c FROM lessons WHERE course_id=?", (first["course_id"],))["c"],
                             "pct": 0, "done": 0, "totalBlocks": 0}
    top = [{"nick": r["nick"], "avatar": r["avatar"], "xp": r["xp"], "level": db.level_info(r["xp"])["level"],
            "id": r["id"], "me": r["id"] == c.uid()}
           for r in db.q("SELECT * FROM users WHERE is_guest=0 OR xp>0 ORDER BY xp DESC LIMIT 3")]
    recent = db.q("""SELECT a.code, a.name, a.icon, u.unlocked_at FROM user_achievements u
                     JOIN achievements a ON a.code=u.code WHERE u.user_id=? ORDER BY u.unlocked_at DESC LIMIT 4""", (c.uid(),))
    return {
        "user": db.public_user(u),
        "today": {"xp": act["xp"] if act else 0, "minutes": act["minutes"] if act else 0,
                  "tasks": act["tasks"] if act else 0},
        "dailies": db.daily_quests(c.uid()),
        "dailyChest": db.daily_chest(c.uid()),
        "bonuses": game.equipped_bonuses(u),
        "weekPlan": db.week_plan(c.uid()),
        "streak": db.streak_calendar(c.uid()),
        "continue": continue_data,
        "top": top,
        "raid": raid_payload(c.uid()),
        "recentAchievements": [dict(r) for r in recent],
        "study": _study_payload(c.uid()),
    }


def raid_payload(uid=None):
    r = db.one("SELECT * FROM raid WHERE id=1")
    top = db.q("""SELECT u.nick, u.avatar, h.damage FROM raid_hits h JOIN users u ON u.id=h.user_id
                  ORDER BY h.damage DESC LIMIT 5""")
    mine = db.one("SELECT damage FROM raid_hits WHERE user_id=?", (uid,)) if uid else None
    return {"name": r["name"], "icon": r["icon"], "hp": r["hp"], "hpMax": r["hp_max"], "generation": r["generation"],
            "pct": round(r["hp"] / r["hp_max"] * 100, 1), "top": [dict(x) for x in top],
            "myDamage": mine["damage"] if mine else 0}


@route("GET", r"/api/raid", auth_required=True)
def r_raid(c):
    return raid_payload(c.uid())


def shop_item(p, owned, equipped, gold, lessons_done):
    eff = db.jload(p["effect"], {})
    need = int(eff.get("unlockLessons", 0) or 0)
    hatch = bool(eff.get("hatch"))
    unique = p["category"] in ("weapon", "armor", "cosmetic") or (p["category"] == "pet" and not hatch)
    qty = owned.get(p["id"], 0)
    return {
        "id": p["id"], "name": p["name"], "icon": p["icon"], "category": p["category"],
        "rarity": p["rarity"], "price": p["price"], "effect": eff,
        "description": p["description"], "owned": qty,
        "equipped": p["id"] in equipped.values(), "affordable": gold >= p["price"],
        "unique": unique, "unlockLessons": need,
        "locked": lessons_done < need, "unlockLeft": max(0, need - lessons_done),
        "canBuy": lessons_done >= need and gold >= p["price"] and not (unique and qty > 0),
    }


@route("GET", r"/api/shop", auth_required=True)
def r_shop(c):
    u = c.fresh()
    owned = {r["product_id"]: r["qty"] for r in db.q("SELECT * FROM inventory WHERE user_id=?", (c.uid(),))}
    eq = db.jload(u["equipped"], {})
    lessons_done = db.counters(u).get("lessons", 0)
    bonuses = game.equipped_bonuses(u)
    items = [shop_item(p, owned, eq, u["gold"], lessons_done)
             for p in db.q("SELECT * FROM products ORDER BY order_idx")]
    locked = [i for i in items if i["locked"]]
    next_unlock = min(locked, key=lambda i: (i["unlockLeft"], i["price"])) if locked else None
    return {"products": items, "user": db.public_user(u), "bonuses": bonuses,
            "sets": bonuses["sets"], "power": bonuses["power"], "pet": bonuses["pet"],
            "lessonsDone": lessons_done, "nextUnlock": next_unlock}


@route("POST", r"/api/shop/buy", auth_required=True)
def r_buy(c):
    (pid,) = c.need("productId")
    p = db.one("SELECT * FROM products WHERE id=?", (pid,))
    if not p:
        raise HttpError(404, "Товар не найден")
    u = c.fresh()
    eff = db.jload(p["effect"], {})
    need = int(eff.get("unlockLessons", 0) or 0)
    lessons_done = db.counters(u).get("lessons", 0)
    if lessons_done < need:
        raise HttpError(400, f"Откроется после {need} пройденных уроков (сейчас {lessons_done})")
    hatch = bool(eff.get("hatch"))
    unique = p["category"] in ("weapon", "armor", "cosmetic") or (p["category"] == "pet" and not hatch)
    owned = db.one("SELECT qty FROM inventory WHERE user_id=? AND product_id=?", (c.uid(), pid))
    if unique and owned and owned["qty"] > 0:
        raise HttpError(400, "Этот предмет уже есть в коллекции")
    if u["gold"] < p["price"]:
        raise HttpError(400, f"Не хватает золота: нужно {p['price']}, у тебя {u['gold']}")
    db.grant(c.uid(), gold=-p["price"])
    db.ex("""INSERT INTO inventory(user_id, product_id, qty, acquired_at) VALUES(?,?,1,?)
             ON CONFLICT(user_id, product_id) DO UPDATE SET qty=qty+1""", (c.uid(), pid, db.now()))
    unlocked = db.check_achievements(c.uid())
    return {"ok": True, "product": {"id": p["id"], "name": p["name"], "icon": p["icon"]},
            "user": db.public_user(c.fresh()), "unlocked": unlocked}


@route("GET", r"/api/inventory", auth_required=True)
def r_inventory(c):
    u = c.fresh()
    eq = db.jload(u["equipped"], {})
    lessons_done = db.counters(u).get("lessons", 0)
    pet_xp = db.jload(u["pet_xp"], {})
    pet_progress = {pid: progression.pet_info(pid, pet_xp.get(pid, 0)) for pid in progression.PETS}
    items = db.q("""SELECT i.qty, i.acquired_at, p.* FROM inventory i JOIN products p ON p.id=i.product_id
                    WHERE i.user_id=? AND i.qty>0 ORDER BY p.category, p.order_idx""", (c.uid(),))
    ach = db.q("SELECT * FROM achievements ORDER BY target")
    have = {r["code"]: r["unlocked_at"] for r in db.q("SELECT * FROM user_achievements WHERE user_id=?", (c.uid(),))}
    bonuses = game.equipped_bonuses(u)
    return {
        "items": [{"id": r["id"], "name": r["name"], "icon": r["icon"], "category": r["category"],
                   "rarity": r["rarity"], "qty": r["qty"], "description": r["description"],
                   "effect": db.jload(r["effect"], {}), "equipped": r["id"] in eq.values(),
                   "petInfo": pet_progress.get(r["id"])} for r in items],
        "equipped": eq, "bonuses": bonuses, "sets": bonuses["sets"],
        "pet": bonuses["pet"], "petProgress": pet_progress,
        "power": bonuses["power"], "lessonsDone": lessons_done,
        "achievements": [{"code": a["code"], "name": a["name"], "icon": a["icon"], "description": a["description"],
                          "target": a["target"], "unlocked": a["code"] in have, "unlockedAt": have.get(a["code"])} for a in ach],
        "user": db.public_user(u),
    }


@route("POST", r"/api/inventory/use", auth_required=True)
def r_use(c):
    (pid,) = c.need("productId")
    row = db.one("""SELECT i.qty, p.* FROM inventory i JOIN products p ON p.id=i.product_id
                    WHERE i.user_id=? AND i.product_id=?""", (c.uid(), pid))
    if not row or row["qty"] <= 0:
        raise HttpError(400, "Этого предмета нет в инвентаре")
    eff = db.jload(row["effect"], {})
    cat = row["category"]
    u = c.fresh()
    eq = db.jload(u["equipped"], {})
    msg = ""
    if cat in ("weapon", "armor"):
        slot = cat
        if eq.get(slot) == pid:
            eq.pop(slot)
            msg = f"{row['name']} снят"
        else:
            eq[slot] = pid
            msg = f"{row['name']} экипирован"
        db.ex("UPDATE users SET equipped=? WHERE id=?", (json.dumps(eq), c.uid()))
    elif cat == "pet":
        if eff.get("hatch"):
            pool = {"common": ["pet_snake"], "rare": ["pet_owl"],
                    "legendary": ["pet_fox", "pet_dragon"]}[eff["hatch"]]
            got = random.choice(pool)
            db.ex("UPDATE inventory SET qty=qty-1 WHERE user_id=? AND product_id=?", (c.uid(), pid))
            already = db.one("SELECT qty FROM inventory WHERE user_id=? AND product_id=?", (c.uid(), got))
            if already and already["qty"] > 0:
                pet_xp = db.jload(u["pet_xp"], {})
                pet_xp[got] = int(pet_xp.get(got, 0) or 0) + 10
                db.ex("UPDATE users SET pet_xp=? WHERE id=?", (json.dumps(pet_xp), c.uid()))
                p = db.one("SELECT * FROM products WHERE id=?", (got,))
                msg = f"{p['name']} уже в коллекции — +10 XP питомцу"
            else:
                db.ex("""INSERT INTO inventory(user_id, product_id, qty, acquired_at) VALUES(?,?,1,?)
                         ON CONFLICT(user_id, product_id) DO UPDATE SET qty=qty+1""", (c.uid(), got, db.now()))
                p = db.one("SELECT * FROM products WHERE id=?", (got,))
                msg = f"Из яйца вылупился {p['name']} {p['icon']}!"
        else:
            if eq.get("pet") == pid:
                eq.pop("pet")
                msg = f"{row['name']} отправлен отдыхать"
            else:
                eq["pet"] = pid
                msg = f"{row['name']} теперь в отряде"
            db.ex("UPDATE users SET equipped=? WHERE id=?", (json.dumps(eq), c.uid()))
    elif cat == "cosmetic":
        if eff.get("avatar"):
            db.ex("UPDATE users SET avatar=? WHERE id=?", (eff["avatar"], c.uid()))
            msg = f"Аватар изменён на {eff['avatar']}"
    elif cat == "consumable":
        if eff.get("heal"):
            db.grant(c.uid(), hp=int(eff["heal"]))
            msg = f"Здоровье {'+' if eff['heal'] > 0 else ''}{eff['heal']}"
        if eff.get("mana"):
            db.grant(c.uid(), mp=int(eff["mana"]))
            msg = f"Энергия +{eff['mana']}"
        if eff.get("boost"):
            b = db.jload(u["boosters"], {})
            b[eff["boost"]] = time.time() + int(eff.get("seconds", 1800))
            db.ex("UPDATE users SET boosters=? WHERE id=?", (json.dumps(b), c.uid()))
            msg = f"Бустер «{eff['boost']}» активирован"
        if eff.get("freeHint"):
            msg = "Шпаргалка готова: следующая подсказка бесплатна"
        if not eff.get("freeHint"):
            db.ex("UPDATE inventory SET qty=qty-1 WHERE user_id=? AND product_id=?", (c.uid(), pid))
    elif cat == "booster":
        if eff.get("shield"):
            eq["shield"] = True
            db.ex("UPDATE users SET equipped=? WHERE id=?", (json.dumps(eq), c.uid()))
            msg = "Щит серии активирован"
        else:
            b = db.jload(u["boosters"], {})
            b[eff.get("boost", "xp")] = time.time() + int(eff.get("seconds", 3600))
            db.ex("UPDATE users SET boosters=? WHERE id=?", (json.dumps(b), c.uid()))
            msg = f"Бустер ×2 {eff.get('boost')} на {int(eff.get('seconds', 3600) // 60)} мин"
        db.ex("UPDATE inventory SET qty=qty-1 WHERE user_id=? AND product_id=?", (c.uid(), pid))
    return {"ok": True, "message": msg, "user": db.public_user(c.fresh()), "bonuses": game.equipped_bonuses(c.fresh())}


@route("GET", r"/api/quests", auth_required=True)
def r_quests(c):
    return {"dailies": db.daily_quests(c.uid()), "dailyChest": db.daily_chest(c.uid()),
            "campaign": db.campaign_quests(c.uid()), "raid": raid_payload(c.uid()),
            "weekPlan": db.week_plan(c.uid()), "bonuses": game.equipped_bonuses(c.fresh()),
            "user": db.public_user(c.fresh())}


@route("POST", r"/api/quests/claim", auth_required=True)
def r_claim(c):
    code = c.body.get("code")
    kind = c.body.get("kind", "campaign")
    rewards, err = (db.claim_daily(c.uid(), code) if kind == "daily" else db.claim_quest(c.uid(), code))
    if err:
        raise HttpError(400, err)
    unlocked = db.check_achievements(c.uid())
    return {"rewards": rewards, "unlocked": unlocked, "user": db.public_user(c.fresh())}


@route("POST", r"/api/quests/chest", auth_required=True)
def r_claim_chest(c):
    rewards, err = db.claim_daily_chest(c.uid())
    if err:
        raise HttpError(400, err)
    unlocked = db.check_achievements(c.uid())
    return {"ok": True, "rewards": rewards, "unlocked": unlocked, "user": db.public_user(c.fresh())}


@route("GET", r"/api/leaderboard")
def r_leaderboard(c):
    limit = min(50, int(c.query.get("limit", 20)))
    rows = db.q("SELECT * FROM users ORDER BY xp DESC, id LIMIT ?", (limit,))
    out = []
    for i, r in enumerate(rows):
        out.append({"rank": i + 1, "id": r["id"], "nick": r["nick"], "avatar": r["avatar"], "xp": r["xp"],
                    "level": db.level_info(r["xp"])["level"], "streak": r["streak"],
                    "heroClass": r["hero_class"], "me": bool(c.user and r["id"] == c.uid())})
    mine = None
    if c.user:
        rank = db.one("SELECT COUNT(*)+1 r FROM users WHERE xp>?", (c.user["xp"],))["r"]
        mine = {"rank": rank, "xp": c.user["xp"], "nick": c.user["nick"], "avatar": c.user["avatar"],
                "level": db.level_info(c.user["xp"])["level"]}
    return {"leaders": out, "me": mine, "total": db.one("SELECT COUNT(*) c FROM users")["c"]}


@route("GET", r"/api/profile/(\d+)")
def r_profile(c):
    u = db.one("SELECT * FROM users WHERE id=?", (int(c.params[0]),))
    if not u:
        raise HttpError(404, "Герой не найден")
    ach = db.q("""SELECT a.name, a.icon, a.description, u.unlocked_at FROM user_achievements u
                  JOIN achievements a ON a.code=u.code WHERE u.user_id=? ORDER BY u.unlocked_at DESC""", (u["id"],))
    lessons = db.q("""SELECT l.title, l.icon, p.updated_at FROM progress p JOIN lessons l ON l.id=p.lesson_id
                      WHERE p.user_id=? AND p.completed=1 ORDER BY p.updated_at DESC LIMIT 12""", (u["id"],))
    return {"user": db.public_user(u, extra=False), "achievements": [dict(a) for a in ach],
            "completedLessons": [dict(l) for l in lessons],
            "heatmap": db.heatmap(u["id"]) if (c.user and c.uid() == u["id"]) else [],
            "counters": db.counters(u), "isMe": bool(c.user and c.uid() == u["id"]),
            "portfolio": projects.portfolio(u["id"]),
            "projects": projects.my_submissions(u["id"])[:6] if (c.user and c.uid() == u["id"]) else [],
            "study": _study_payload(u["id"]) if (c.user and c.uid() == u["id"]) else None}


@route("GET", r"/api/snippets", auth_required=True)
def r_snippets(c):
    return {"snippets": [dict(r) for r in db.q("SELECT * FROM snippets WHERE user_id=? ORDER BY id DESC LIMIT 50", (c.uid(),))]}


@route("POST", r"/api/snippets", auth_required=True)
def r_snippet_add(c):
    title, code = c.need("title", "code")
    cur = db.ex("INSERT INTO snippets(user_id,title,code,created_at) VALUES(?,?,?,?)",
                (c.uid(), str(title)[:60], str(code)[:20000], db.now()))
    return {"id": cur.lastrowid}


@route("DELETE", r"/api/snippets/(\d+)", auth_required=True)
def r_snippet_del(c):
    db.ex("DELETE FROM snippets WHERE id=? AND user_id=?", (int(c.params[0]), c.uid()))
    return {"ok": True}


# ============================================================ ТРЕКИ
@route("GET", r"/api/tracks")
def r_tracks(c):
    return {"tracks": tracks.list_tracks(c.uid() if c.user else None)}


@route("GET", r"/api/tracks/([a-z0-9-]+)")
def r_track(c):
    t = tracks.get_track(c.params[0], c.uid() if c.user else None)
    if not t:
        raise HttpError(404, "Трек не найден")
    return {"track": t}


@route("POST", r"/api/tracks/([a-z0-9-]+)/enroll", auth_required=True)
def r_track_enroll(c):
    t, err = tracks.enroll(c.uid(), c.params[0], c.body.get("deadline"))
    if err:
        raise HttpError(400, err)
    return {"track": t}


# ============================================================ ПРОЕКТЫ
@route("GET", r"/api/projects")
def r_projects(c):
    return {"projects": projects.list_projects(c.uid() if c.user else None)}


@route("GET", r"/api/projects/submissions", auth_required=True)
def r_my_project_submissions(c):
    return {"submissions": projects.my_submissions(c.uid()),
            "portfolio": projects.portfolio(c.uid())}


@route("GET", r"/api/projects/([a-z0-9-]+)")
def r_project(c):
    p = projects.get_project(c.params[0], c.uid() if c.user else None)
    if not p:
        raise HttpError(404, "Проект не найден")
    return {"project": p}


@route("POST", r"/api/projects/([a-z0-9-]+)/submit", auth_required=True)
def r_project_submit(c):
    code = c.body.get("code") or ""
    repo = c.body.get("repoUrl") or ""
    res, err = projects.submit(c.uid(), c.params[0], code, repo)
    if err:
        raise HttpError(400, err)
    res["user"] = db.public_user(c.fresh())
    return res


# ============================================================ СООБЩЕСТВО
@route("GET", r"/api/comments")
def r_comments(c):
    kind = c.query.get("targetKind") or "lesson"
    tid = c.query.get("targetId") or ""
    if not tid:
        raise HttpError(400, "Не передан targetId")
    return {"comments": community.comments(c.uid() if c.user else None, kind, tid)}


@route("POST", r"/api/comments", auth_required=True)
def r_comment_add(c):
    kind, tid, body = c.need("targetKind", "targetId", "body")
    res, err = community.add_comment(c.uid(), kind, tid, body, c.body.get("parentId"))
    if err:
        raise HttpError(400, err)
    res["comments"] = community.comments(c.uid(), kind, tid)
    return res


@route("POST", r"/api/comments/(\d+)/vote", auth_required=True)
def r_comment_vote(c):
    res, err = community.vote(c.uid(), int(c.params[0]), c.body.get("value", 1))
    if err:
        raise HttpError(400, err)
    return res


@route("POST", r"/api/comments/(\d+)/report", auth_required=True)
def r_comment_report(c):
    res, err = community.report(c.uid(), "comment", c.params[0], c.body.get("reason") or "")
    if err:
        raise HttpError(400, err)
    return res


@route("GET", r"/api/notifications", auth_required=True)
def r_notifications(c):
    return community.notifications(c.uid(), c.query.get("limit") or 30)


@route("POST", r"/api/notifications/read", auth_required=True)
def r_notifications_read(c):
    return community.mark_read(c.uid(), c.body.get("ids"))


# ============================================================ КЛАССЫ УЧИТЕЛЯ
@route("GET", r"/api/classrooms/options", auth_required=True)
def r_classrooms_options(c):
    return classrooms.options(c.user)


@route("GET", r"/api/classrooms", auth_required=True)
def r_classrooms(c):
    return classrooms.list_for(c.uid())


@route("POST", r"/api/classrooms", auth_required=True)
def r_classroom_create(c):
    res, err = classrooms.create(c.user, c.body.get("name"), c.body.get("subject"),
                                 c.body.get("description") or "", c.body.get("orgId"))
    if err:
        raise HttpError(400, err)
    return res


@route("POST", r"/api/classrooms/join", auth_required=True)
def r_classroom_join(c):
    res, err = classrooms.join(c.user, c.body.get("code"))
    if err:
        raise HttpError(400, err)
    return res


@route("GET", r"/api/classrooms/(\d+)", auth_required=True)
def r_classroom(c):
    res, err = classrooms.get(c.uid(), int(c.params[0]))
    if err:
        raise HttpError(404 if "не найден" in err else 403, err)
    return res


@route("PATCH", r"/api/classrooms/(\d+)", auth_required=True)
def r_classroom_update(c):
    res, err = classrooms.update(c.uid(), int(c.params[0]), c.body)
    if err:
        raise HttpError(400, err)
    return res


@route("DELETE", r"/api/classrooms/(\d+)", auth_required=True)
def r_classroom_delete(c):
    res, err = classrooms.delete(c.uid(), int(c.params[0]))
    if err:
        raise HttpError(400, err)
    return res


@route("POST", r"/api/classrooms/(\d+)/rotate-code", auth_required=True)
def r_classroom_rotate(c):
    res, err = classrooms.rotate_code(c.uid(), int(c.params[0]))
    if err:
        raise HttpError(400, err)
    return res


@route("POST", r"/api/classrooms/(\d+)/leave", auth_required=True)
def r_classroom_leave(c):
    res, err = classrooms.leave(c.uid(), int(c.params[0]))
    if err:
        raise HttpError(400, err)
    return res


@route("POST", r"/api/classrooms/(\d+)/members/(\d+)/remove", auth_required=True)
def r_classroom_remove_member(c):
    res, err = classrooms.remove_member(c.uid(), int(c.params[0]), int(c.params[1]))
    if err:
        raise HttpError(400, err)
    return res


@route("POST", r"/api/classrooms/(\d+)/assignments", auth_required=True)
def r_classroom_assign(c):
    res, err = classrooms.add_assignment(c.uid(), int(c.params[0]), c.body)
    if err:
        raise HttpError(400, err)
    return res


@route("DELETE", r"/api/classrooms/(\d+)/assignments/(\d+)", auth_required=True)
def r_classroom_assign_delete(c):
    res, err = classrooms.delete_assignment(c.uid(), int(c.params[0]), int(c.params[1]))
    if err:
        raise HttpError(400, err)
    return res


# ============================================================ ОРГАНИЗАЦИИ
@route("GET", r"/api/orgs/options", auth_required=True)
def r_orgs_options(c):
    return orgs.options()


@route("GET", r"/api/orgs", auth_required=True)
def r_orgs_list(c):
    return orgs.list_for(c.uid())


@route("POST", r"/api/orgs", auth_required=True)
def r_orgs_create(c):
    res, err = orgs.create(c.user, c.body.get("name"), c.body.get("plan") or "pilot")
    if err:
        raise HttpError(400, err)
    return res


@route("GET", r"/api/orgs/(\d+)", auth_required=True)
def r_orgs_get(c):
    res, err = orgs.get(c.uid(), int(c.params[0]))
    if err:
        raise HttpError(403 if "доступ" in err else 404, err)
    return res


@route("PATCH", r"/api/orgs/(\d+)", auth_required=True)
def r_orgs_update(c):
    res, err = orgs.update(c.uid(), int(c.params[0]), c.body)
    if err:
        raise HttpError(400, err)
    return res


@route("POST", r"/api/orgs/(\d+)/members", auth_required=True)
def r_orgs_member_add(c):
    res, err = orgs.add_member(c.uid(), int(c.params[0]), c.body.get("nick"),
                               c.body.get("role") or "teacher")
    if err:
        raise HttpError(400, err)
    return res


@route("PATCH", r"/api/orgs/(\d+)/members/(\d+)", auth_required=True)
def r_orgs_member_update(c):
    res, err = orgs.update_member(c.uid(), int(c.params[0]), int(c.params[1]),
                                  c.body.get("role"))
    if err:
        raise HttpError(400, err)
    return res


@route("POST", r"/api/orgs/(\d+)/members/(\d+)/remove", auth_required=True)
def r_orgs_member_remove(c):
    res, err = orgs.remove_member(c.uid(), int(c.params[0]), int(c.params[1]))
    if err:
        raise HttpError(400, err)
    return res


@route("POST", r"/api/orgs/(\d+)/classes/(\d+)/transfer", auth_required=True)
def r_orgs_class_transfer(c):
    res, err = orgs.transfer_class(c.uid(), int(c.params[0]), int(c.params[1]),
                                   c.body.get("ownerId") or 0)
    if err:
        raise HttpError(400, err)
    return res


@route("POST", r"/api/orgs/(\d+)/archive", auth_required=True)
def r_orgs_archive(c):
    res, err = orgs.archive(c.uid(), int(c.params[0]))
    if err:
        raise HttpError(400, err)
    return res


@route("POST", r"/api/orgs/(\d+)/restore", auth_required=True)
def r_orgs_restore(c):
    res, err = orgs.restore(c.uid(), int(c.params[0]))
    if err:
        raise HttpError(400, err)
    return res


@route("DELETE", r"/api/orgs/(\d+)", auth_required=True)
def r_orgs_delete(c):
    res, err = orgs.delete(c.uid(), int(c.params[0]))
    if err:
        raise HttpError(400, err)
    return res


# ============================================================ БИБЛИОТЕКА МАТЕРИАЛОВ
@route("GET", r"/api/library", auth_required=True)
def r_library(c):
    return library.list_library(c.uid())


@route("POST", r"/api/library/courses", auth_required=True)
def r_library_course_add(c):
    res, err = library.create(c.user, c.body)
    if err:
        raise HttpError(400, err)
    return res


@route("GET", r"/api/library/courses/(\d+)", auth_required=True)
def r_library_course(c):
    res, err = library.get(c.uid(), int(c.params[0]))
    if err:
        raise HttpError(404 if "не найден" in err else 403, err)
    return res


@route("PATCH", r"/api/library/courses/(\d+)", auth_required=True)
def r_library_course_update(c):
    res, err = library.update(c.uid(), int(c.params[0]), c.body)
    if err:
        raise HttpError(400, err)
    return res


@route("DELETE", r"/api/library/courses/(\d+)", auth_required=True)
def r_library_course_delete(c):
    res, err = library.delete(c.uid(), int(c.params[0]))
    if err:
        raise HttpError(400, err)
    return res


@route("POST", r"/api/library/courses/(\d+)/duplicate", auth_required=True)
def r_library_course_duplicate(c):
    res, err = library.duplicate(c.user, int(c.params[0]), c.body)
    if err:
        raise HttpError(400, err)
    return res


@route("POST", r"/api/library/courses/(\d+)/lessons", auth_required=True)
def r_library_lesson_add(c):
    res, err = library.add_lesson(c.uid(), int(c.params[0]), c.body)
    if err:
        raise HttpError(400, err)
    return res


@route("PATCH", r"/api/library/lessons/(\d+)", auth_required=True)
def r_library_lesson_update(c):
    res, err = library.update_lesson(c.uid(), int(c.params[0]), c.body)
    if err:
        raise HttpError(400, err)
    return res


@route("DELETE", r"/api/library/lessons/(\d+)", auth_required=True)
def r_library_lesson_delete(c):
    res, err = library.delete_lesson(c.uid(), int(c.params[0]))
    if err:
        raise HttpError(400, err)
    return res


# ============================================================ ADMIN
def admin_required_stats():
    return {
        "users": db.one("SELECT COUNT(*) c FROM users")["c"],
        "guests": db.one("SELECT COUNT(*) c FROM users WHERE is_guest=1")["c"],
        "courses": db.one("SELECT COUNT(*) c FROM courses")["c"],
        "lessons": db.one("SELECT COUNT(*) c FROM lessons")["c"],
        "blocks": sum(len(db.jload(r["blocks"], [])) for r in db.q("SELECT blocks FROM lessons")),
        "attempts": db.one("SELECT COUNT(*) c FROM attempts")["c"],
        "correct": db.one("SELECT COUNT(*) c FROM attempts WHERE correct=1")["c"],
        "completed": db.one("SELECT COUNT(*) c FROM progress WHERE completed=1")["c"],
        "runs": sum(db.counters(u)["runs"] for u in db.q("SELECT counters FROM users")),
        "examAttempts": db.one("SELECT COUNT(*) c FROM exam_attempts")["c"],
        "reviewItems": db.one("SELECT COUNT(*) c FROM review_items")["c"],
        "projectSubs": db.one("SELECT COUNT(*) c FROM project_submissions")["c"],
        "comments": db.one("SELECT COUNT(*) c FROM comments WHERE hidden=0")["c"],
        "reports": db.one("SELECT COUNT(*) c FROM reports WHERE status='open'")["c"],
        "classrooms": db.one("SELECT COUNT(*) c FROM classrooms")["c"],
        "classMembers": db.one("SELECT COUNT(*) c FROM classroom_members")["c"],
        "classAssignments": db.one("SELECT COUNT(*) c FROM classroom_assignments")["c"],
        "organizations": db.one("SELECT COUNT(*) c FROM organizations")["c"],
        "orgTeachers": db.one("""SELECT COUNT(*) c FROM org_members
                                 WHERE status='active' AND role IN ('owner','teacher')""")["c"],
    }


@route("GET", r"/api/admin/stats", admin=True)
def r_admin_stats(c):
    popular = db.q("""SELECT l.title, l.icon, COUNT(a.id) cnt FROM attempts a JOIN lessons l ON l.id=a.lesson_id
                      GROUP BY a.lesson_id ORDER BY cnt DESC LIMIT 6""")
    hard = db.q("""SELECT l.title, a.block_id, a.kind, COUNT(*) total,
                   SUM(CASE WHEN a.correct=0 THEN 1 ELSE 0 END) fails
                   FROM attempts a JOIN lessons l ON l.id=a.lesson_id
                   GROUP BY a.lesson_id, a.block_id HAVING total>=2 ORDER BY (fails*1.0/total) DESC LIMIT 6""")
    users = db.q("SELECT id,nick,avatar,xp,gold,is_admin,is_guest,created_at FROM users ORDER BY id DESC LIMIT 12")
    return {"stats": admin_required_stats(), "popular": [dict(r) for r in popular],
            "hardBlocks": [dict(r) for r in hard], "recentUsers": [dict(r) for r in users],
            "raid": raid_payload(c.uid())}


@route("GET", r"/api/admin/courses", admin=True)
def r_admin_courses(c):
    return {"courses": [course_payload(r, c.user) for r in db.q("SELECT * FROM courses ORDER BY order_idx, id")]}


@route("POST", r"/api/admin/courses", admin=True)
def r_admin_course_add(c):
    (title,) = c.need("title")
    n = db.one("SELECT COALESCE(MAX(order_idx),0)+1 n FROM courses")["n"]
    cur = db.ex("""INSERT INTO courses(slug,title,icon,description,difficulty,required_level,order_idx,published,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (f"course-{int(time.time())}", title, c.body.get("icon", "📚"), c.body.get("description", ""),
                 c.body.get("difficulty", "EASY"), int(c.body.get("requiredLevel", 1)), n,
                 int(c.body.get("published", 1)), db.now(), db.now()))
    return {"id": cur.lastrowid}


@route("PATCH", r"/api/admin/courses/(\d+)", admin=True)
def r_admin_course_edit(c):
    cid = int(c.params[0])
    if not db.one("SELECT id FROM courses WHERE id=?", (cid,)):
        raise HttpError(404, "Курс не найден")
    fields = {"title": "title", "icon": "icon", "description": "description", "difficulty": "difficulty",
              "requiredLevel": "required_level", "orderIdx": "order_idx", "published": "published"}
    sets, vals = [], []
    for k, col in fields.items():
        if k in c.body:
            sets.append(f"{col}=?")
            vals.append(int(c.body[k]) if col in ("required_level", "order_idx", "published") else c.body[k])
    if sets:
        sets.append("updated_at=?")
        vals += [db.now(), cid]
        db.ex(f"UPDATE courses SET {','.join(sets)} WHERE id=?", vals)
    return {"ok": True}


@route("DELETE", r"/api/admin/courses/(\d+)", admin=True)
def r_admin_course_del(c):
    cid = int(c.params[0])
    lids = [r["id"] for r in db.q("SELECT id FROM lessons WHERE course_id=?", (cid,))]
    for lid in lids:
        db.ex("DELETE FROM progress WHERE lesson_id=?", (lid,))
        db.ex("DELETE FROM attempts WHERE lesson_id=?", (lid,))
    db.ex("DELETE FROM lessons WHERE course_id=?", (cid,))
    db.ex("DELETE FROM courses WHERE id=?", (cid,))
    return {"ok": True, "deletedLessons": len(lids)}


@route("GET", r"/api/admin/lessons", admin=True)
def r_admin_lessons(c):
    cid = c.query.get("courseId")
    sql = """SELECT l.*, co.title course_title FROM lessons l LEFT JOIN courses co ON co.id=l.course_id"""
    args = ()
    if cid:
        sql += " WHERE l.course_id=?"
        args = (int(cid),)
    sql += " ORDER BY l.course_id, l.order_idx, l.id"
    out = []
    for r in db.q(sql, args):
        blocks = db.jload(r["blocks"], [])
        out.append({"id": r["id"], "title": r["title"], "icon": r["icon"], "courseId": r["course_id"],
                    "courseTitle": r["course_title"], "difficulty": r["difficulty"], "orderIdx": r["order_idx"],
                    "description": r["description"], "published": bool(r["published"]),
                    "blocksCount": len(blocks),
                    "quizCount": sum(1 for b in blocks if game.is_quiz(b["type"])),
                    "monsterCount": sum(1 for b in blocks if b["type"] == "monster"),
                    "updatedAt": r["updated_at"]})
    return {"lessons": out}


@route("GET", r"/api/admin/lessons/(\d+)", admin=True)
def r_admin_lesson(c):
    l = get_lesson_or_404(c.params[0])
    return {"lesson": {"id": l["id"], "title": l["title"], "icon": l["icon"], "description": l["description"],
                       "courseId": l["course_id"], "difficulty": l["difficulty"], "orderIdx": l["order_idx"],
                       "published": bool(l["published"]), "blocks": game.lesson_blocks(l)}}


@route("POST", r"/api/admin/lessons", admin=True)
def r_admin_lesson_add(c):
    title, course_id = c.need("title", "courseId")
    n = db.one("SELECT COALESCE(MAX(order_idx),-1)+1 n FROM lessons WHERE course_id=?", (int(course_id),))["n"]
    cur = db.ex("""INSERT INTO lessons(course_id,slug,title,icon,description,difficulty,order_idx,blocks,published,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (int(course_id), f"lesson-{int(time.time())}", title, c.body.get("icon", "📖"),
                 c.body.get("description", ""), c.body.get("difficulty", "EASY"), n,
                 json.dumps(c.body.get("blocks", []), ensure_ascii=False), int(c.body.get("published", 1)),
                 db.now(), db.now()))
    return {"id": cur.lastrowid}


@route("PATCH", r"/api/admin/lessons/(\d+)", admin=True)
def r_admin_lesson_edit(c):
    l = get_lesson_or_404(c.params[0])
    fields = {"title": "title", "icon": "icon", "description": "description", "difficulty": "difficulty",
              "courseId": "course_id", "orderIdx": "order_idx", "published": "published"}
    sets, vals = [], []
    for k, col in fields.items():
        if k in c.body:
            sets.append(f"{col}=?")
            vals.append(int(c.body[k]) if col in ("course_id", "order_idx", "published") else c.body[k])
    if "blocks" in c.body:
        blocks = c.body["blocks"] or []
        for i, b in enumerate(blocks):
            b.setdefault("id", f"b{i + 1}")
        sets.append("blocks=?")
        vals.append(json.dumps(blocks, ensure_ascii=False))
    if sets:
        sets.append("updated_at=?")
        vals += [db.now(), l["id"]]
        db.ex(f"UPDATE lessons SET {','.join(sets)} WHERE id=?", vals)
    return {"ok": True}


@route("DELETE", r"/api/admin/lessons/(\d+)", admin=True)
def r_admin_lesson_del(c):
    lid = int(c.params[0])
    db.ex("DELETE FROM progress WHERE lesson_id=?", (lid,))
    db.ex("DELETE FROM attempts WHERE lesson_id=?", (lid,))
    db.ex("DELETE FROM lessons WHERE id=?", (lid,))
    return {"ok": True}


@route("POST", r"/api/admin/lessons/(\d+)/duplicate", admin=True)
def r_admin_lesson_dup(c):
    l = get_lesson_or_404(c.params[0])
    cur = db.ex("""INSERT INTO lessons(course_id,slug,title,icon,description,difficulty,order_idx,blocks,published,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (l["course_id"], f"copy-{int(time.time())}", l["title"] + " (копия)", l["icon"], l["description"],
                 l["difficulty"], l["order_idx"] + 1, l["blocks"], 0, db.now(), db.now()))
    return {"id": cur.lastrowid}


@route("GET", r"/api/admin/users", admin=True)
def r_admin_users(c):
    out = []
    for u in db.q("SELECT * FROM users ORDER BY id DESC LIMIT 100"):
        out.append({"id": u["id"], "nick": u["nick"], "avatar": u["avatar"], "xp": u["xp"], "gold": u["gold"],
                    "level": db.level_info(u["xp"])["level"], "isAdmin": bool(u["is_admin"]),
                    "isGuest": bool(u["is_guest"]), "createdAt": u["created_at"],
                    "lessons": db.one("SELECT COUNT(*) c FROM progress WHERE user_id=? AND completed=1", (u["id"],))["c"]})
    return {"users": out}


@route("PATCH", r"/api/admin/users/(\d+)", admin=True)
def r_admin_user_edit(c):
    uid = int(c.params[0])
    if not db.one("SELECT id FROM users WHERE id=?", (uid,)):
        raise HttpError(404, "Герой не найден")
    if "isAdmin" in c.body:
        db.ex("UPDATE users SET is_admin=? WHERE id=?", (int(bool(c.body["isAdmin"])), uid))
    if "gold" in c.body:
        db.ex("UPDATE users SET gold=? WHERE id=?", (max(0, int(c.body["gold"])), uid))
    if "xp" in c.body:
        db.ex("UPDATE users SET xp=? WHERE id=?", (max(0, int(c.body["xp"])), uid))
    return {"ok": True}


@route("GET", r"/api/admin/projects/submissions", admin=True)
def r_admin_project_subs(c):
    return {"submissions": projects.admin_submissions(c.query.get("status"))}


@route("PATCH", r"/api/admin/projects/submissions/(\d+)", admin=True)
def r_admin_project_review(c):
    res, err = projects.review_submission(int(c.params[0]), c.body.get("status"),
                                         c.body.get("score"), c.body.get("feedback") or "")
    if err:
        raise HttpError(400, err)
    return res


@route("GET", r"/api/admin/reports", admin=True)
def r_admin_reports(c):
    return {"reports": community.admin_reports()}


@route("POST", r"/api/admin/reports/(\d+)/moderate", admin=True)
def r_admin_report_moderate(c):
    res, err = community.moderate(int(c.params[0]), c.body.get("action"))
    if err:
        raise HttpError(400, err)
    return res


@route("GET", r"/api/admin/classrooms", admin=True)
def r_admin_classrooms(c):
    return {"classrooms": classrooms.admin_list()}


@route("DELETE", r"/api/admin/classrooms/(\d+)", admin=True)
def r_admin_classroom_delete(c):
    res, err = classrooms.admin_delete(int(c.params[0]))
    if err:
        raise HttpError(400, err)
    return res


@route("GET", r"/api/admin/export", admin=True)
def r_admin_export(c):
    courses = [dict(r) for r in db.q("SELECT * FROM courses ORDER BY order_idx")]
    lessons = []
    for r in db.q("SELECT * FROM lessons ORDER BY course_id, order_idx"):
        d = dict(r)
        d["blocks"] = db.jload(r["blocks"], [])
        lessons.append(d)
    return {"courses": courses, "lessons": lessons, "exportedAt": db.now()}


@route("POST", r"/api/admin/import", admin=True)
def r_admin_import(c):
    """Импорт курса с уроками (формат конструктора)."""
    payload = c.body.get("course") or {}
    lessons = c.body.get("lessons") or ([c.body["lesson"]] if c.body.get("lesson") else [])
    if not lessons:
        raise HttpError(400, "В файле нет уроков")
    cid = payload.get("id")
    if payload.get("title") and not cid:
        cur = db.ex("""INSERT INTO courses(slug,title,icon,description,difficulty,required_level,order_idx,published,created_at,updated_at)
                       VALUES(?,?,?,?,?,?,?,1,?,?)""",
                    (f"import-{int(time.time())}", payload["title"], payload.get("icon", "📚"),
                     payload.get("description", ""), payload.get("difficulty", "EASY"),
                     int(payload.get("requiredLevel", 1)), 99, db.now(), db.now()))
        cid = cur.lastrowid
    if not cid:
        first = db.one("SELECT id FROM courses ORDER BY order_idx LIMIT 1")
        cid = first["id"] if first else None
    if not cid:
        raise HttpError(400, "Некуда импортировать: создайте курс")
    ids = []
    for ls in lessons:
        blocks = ls.get("blocks", [])
        for i, b in enumerate(blocks):
            b.setdefault("id", f"b{i + 1}")
        cur = db.ex("""INSERT INTO lessons(course_id,slug,title,icon,description,difficulty,order_idx,blocks,published,created_at,updated_at)
                       VALUES(?,?,?,?,?,?,?,?,1,?,?)""",
                    (cid, f"import-{int(time.time())}-{len(ids)}", ls.get("title", "Урок"), ls.get("icon", "📖"),
                     ls.get("description", ""), ls.get("difficulty", "EASY"), 50 + len(ids),
                     json.dumps(blocks, ensure_ascii=False), db.now(), db.now()))
        ids.append(cur.lastrowid)
    return {"ok": True, "courseId": cid, "lessonIds": ids}


@route("POST", r"/api/admin/reseed", admin=True)
def r_admin_reseed(c):
    n = seed.run(force_content=True)
    return {"ok": True, "lessons": n}


@route("GET", r"/api/health")
def r_health(c):
    return {"ok": True, "time": db.now(), "lessons": db.one("SELECT COUNT(*) c FROM lessons")["c"]}


LEGACY = {"/i.html": "/index.html", "/main.html": "/admin/constructor.html",
          "/constructor.html": "/admin/constructor.html"}


class Handler(BaseHTTPRequestHandler):
    server_version = "PythonQuest/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if os.environ.get("PQ_VERBOSE"):
            super().log_message(fmt, *args)

    # ---------- helpers
    def _send(self, status, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        # HTML, JSON и скрипты/стили не кэшируем: правки должны быть видны сразу.
        no_store = ctype.startswith(("application/json", "text/html", "text/css",
                                     "application/javascript", "text/javascript"))
        self.send_header("Cache-Control", "no-store" if no_store else "public, max-age=3600")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _token(self):
        h = self.headers.get("Authorization", "")
        if h.startswith("Bearer "):
            return h[7:].strip()
        cookie = self.headers.get("Cookie", "")
        m = re.search(r"pq_token=([^;]+)", cookie)
        return m.group(1) if m else None

    def _body(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if not n:
            return {}
        raw = self.rfile.read(min(n, 2_000_000))
        try:
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {"_": data}
        except Exception:
            return {}

    # ---------- dispatch
    def _handle(self):
        parsed = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(parsed.path)
        query = {k: v[0] for k, v in urllib.parse.parse_qs(parsed.query).items()}
        self.token = self._token()

        if path.startswith("/api/"):
            user = auth.user_by_token(self.token)
            body = self._body() if self.command in ("POST", "PATCH", "PUT", "DELETE") else {}
            for method, rx, fn, need_auth, need_admin in ROUTES:
                if method != self.command:
                    continue
                m = rx.match(path)
                if not m:
                    continue
                try:
                    if (need_auth or need_admin) and not user:
                        raise HttpError(401, "Нужно войти в аккаунт")
                    if need_admin and not user["is_admin"]:
                        raise HttpError(403, "Только для администраторов")
                    ctx = Ctx(self, m.groups(), query, body, user)
                    result = fn(ctx)
                    return self._send(200, result if result is not None else {"ok": True})
                except HttpError as e:
                    return self._send(e.status, {"error": e.message})
                except Exception as e:
                    traceback.print_exc()
                    return self._send(500, {"error": f"Ошибка сервера: {e}"})
            return self._send(404, {"error": "Неизвестный метод API"})

        if path in LEGACY:
            self.send_response(302)
            self.send_header("Location", LEGACY[path])
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        return self._static(path)

    def _static(self, path):
        if path == "/":
            path = "/index.html"
        rel = path.lstrip("/")
        full = os.path.normpath(os.path.join(PUBLIC, rel))
        if not full.startswith(PUBLIC):
            return self._send(403, {"error": "Доступ запрещён"})
        if os.path.isdir(full):
            full = os.path.join(full, "index.html")
        if not os.path.isfile(full):
            nf = os.path.join(PUBLIC, "404.html")
            if os.path.isfile(nf):
                return self._send(404, open(nf, "rb").read(), "text/html; charset=utf-8")
            return self._send(404, "<h1>404 — страница не найдена</h1>", "text/html; charset=utf-8")
        ext = os.path.splitext(full)[1].lower()
        with open(full, "rb") as f:
            data = f.read()
        return self._send(200, data, MIME.get(ext, "application/octet-stream"))

    do_GET = _handle
    do_POST = _handle
    do_PATCH = _handle
    do_PUT = _handle
    do_DELETE = _handle
    do_HEAD = _handle


def main():
    port = int(os.environ.get("PORT", 8000))
    added = seed.run()
    print(f"[Python Quest] база готова (новых уроков: {added})")
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    srv.daemon_threads = True
    print(f"[Python Quest] сервер слушает http://0.0.0.0-:{port}")
    print("[Python Quest] админ: admin / admin123 · демо: demo / demo123")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n[Python Quest] остановлен")


if __name__ == "__main__":
    main()
