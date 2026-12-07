"""AI-тьютор Python Quest.

Провайдер-агностик: любой OpenAI-совместимый endpoint.
Ключ живёт только на сервере. Без ключа модуль не ломает сайт, а отдаёт
детерминированную подсказку, поэтому кнопка «Объясни ошибку» работает всегда.
"""
import hashlib
import json
import os
import urllib.error
import urllib.request
from datetime import date

import db

DAILY_LIMIT = int(os.environ.get("PQ_AI_DAILY_LIMIT", "20") or 20)


def enabled():
    if os.environ.get("PQ_AI_ENABLED", "1") in ("0", "false", "False"):
        return False
    return bool(os.environ.get("PQ_AI_API_KEY") and os.environ.get("PQ_AI_BASE_URL"))


def config():
    return {
        "enabled": enabled(),
        "model": os.environ.get("PQ_AI_MODEL", "gpt-4o-mini"),
        "baseUrl": os.environ.get("PQ_AI_BASE_URL", ""),
        "dailyLimit": DAILY_LIMIT,
    }


def _today():
    return date.today().isoformat()


def usage(user_id):
    row = db.one("""SELECT COUNT(*) c FROM ai_requests
                    WHERE user_id=? AND substr(created_at,1,10)=?""", (user_id, _today()))
    return {"used": int(row["c"] if row else 0), "limit": DAILY_LIMIT, "enabled": enabled()}


def _can_use(user_id):
    if not enabled():
        return False
    return usage(user_id)["used"] < DAILY_LIMIT


def _cache_key(kind, payload):
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return f"{kind}:{hashlib.sha1(raw.encode('utf-8')).hexdigest()}"


def _cache_get(key):
    row = db.one("SELECT response FROM ai_cache WHERE cache_key=?", (key,))
    return row["response"] if row else None


def _cache_put(key, response):
    db.ex("""INSERT INTO ai_cache(cache_key, response, created_at) VALUES(?,?,?)
             ON CONFLICT(cache_key) DO UPDATE SET response=excluded.response,
             created_at=excluded.created_at""", (key, response, db.now()))


def _log(user_id, kind, model, ok, cache_key, prompt_tokens=0, reply_tokens=0):
    db.ex("""INSERT INTO ai_requests(user_id, kind, model, ok, cache_key,
             prompt_tokens, reply_tokens, created_at) VALUES(?,?,?,?,?,?,?,?)""",
          (user_id, kind, model, 1 if ok else 0, cache_key,
           int(prompt_tokens or 0), int(reply_tokens or 0), db.now()))


def _call(messages, max_tokens=420, temperature=0.4):
    base = os.environ.get("PQ_AI_BASE_URL", "").rstrip("/")
    if not base:
        raise RuntimeError("PQ_AI_BASE_URL не задан")
    url = base + "/chat/completions"
    body = json.dumps({
        "model": os.environ.get("PQ_AI_MODEL", "gpt-4o-mini"),
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer " + os.environ.get("PQ_AI_API_KEY", ""),
    })
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
    u = data.get("usage") or {}
    return text.strip(), int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)


def _strip_html(text):
    import re
    s = re.sub(r"<br\s*/?>", "\n", str(text or ""))
    s = re.sub(r"</(p|div|li|tr)>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("&nbsp;", " ").replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]{2,}", " ", s)).strip()


def _fallback_explanation(task, given):
    topic = task.get("topic") or "эта тема"
    kind = task.get("answer_kind") or "str"
    lines = [f"Разберём ошибку без готового ответа. Тема: <b>{topic}</b>."]
    if kind == "int":
        lines.append("Проверь три вещи: границы условия (включительно или нет), порядок операций и арифметику на последнем шаге. "
                     "Чаще всего ответ отличается ровно на единицу из-за границы.")
    elif kind == "text":
        lines.append("Разбей решение на строки и сверь каждую строку отдельно. Проверь, не потерялись ли пробелы и пустые строки.")
    else:
        lines.append("Сравни свой ответ с условием посимвольно: регистр, лишние пробелы и разделители — самая частая причина несовпадения.")
    if given:
        shown = _strip_html(given)[:120]
        lines.append(f"Твой ответ: <code>{shown}</code>. Попробуй пересчитать тот шаг, где он мог разойтись с условием.")
    lines.append("Открой «Разбор», если нужен полный ход решения — но сначала попробуй найти место ошибки сам.")
    return "\n".join(lines)


