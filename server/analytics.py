"""Аналитика обучения: попытки ЕГЭ, тетрадь ошибок и интервальное повторение.

Модуль не знает, как генерируются задания: он принимает уже готовые словари
задач в формате exam.py и сохраняет их снимок для повторения.
"""
import hashlib
import json
import random
from datetime import date, datetime, timedelta

import db

# Интервалы повторения в днях. После последнего шага интервал растёт на ease.
INTERVALS = (1, 3, 7, 16, 35, 60)
STATUS_LABELS = {"weak": "проседает", "ok": "норма", "strong": "сильно"}


def _today():
    return date.today()


def _iso(d):
    return d.isoformat()


def _add_days(days):
    return _iso(_today() + timedelta(days=max(0, int(days))))


def _hash(text):
    return hashlib.sha1(str(text or "").encode("utf-8")).hexdigest()[:16]


def task_key(task):
    """Стабильный ключ задачи для дедупликации попыток и очереди повторения."""
    tid = task.get("task_id")
    if tid:
        return f"real:{tid}"
    if task.get("source") == "real":
        return f"real:{task.get('ege')}:{_hash(task.get('prompt'))}"
    return f"gen:{task.get('type')}:{_hash(task.get('prompt'))}"


def _task_snapshot(task):
    """Только сериализуемые поля, нужные для повторного показа задания."""
    keep = ("prompt", "answer", "explanation", "answer_kind", "type", "ege", "title",
            "topic", "difficulty", "source", "source_url", "checks", "attempts", "task_id")
    snap = {k: task.get(k) for k in keep if task.get(k) is not None}
    snap.setdefault("checks", ["Повторение из тетради ошибок"])
    snap.setdefault("attempts", 1)
    snap.setdefault("source", "generated")
    snap.setdefault("answer_kind", "str")
    snap.setdefault("difficulty", "medium")
    snap.setdefault("topic", "ЕГЭ")
    snap.setdefault("title", f"Задание №{task.get('ege', '?')}")
    return snap


def load_task(row):
    try:
        return json.loads(row["task_json"])
    except Exception:
        return None


# ---------------------------------------------------------------- запись попыток
def _touch_skill(user_id, skill, correct, seconds=0):
    db.ex("""INSERT INTO user_skills(user_id, skill, attempts, correct, seconds, updated_at)
             VALUES(?,?,1,?,?,?)
             ON CONFLICT(user_id, skill) DO UPDATE SET
               attempts=attempts+1, correct=correct+?, seconds=seconds+?, updated_at=?""",
          (user_id, skill, 1 if correct else 0, int(seconds or 0), db.now(),
           1 if correct else 0, int(seconds or 0), db.now()))


def _advance_schedule(row, correct):
    """SM-2-lite: верный ответ увеличивает интервал, ошибка сбрасывает его."""
    reps = int(row["reps"] or 0)
    ease = float(row["ease"] or 2.5)
    interval = int(row["interval_days"] or 1)
    lapses = int(row["lapses"] or 0)
    if correct:
        reps += 1
        if reps <= len(INTERVALS):
            interval = INTERVALS[reps - 1]
        else:
            interval = min(180, max(interval + 1, int(round(interval * ease))))
        ease = min(3.0, ease + 0.05)
    else:
        reps = 0
        interval = 1
        ease = max(1.3, ease - 0.2)
        lapses += 1
    return reps, interval, ease, lapses, _add_days(interval)


