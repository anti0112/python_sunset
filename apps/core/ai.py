"""AI-тьютор: объяснение ошибок с безопасным офлайн-фолбэком."""
import hashlib
import json
import os
import re
import urllib.request
from datetime import date

from core.models import AiCache, AiRequest
from core.utils import now_iso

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


def usage(user_id):
    count = AiRequest.objects.filter(
        user_id=user_id, created_at__startswith=date.today().isoformat()
    ).count()
    return {"used": count, "limit": DAILY_LIMIT, "enabled": enabled()}


def _can_use(user_id):
    return enabled() and usage(user_id)["used"] < DAILY_LIMIT


def _cache_key(kind, payload):
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return f"{kind}:{hashlib.sha1(raw.encode('utf-8')).hexdigest()}"


def _cache_get(key):
    row = AiCache.objects.filter(cache_key=key).first()
    return row.response if row else None


def _cache_put(key, response):
    AiCache.objects.update_or_create(
        cache_key=key, defaults={"response": response, "created_at": now_iso()}
    )


def _log(user_id, kind, model, ok, cache_key, prompt_tokens=0, reply_tokens=0):
    AiRequest.objects.create(
        user_id=user_id, kind=kind, model=model, ok=ok, cache_key=cache_key,
        prompt_tokens=int(prompt_tokens or 0), reply_tokens=int(reply_tokens or 0),
        created_at=now_iso(),
    )


def _call(messages, max_tokens=420, temperature=0.4):
    base = os.environ.get("PQ_AI_BASE_URL", "").rstrip("/")
    if not base:
        raise RuntimeError("PQ_AI_BASE_URL не задан")
    body = json.dumps({
        "model": os.environ.get("PQ_AI_MODEL", "gpt-4o-mini"),
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }).encode("utf-8")
    req = urllib.request.Request(base + "/chat/completions", data=body, method="POST", headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer " + os.environ.get("PQ_AI_API_KEY", ""),
    })
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
    usage_data = data.get("usage") or {}
    return text.strip(), int(usage_data.get("prompt_tokens") or 0), int(usage_data.get("completion_tokens") or 0)


def _strip_html(text):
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
        lines.append("Проверь три вещи: границы условия (включительно или нет), порядок операций и арифметику на последнем шаге. Чаще всего ответ отличается ровно на единицу из-за границы.")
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
    given = str(given or "")[:400]
    key = _cache_key("explain", {
        "prompt": task.get("prompt"), "given": given, "topic": task.get("topic"),
        "answer": task.get("answer"),
    })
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
        text, pt, rt = _call([
            {"role": "system", "content": system},
            {"role": "user", "content": user_msg},
        ])
        if not text:
            raise RuntimeError("пустой ответ модели")
        _log(user_id, "explain", os.environ.get("PQ_AI_MODEL", ""), True, key, pt, rt)
        _cache_put(key, text)
        return {"text": text, "source": "ai", "cached": False,
                "remaining": max(0, DAILY_LIMIT - usage(user_id)["used"] - 1)}
    except Exception as exc:
        _log(user_id, "explain", os.environ.get("PQ_AI_MODEL", ""), False, key)
        return {"text": fallback, "source": "fallback", "cached": False,
                "remaining": max(0, DAILY_LIMIT - usage(user_id)["used"]),
                "note": f"AI временно недоступен ({type(exc).__name__}) — показана умная подсказка."}