def explain_error(user_id, task, given="", seconds=0):
    """Объясняет ошибку. Возвращает {text, source, remaining, cached}."""
    given = str(given or "")[:400]
    payload = {"prompt": task.get("prompt"), "given": given, "topic": task.get("topic"),
               "answer": task.get("answer")}
    key = _cache_key("explain", payload)
    cached = _cache_get(key)
    if cached:
        return {"text": cached, "source": "cache", "cached": True,
                "remaining": max(0, DAILY_LIMIT - usage(user_id)["used"])}

    fallback = _fallback_explanation(task, given)
    if not _can_use(user_id):
        return {"text": fallback, "source": "fallback", "cached": False,
                "remaining": max(0, DAILY_LIMIT - usage(user_id)["used"]),
                "note": "AI-тьютор выключен или дневной лимит исчерпан — показана умная подсказка."}

    system = (
        "Ты — терпеливый преподаватель информатики и Python. Объясняй ошибку ученика "
        "по-русски, коротко и по делу. НЕ называй финальный правильный ответ и не пиши "
        "готовое решение целиком. Дай 2–4 наводящих шага, укажи типичную ловушку и задай "
        "один вопрос, который поможет ученику самому найти ошибку. Можно использовать "
        "HTML-теги <b>, <code>, <br>."
    )
    user_msg = (
        f"Условие задачи:\n{_strip_html(task.get('prompt'))[:3500]}\n\n"
        f"Тема: {task.get('topic')}\n"
        f"Ответ ученика: {given or '(пусто)'}\n"
        f"Правильный ответ (для проверки, НЕ раскрывай его): {task.get('answer')}\n"
        f"Эталонный разбор (используй как опору, но не пересказывай целиком):\n"
        f"{_strip_html(task.get('explanation'))[:2500]}\n\n"
        "Объясни, где могла возникнуть ошибка, и что проверить дальше."
    )
    try:
        text, pt, rt = _call([{"role": "system", "content": system},
                              {"role": "user", "content": user_msg}])
        if not text:
            raise RuntimeError("пустой ответ модели")
        _log(user_id, "explain", os.environ.get("PQ_AI_MODEL", ""), True, key, pt, rt)
        _cache_put(key, text)
        return {"text": text, "source": "ai", "cached": False,
                "remaining": max(0, DAILY_LIMIT - usage(user_id)["used"] - 1)}
    except Exception as e:
        _log(user_id, "explain", os.environ.get("PQ_AI_MODEL", ""), False, key)
        return {"text": fallback, "source": "fallback", "cached": False,
                "remaining": max(0, DAILY_LIMIT - usage(user_id)["used"]),
                "note": f"AI временно недоступен ({type(e).__name__}) — показана умная подсказка."}


def review_project(user_id, project, code, report):
    """Фидбек по проекту: сначала проверяет тесты, затем (если есть ключ) AI-ревью."""
    passed = bool(report.get("success"))
    checks = report.get("tests") or []
    fallback_lines = []
    if passed:
        fallback_lines.append("<b>Тесты пройдены.</b> Отличная работа: поведение программы совпало с ожидаемым.")
        fallback_lines.append("Проверь читаемость: имена переменных, разбиение на функции и обработку крайних случаев.")
    else:
        fallback_lines.append("<b>Тесты пока не пройдены.</b>")
        for t in checks:
            if not t.get("ok"):
                fallback_lines.append(f"• {t.get('name') or 'Тест'}: {t.get('message') or 'не совпало'}")
        fallback_lines.append("Исправь первое падение, запусти снова, затем переходи к следующему.")
    fallback = "\n".join(fallback_lines)

    if not _can_use(user_id):
        return {"text": fallback, "source": "fallback", "passed": passed}
    key = _cache_key("project", {"project": project.get("slug"), "code": code, "passed": passed})
    cached = _cache_get(key)
    if cached:
        return {"text": cached, "source": "cache", "passed": passed}
    rubric = project.get("rubric") or []
    system = (
        "Ты — код-ревьюер учебных проектов. Дай доброжелательный фидбек по-русски: "
        "2–4 пункта, что получилось, и 2–4 конкретных улучшения. Не пиши готовый код "
        "целиком, максимум короткие фрагменты. Оценивай по рубрике. HTML: <b>, <code>, <br>, <ul>, <li>."
    )
    user_msg = (
        f"Проект: {project.get('title')}\nОписание: {_strip_html(project.get('description'))}\n"
        f"Рубрика: {json.dumps(rubric, ensure_ascii=False)}\n"
        f"Тесты: {'пройдены' if passed else 'не пройдены'}\n"
        f"Отчёт тестов: {json.dumps(checks, ensure_ascii=False)[:2500]}\n"
        f"Код ученика:\n```python\n{str(code)[:7000]}\n```"
    )
    try:
        text, pt, rt = _call([{"role": "system", "content": system},
                              {"role": "user", "content": user_msg}], max_tokens=650)
        if not text:
            raise RuntimeError("пустой ответ модели")
        _log(user_id, "project", os.environ.get("PQ_AI_MODEL", ""), True, key, pt, rt)
        _cache_put(key, text)
        return {"text": text, "source": "ai", "passed": passed}
    except Exception:
        _log(user_id, "project", os.environ.get("PQ_AI_MODEL", ""), False, key)
        return {"text": fallback, "source": "fallback", "passed": passed}