def record_exam_attempt(user_id, task, correct, given="", seconds=0,
                        hint_used=0, session_id=""):
    """Сохраняет попытку и обновляет очередь повторения. Возвращает due-дату."""
    if not user_id:
        return None
    ege = int(task.get("ege") or 0)
    topic = str(task.get("topic") or "ЕГЭ")
    source = str(task.get("source") or "generated")
    key = task_key(task)
    seconds = max(0, min(3600, int(seconds or 0)))
    db.ex("""INSERT INTO exam_attempts(user_id, ege, task_key, source, session_id,
                                      answer, correct, seconds, hint_used, created_at)
             VALUES(?,?,?,?,?,?,?,?,?,?)""",
          (user_id, ege, key, source, str(session_id or "")[:64],
           str(given or "")[:500], 1 if correct else 0, seconds,
           1 if hint_used else 0, db.now()))
    _touch_skill(user_id, f"ege:{ege}", correct, seconds)
    _touch_skill(user_id, f"topic:{topic}", correct, seconds)

    row = db.one("SELECT * FROM review_items WHERE user_id=? AND item_key=?", (user_id, key))
    due = None
    if row:
        reps, interval, ease, lapses, due = _advance_schedule(row, correct)
        db.ex("""UPDATE review_items SET reps=?, interval_days=?, ease=?, lapses=?,
                 due_at=?, last_result=?, updated_at=? WHERE user_id=? AND item_key=?""",
              (reps, interval, ease, lapses, due, 1 if correct else 0, db.now(), user_id, key))
    elif not correct:
        reps, interval, ease, lapses, due = 0, 1, 2.3, 1, _add_days(0)
        db.ex("""INSERT INTO review_items(user_id, item_key, ege, topic, source, task_json,
                 interval_days, ease, reps, lapses, due_at, last_result, created_at, updated_at)
                 VALUES(?,?,?,?,?,?,?,?,?,?,?,0,?,?)
                 ON CONFLICT(user_id, item_key) DO UPDATE SET
                   task_json=excluded.task_json, due_at=excluded.due_at,
                   lapses=lapses+1, updated_at=excluded.updated_at""",
              (user_id, key, ege, topic, source, json.dumps(_task_snapshot(task), ensure_ascii=False),
               interval, ease, reps, lapses, due, db.now(), db.now()))
    return due


def record_lesson_attempt(user_id, lesson_id, block, correct, seconds=0):
    if not user_id:
        return
    _touch_skill(user_id, f"lesson:{lesson_id}", correct, seconds)
    kind = str(block.get("type") or "quiz")
    _touch_skill(user_id, f"format:{kind}", correct, seconds)


# ---------------------------------------------------------------- очередь повторения
def review_items(user_id, limit=20, include_future=False):
    """Возвращает очередь повторения: сначала просроченные, затем ближайшие."""
    limit = max(1, min(int(limit or 20), 50))
    today = _iso(_today())
    if include_future:
        rows = db.q("""SELECT * FROM review_items WHERE user_id=?
                       ORDER BY due_at, lapses DESC, updated_at LIMIT ?""", (user_id, limit))
    else:
        rows = db.q("""SELECT * FROM review_items WHERE user_id=? AND due_at<=?
                       ORDER BY due_at, lapses DESC, updated_at LIMIT ?""", (user_id, today, limit))
    out = []
    for r in rows:
        task = load_task(r)
        if not task:
            continue
        out.append({"row": r, "task": task, "key": r["item_key"]})
    return out


def review_due_count(user_id):
    row = db.one("""SELECT COUNT(*) c FROM review_items
                    WHERE user_id=? AND due_at<=?""", (user_id, _iso(_today())))
    return int(row["c"] if row else 0)


def review_stats(user_id):
    today = _iso(_today())
    total = db.one("SELECT COUNT(*) c FROM review_items WHERE user_id=?", (user_id,))["c"]
    due = db.one("SELECT COUNT(*) c FROM review_items WHERE user_id=? AND due_at<=?", (user_id, today))["c"]
    soon = db.one("""SELECT COUNT(*) c FROM review_items
                     WHERE user_id=? AND due_at>? AND due_at<=?""",
                  (user_id, today, _add_days(7)))["c"]
    learned = db.one("SELECT COUNT(*) c FROM review_items WHERE user_id=? AND reps>=3", (user_id,))["c"]
    return {"total": int(total), "due": int(due), "soon": int(soon), "learned": int(learned)}


# ---------------------------------------------------------------- аналитика
def _skill_rows(user_id, prefix):
    return db.q("SELECT * FROM user_skills WHERE user_id=? AND skill LIKE ?", (user_id, prefix + "%"))


