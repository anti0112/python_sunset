"""Тренажёр ЕГЭ: генерация заданий, проверка и повторение."""
import hashlib
import random
from datetime import date, timedelta

from django.utils import timezone

from analytics.models import ReviewItem
from exams import bank, generator
from exams.models import ExamAttempt
from gamification.models import UserSkill

INTERVALS = (1, 3, 7, 16, 35, 60)
SOURCE_LABELS = {"real": "Банк КЕГЭ", "generated": "Генератор", "mixed": "Смешанный"}


def _hash(text):
    return hashlib.sha1(str(text or "").encode("utf-8")).hexdigest()[:16]


def task_key(task):
    tid = task.get("task_id")
    if tid:
        return f"real:{tid}"
    if task.get("source") == "real":
        return f"real:{task.get('ege')}:{_hash(task.get('prompt'))}"
    return f"gen:{task.get('type')}:{_hash(task.get('prompt'))}"


def task_snapshot(task):
    keep = (
        "prompt", "answer", "explanation", "answer_kind", "type", "ege", "title",
        "topic", "difficulty", "source", "source_url", "checks", "attempts", "task_id",
    )
    snap = {k: task.get(k) for k in keep if task.get(k) is not None}
    snap.setdefault("checks", ["Повторение из тетради ошибок"])
    snap.setdefault("attempts", 1)
    snap.setdefault("source", "generated")
    snap.setdefault("answer_kind", "str")
    snap.setdefault("difficulty", "medium")
    snap.setdefault("topic", "ЕГЭ")
    snap.setdefault("title", f"Задание №{task.get('ege', '?')}")
    return snap


def build_tasks(mode="single", number=None, count=1, source="mixed", numbers=None):
    return generator.build_tasks(
        mode=mode, number=number, count=count, source=source,
        rng=random, numbers=numbers,
    )


def _touch_skill(user, skill, correct, seconds=0):
    row, _ = UserSkill.objects.get_or_create(user=user, skill=skill)
    row.attempts += 1
    row.correct += 1 if correct else 0
    row.seconds += int(seconds or 0)
    row.updated_at = timezone.now().isoformat(timespec="seconds")
    row.save(update_fields=["attempts", "correct", "seconds", "updated_at"])


def _advance(row, correct):
    reps = int(row.reps or 0)
    ease = float(row.ease or 2.5)
    interval = int(row.interval_days or 1)
    lapses = int(row.lapses or 0)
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
    row.reps = reps
    row.interval_days = interval
    row.ease = ease
    row.lapses = lapses
    row.due_at = (date.today() + timedelta(days=interval)).isoformat()
    row.last_result = correct
    row.updated_at = timezone.now().isoformat(timespec="seconds")
    row.save(update_fields=[
        "reps", "interval_days", "ease", "lapses", "due_at", "last_result", "updated_at",
    ])


def record_attempt(user, task, correct, given="", seconds=0, hint_used=False, session_id=""):
    ege = int(task.get("ege") or 0)
    topic = str(task.get("topic") or "ЕГЭ")
    source = str(task.get("source") or "generated")
    key = task_key(task)
    seconds = max(0, min(3600, int(seconds or 0)))
    ExamAttempt.objects.create(
        user=user, ege=ege, task_key=key, source=source, session_id=str(session_id or "")[:80],
        answer=str(given or "")[:500], correct=bool(correct), seconds=seconds,
        hint_used=bool(hint_used), created_at=timezone.now().isoformat(timespec="seconds"),
    )
    _touch_skill(user, f"ege:{ege}", correct, seconds)
    _touch_skill(user, f"topic:{topic}", correct, seconds)

    row = ReviewItem.objects.filter(user=user, item_key=key).first()
    if row:
        _advance(row, correct)
    elif not correct:
        ReviewItem.objects.create(
            user=user, item_key=key, ege=ege, topic=topic, source=source,
            task_json=task_snapshot(task), interval_days=1, ease=2.3, reps=0, lapses=1,
            due_at=date.today().isoformat(), last_result=False,
            created_at=timezone.now().isoformat(timespec="seconds"),
            updated_at=timezone.now().isoformat(timespec="seconds"),
        )


def review_queue(user, limit=20, include_future=False):
    limit = max(1, min(int(limit or 20), 50))
    qs = ReviewItem.objects.filter(user=user)
    if not include_future:
        qs = qs.filter(due_at__lte=date.today().isoformat())
    rows = qs.order_by("due_at", "-lapses", "updated_at")[:limit]
    out = []
    for row in rows:
        data = row.task_json or {}
        if not isinstance(data, dict) or not data.get("prompt"):
            continue
        out.append({"row": row, "task": data, "key": row.item_key})
    return out


def review_stats(user):
    today = date.today().isoformat()
    qs = ReviewItem.objects.filter(user=user)
    due = qs.filter(due_at__lte=today).count()
    soon = qs.filter(due_at__gt=today, due_at__lte=(date.today() + timedelta(days=7)).isoformat()).count()
    learned = qs.filter(reps__gte=3).count()
    total = qs.count()
    return {"total": total, "due": due, "soon": soon, "learned": learned}


def is_trusted_review_task(task):
    return bool(task and task.get("prompt"))


def catalog():
    data = bank.counts_payload()
    data["source_label"] = SOURCE_LABELS
    return data
