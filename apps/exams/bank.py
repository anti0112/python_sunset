"""Локальный банк реальных заданий КЕГЭ (kompege.ru).

Банк собирается скриптом tools/import_kege.py и лежит в content/exam_bank.json.
Модуль только читает файл и отдаёт задания в формате, совместимом с exam.py.
"""
import html
import json
import os
import random
import re
import threading

from django.conf import settings

BANK_PATH = os.path.join(str(settings.BASE_DIR), "content", "exam_bank.json")

_lock = threading.Lock()
_cache = {"mtime": None, "data": None}

DIFFICULTY = {0: "easy", 1: "medium", 2: "hard"}


def _load():
    try:
        mtime = os.path.getmtime(BANK_PATH)
    except OSError:
        return {"source": "https://kompege.ru", "imported_at": "", "numbers": [], "tasks": []}
    with _lock:
        if _cache["data"] is not None and _cache["mtime"] == mtime:
            return _cache["data"]
        with open(BANK_PATH, encoding="utf-8") as f:
            data = json.load(f)
        tasks = []
        for t in data.get("tasks") or []:
            try:
                number = int(t.get("number"))
                answer = str(t.get("answer") or "").strip()
            except (TypeError, ValueError):
                continue
            if not answer or not t.get("text"):
                continue
            item = dict(t)
            item["number"] = number
            item["answer"] = answer
            item["answer_kind"] = t.get("answer_kind") or "str"
            item["title"] = t.get("title") or f"Задание №{number}"
            item["topic"] = t.get("topic") or "ЕГЭ"
            item["difficulty"] = int(t.get("difficulty") or 0)
            tasks.append(item)
        data["tasks"] = tasks
        data["numbers"] = sorted({t["number"] for t in tasks})
        _cache["data"] = data
        _cache["mtime"] = mtime
        return data


def reload():
    with _lock:
        _cache["data"] = None
        _cache["mtime"] = None
    return _load()


def tasks():
    return list(_load()["tasks"])


def numbers():
    return list(_load()["numbers"])


def count(number=None):
    items = _load()["tasks"]
    if number is None:
        return len(items)
    return sum(1 for t in items if t["number"] == int(number))


def counts_payload():
    data = _load()
    grouped = {}
    for t in data["tasks"]:
        n = t["number"]
        row = grouped.setdefault(n, {
            "ege": n, "title": t["title"], "topic": t["topic"], "count": 0,
        })
        row["count"] += 1
    return {
        "source": data.get("source", "https://kompege.ru"),
        "imported_at": data.get("imported_at", ""),
        "total": len(data["tasks"]),
        "numbers": [grouped[n] for n in sorted(grouped)],
    }


def sample(number=None, limit=10, rng=None, exclude=None):
    """Возвращает до limit случайных заданий (без повторов)."""
    rng = rng or random
    exclude = {str(x) for x in (exclude or set())}
    pool = [t for t in _load()["tasks"]
            if (number is None or t["number"] == int(number)) and str(t["id"]) not in exclude]
    if not pool:
        return []
    limit = max(0, min(int(limit), len(pool)))
    return rng.sample(pool, limit)


_MISSING_IMAGE = re.compile(r'<img\b[^>]*src="([^"]*kege/[^"]+)"[^>]*>', re.IGNORECASE)


def _clean_prompt(text):
    """Убирает рисунки, файлов которых нет в static/kege, чтобы не показывать битые картинки."""
    def keep(match):
        name = match.group(1).split("kege/", 1)[1]
        path = os.path.join(str(settings.BASE_DIR), "static", "kege", name)
        return match.group(0) if os.path.exists(path) else ""

    return _MISSING_IMAGE.sub(keep, text or "")


def to_exam_task(item):
    """Превращает запись банка в задачу формата exam.generate_verified."""
    answer = str(item["answer"])
    explanation = item.get("solution") or (
        f"Правильный ответ: <b>{html.escape(answer, quote=False)}</b>. "
        "Полный разбор доступен в источнике задания."
    )
    return {
        "prompt": _clean_prompt(item["text"]),
        "answer": answer,
        "explanation": explanation,
        "params": {},
        "answer_kind": item["answer_kind"],
        "task_id": str(item.get("id") or ""),
        "type": f"kege{item['number']}",
        "ege": item["number"],
        "title": item["title"],
        "topic": item["topic"],
        "difficulty": DIFFICULTY.get(item["difficulty"], "medium"),
        "source": "real",
        "source_url": item.get("source_url", ""),
        "checks": ["Задание взято из банка КЕГЭ"],
        "attempts": 1,
    }