def overview(user_id, days=14):
    ege_rows = _skill_rows(user_id, "ege:")
    skills = []
    for r in ege_rows:
        attempts, correct = int(r["attempts"] or 0), int(r["correct"] or 0)
        accuracy = round(correct / attempts, 3) if attempts else 0.0
        status = "weak" if attempts >= 1 and accuracy < 0.6 else "strong" if attempts >= 3 and accuracy >= 0.85 else "ok"
        skills.append({
            "ege": int(str(r["skill"]).split(":")[1]),
            "attempts": attempts, "correct": correct, "accuracy": accuracy,
            "avgSeconds": round((r["seconds"] or 0) / attempts) if attempts else 0,
            "status": status,
        })
    skills.sort(key=lambda x: x["ege"])
    weak = sorted([s for s in skills if s["status"] == "weak" or (s["attempts"] >= 2 and s["accuracy"] < 0.7)],
                  key=lambda x: (x["accuracy"], -x["attempts"]))[:5]

    total = db.one("SELECT COUNT(*) c, COALESCE(SUM(correct),0) ok FROM exam_attempts WHERE user_id=?",
                   (user_id,))
    total_attempts = int(total["c"] or 0)
    total_correct = int(total["ok"] or 0)
    solved_unique = db.one("""SELECT COUNT(DISTINCT task_key) c FROM exam_attempts
                              WHERE user_id=? AND correct=1""", (user_id,))["c"]

    start = _iso(_today() - timedelta(days=days - 1))
    rows = db.q("""SELECT substr(created_at,1,10) day, COUNT(*) total,
                          SUM(correct) ok FROM exam_attempts
                   WHERE user_id=? AND substr(created_at,1,10)>=?
                   GROUP BY day ORDER BY day""", (user_id, start))
    by_day = {r["day"]: r for r in rows}
    trend = []
    for i in range(days):
        d = _iso(_today() - timedelta(days=days - 1 - i))
        r = by_day.get(d)
        trend.append({"day": d, "total": int(r["total"]) if r else 0,
                      "correct": int(r["ok"] or 0) if r else 0})

    topics = []
    for r in _skill_rows(user_id, "topic:"):
        attempts, correct = int(r["attempts"] or 0), int(r["correct"] or 0)
        topics.append({"topic": str(r["skill"]).split(":", 1)[1], "attempts": attempts,
                       "correct": correct,
                       "accuracy": round(correct / attempts, 3) if attempts else 0.0})
    topics.sort(key=lambda x: (x["accuracy"], -x["attempts"]))

    return {
        "attempts": total_attempts, "correct": total_correct,
        "accuracy": round(total_correct / total_attempts, 3) if total_attempts else 0.0,
        "solvedUnique": int(solved_unique),
        "skills": skills, "weakNumbers": weak, "topics": topics[:8],
        "review": review_stats(user_id), "trend": trend,
        "lessonErrors": len(active_lesson_errors(user_id, 100)),
    }


def study_payload(user_id):
    """Компактный блок для дашборда."""
    ov = overview(user_id)
    return {
        "accuracy": ov["accuracy"], "attempts": ov["attempts"],
        "solvedUnique": ov["solvedUnique"], "review": ov["review"],
        "weakNumbers": ov["weakNumbers"], "trend": ov["trend"][-7:],
        "lessonErrors": ov["lessonErrors"],
        "weakTopics": [t for t in ov["topics"] if t["attempts"] >= 2][:4],
    }


# ---------------------------------------------------------------- тетрадь ошибок
def ege_errors(user_id, limit=30):
    rows = db.q("""SELECT * FROM exam_attempts WHERE user_id=? AND correct=0
                   ORDER BY created_at DESC LIMIT 200""", (user_id,))
    seen = set()
    out = []
    for r in rows:
        key = r["task_key"] or ""
        if not key or key in seen:
            continue
        seen.add(key)
        item = db.one("SELECT * FROM review_items WHERE user_id=? AND item_key=?", (user_id, key))
        task = load_task(item) if item else None
        if not task:
            continue
        out.append({
            "key": key, "ege": int(r["ege"] or task.get("ege") or 0),
            "title": task.get("title") or f"Задание №{r['ege']}",
            "topic": task.get("topic") or "ЕГЭ", "prompt": task.get("prompt") or "",
            "answerKind": task.get("answer_kind") or "str",
            "yourAnswer": r["answer"] or "", "createdAt": r["created_at"],
            "dueAt": item["due_at"], "reps": item["reps"], "lapses": item["lapses"],
            "source": task.get("source") or "real",
            "overdue": bool(item["due_at"] and item["due_at"] <= _iso(_today())),
        })
        if len(out) >= limit:
            break
    return out


