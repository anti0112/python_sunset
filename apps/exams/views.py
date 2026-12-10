"""Тренажёр ЕГЭ и тетрадь ошибок."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST

from accounts.services import public_user
from exams import bank, generator, services


def _session(request):
    return request.session.get("pq_exam") or None


def _save(request, data):
    request.session["pq_exam"] = data
    request.session.modified = True


def _clear(request):
    request.session.pop("pq_exam", None)
    request.session.modified = True


@require_GET
def practice(request):
    data = _session(request)
    review = services.review_stats(request.user) if request.user.is_authenticated else None
    ctx = {
        "page_title": "Тренажёр ЕГЭ", "page_eyebrow": "Практика",
        "active_nav": "practice", "catalog": services.catalog(),
        "review": review, "session": None,
    }
    if data and data.get("tasks"):
        index = min(int(data.get("index", 0)), len(data["tasks"]) - 1)
        task = dict(data["tasks"][index])
        result = (data.get("answers") or {}).get(str(index))
        ctx.update({
            "session": data, "task": task, "index": index,
            "number": index + 1, "total": len(data["tasks"]),
            "result": result, "task_number": task.get("ege"),
            "progress_pct": round((index + 1) / len(data["tasks"]) * 100),
            "finished": index >= len(data["tasks"]) - 1,
            "correct_count": sum(1 for v in (data.get("answers") or {}).values() if v.get("correct")),
            "answered_count": len(data.get("answers") or {}),
        })
    return render(request, "exams/practice.html", ctx)


@login_required
@require_POST
def start(request):
    mode = request.POST.get("mode", "single")
    source = request.POST.get("source", "mixed")
    number = request.POST.get("number") or None
    count = request.POST.get("count") or 1
    try:
        if request.POST.get("review"):
            items = services.review_queue(request.user, limit=10)
            tasks = [item["task"] for item in items]
            if not tasks:
                messages.info(request, "В тетради ошибок пока нет заданий для повторения.")
                return redirect("practice")
        else:
            tasks = services.build_tasks(
                mode=mode, number=number, count=count, source=source,
            )
    except (ValueError, TypeError) as exc:
        messages.error(request, str(exc))
        return redirect("practice")
    if not tasks:
        messages.error(request, "Не удалось собрать задания. Попробуй другой номер.")
        return redirect("practice")
    _save(request, {
        "tasks": tasks, "index": 0, "answers": {},
        "mode": mode, "source": source,
        "started": True,
    })
    return redirect("practice")


@login_required
@require_POST
def answer(request):
    data = _session(request)
    if not data or not data.get("tasks"):
        messages.error(request, "Сессия тренажёра не найдена. Начни заново.")
        return redirect("practice")
    index = min(int(request.POST.get("index", 0)), len(data["tasks"]) - 1)
    task = data["tasks"][index]
    given = (request.POST.get("answer") or "").strip()
    if not given:
        messages.error(request, "Введи ответ.")
        return redirect("practice")
    seconds = int(request.POST.get("seconds") or 0)
    correct = generator.answers_match(task.get("answer"), given)
    services.record_attempt(
        request.user, task, correct, given=given, seconds=seconds,
        session_id=request.session.session_key or "",
    )
    data.setdefault("answers", {})[str(index)] = {
        "given": given, "correct": correct,
        "explanation": task.get("explanation", ""),
        "answer": task.get("answer", ""),
    }
    _save(request, data)
    return redirect("practice")


@login_required
@require_POST
def next_task(request):
    data = _session(request)
    if not data:
        return redirect("practice")
    data["index"] = min(int(data.get("index", 0)) + 1, len(data.get("tasks") or []) - 1)
    _save(request, data)
    return redirect("practice")


@login_required
@require_POST
def finish(request):
    data = _session(request)
    answers = (data or {}).get("answers") or {}
    correct = sum(1 for v in answers.values() if v.get("correct"))
    total = len(answers)
    _clear(request)
    if total:
        messages.success(request, f"Тренировка завершена: {correct} из {total} верно.")
    return redirect("practice")


@login_required
@require_GET
def errors(request):
    include_future = request.GET.get("all") == "1"
    items = services.review_queue(request.user, limit=30, include_future=include_future)
    stats = services.review_stats(request.user)
    return render(request, "exams/errors.html", {
        "items": items, "stats": stats, "include_future": include_future,
        "page_title": "Тетрадь ошибок", "page_eyebrow": "Повторение",
        "active_nav": "errors",
        "profile": public_user(request.user, extra=False),
    })