def active_lesson_errors(user_id, limit=20):
    """Ошибки в уроках, которые ещё не были исправлены более поздней попыткой."""
    rows = db.q("""SELECT a.*, l.title lesson_title, l.icon lesson_icon
                   FROM attempts a JOIN lessons l ON l.id=a.lesson_id
                   WHERE a.user_id=? ORDER BY a.created_at DESC LIMIT 400""", (user_id,))
    # Для каждого блока важен последний результат, поэтому идём от новых к старым.
    latest = {}
    for r in rows:
        k = (r["lesson_id"], str(r["block_id"]))
        if k not in latest:
            latest[k] = r
    out = []
    for (lesson_id, block_id), r in latest.items():
        if r["correct"]:
            continue
        lesson = db.one("SELECT * FROM lessons WHERE id=?", (lesson_id,))
        question = ""
        if lesson:
            block = next((b for b in db.jload(lesson["blocks"], []) if str(b.get("id")) == block_id), None)
            if block:
                d = block.get("data") or {}
                question = d.get("question") or d.get("task") or d.get("title") or ""
                if not question:
                    question = {"quiz_choice": "Выбор варианта", "quiz_fill": "Заполни пропуск",
                                "quiz_input": "Введи ответ", "quiz_parsons": "Собери код",
                                "quiz_trace": "Трассировка", "quiz_blitz": "Блиц"}.get(block.get("type"), "Задание урока")
        out.append({"lessonId": lesson_id, "lessonTitle": r["lesson_title"],
                    "lessonIcon": r["lesson_icon"], "blockId": block_id,
                    "kind": r["kind"], "question": str(question)[:260],
                    "createdAt": r["created_at"]})
        if len(out) >= limit:
            break
    return out


# ---------------------------------------------------------------- адаптивность
def adaptive_weights(user_id, available):
    """Веса номеров ЕГЭ: слабые и просроченные задания получают больший шанс."""
    available = [int(n) for n in available]
    if not available:
        return []
    skills = {int(str(r["skill"]).split(":")[1]): r for r in _skill_rows(user_id, "ege:")}
    due = {}
    for r in db.q("""SELECT ege, COUNT(*) c FROM review_items
                     WHERE user_id=? AND due_at<=? GROUP BY ege""", (user_id, _iso(_today()))):
        due[int(r["ege"] or 0)] = int(r["c"])
    weights = []
    for n in available:
        s = skills.get(n)
        if not s or not s["attempts"]:
            w = 1.25                      # новые номера тоже должны появляться
        else:
            accuracy = (s["correct"] or 0) / max(1, s["attempts"])
            w = 1.0 + (1.0 - accuracy) * 4.0 + min(2.0, (s["attempts"] or 0) * 0.15)
            if accuracy >= 0.9:
                w *= 0.55                 # не зацикливаемся на том, что уже получается
        w += due.get(n, 0) * 2.5
        weights.append((n, max(0.1, w)))
    return weights


def pick_adaptive_numbers(user_id, count, available, rng=None):
    rng = rng or random
    pool = adaptive_weights(user_id, available)
    picked = []
    count = max(1, min(int(count or 1), len(pool)))
    while pool and len(picked) < count:
        total = sum(w for _, w in pool)
        roll = rng.random() * total
        acc = 0.0
        idx = len(pool) - 1
        for i, (_, w) in enumerate(pool):
            acc += w
            if roll <= acc:
                idx = i
                break
        picked.append(pool.pop(idx)[0])
    return picked


def weak_numbers_for_dashboard(user_id, limit=4):
    ov = overview(user_id)
    return ov["weakNumbers"][:limit]
