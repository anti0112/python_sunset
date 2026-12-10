"""Каталог курсов, страница курса и плеер урока."""
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET

from accounts.services import public_user
from learning.access import can_teach_lesson, can_view_course, visible_courses
from learning.models import Course, Lesson, Progress
from learning.services import (
    check_blitz_item,
    check_quiz,
    lesson_blocks,
    find_block,
    progress_dict,
    run_practice,
    sanitize_block,
    save_draft,
    try_complete,
    use_hint,
)
from organizations.services import ensure_personal_org

DIFF_LABEL = {"EASY": "Для новичков", "MEDIUM": "Средний", "HARD": "Сложный"}


def _lesson_stats(lesson):
    blocks = lesson_blocks(lesson)
    quiz = sum(1 for b in blocks if str(b.get("type", "")).startswith("quiz_"))
    practice = sum(1 for b in blocks if b.get("type") in ("monster", "canvas", "maze"))
    xp = 0
    for b in blocks:
        data = b.get("data") or {}
        if b.get("type") in ("monster", "canvas", "maze"):
            xp += (data.get("reward") or {}).get("xp", 60)
        elif str(b.get("type", "")).startswith("quiz_"):
            from learning.services import XP_BY_TYPE

            xp += XP_BY_TYPE.get(b["type"], 10)
    return {"quiz_count": quiz, "practice_count": practice, "xp": xp, "blocks": len(blocks)}


def _course_progress(user, course):
    lessons = list(course.lessons.filter(published=True))
    total = len(lessons)
    if not user or not user.is_authenticated:
        return {"pct": 0, "done": 0, "total": total, "lessons": lessons}
    done_map = {
        p.lesson_id: p
        for p in Progress.objects.filter(user=user, lesson__in=lessons)
    }
    done = sum(1 for l in lessons if l.id in done_map and done_map[l.id].completed)
    return {
        "pct": round(done / total * 100) if total else 0,
        "done": done, "total": total, "lessons": lessons, "rows": done_map,
    }


@require_GET
def courses(request):
    diff = request.GET.get("diff", "all")
    query = request.GET.get("q", "").strip()
    items = list(visible_courses(request.user).prefetch_related("lessons"))
    if diff in ("EASY", "MEDIUM", "HARD"):
        items = [c for c in items if c.difficulty == diff]
    if query:
        q = query.lower()
        items = [c for c in items if q in c.title.lower() or q in (c.description or "").lower()]
    user = request.user if request.user.is_authenticated else None
    cards = []
    for c in items:
        stats = _course_progress(user, c)
        locked = bool(user and user.is_authenticated and user.xp is not None and False)
        if user and user.is_authenticated:
            from accounts.services import level_info

            locked = level_info(user.xp)["level"] < c.required_level
        cards.append({
            "course": c, "pct": stats["pct"], "done": stats["done"],
            "total": stats["total"], "locked": locked,
            "diff_label": DIFF_LABEL.get(c.difficulty, c.difficulty),
        })
    return render(request, "learning/courses.html", {
        "cards": cards, "diff": diff, "query": query,
        "page_title": "Курсы", "page_eyebrow": "Каталог обучения",
        "active_nav": "courses",
    })


@require_GET
def course_detail(request, pk):
    course = get_object_or_404(Course, pk=pk)
    if not can_view_course(request.user, course):
        return render(request, "learning/course_locked.html", {
            "course": course, "page_title": course.title,
            "page_eyebrow": "Курс", "active_nav": "courses",
        }, status=403)
    user = request.user if request.user.is_authenticated else None
    stats = _course_progress(user, course)
    rows = stats.get("rows", {})
    lessons = []
    for l in stats["lessons"]:
        s = _lesson_stats(l)
        p = rows.get(l.id)
        lessons.append({
            "lesson": l, "quiz_count": s["quiz_count"], "practice_count": s["practice_count"],
            "xp": s["xp"], "completed": bool(p and p.completed),
            "pct": 0,
        })
    locked = False
    if user:
        from accounts.services import level_info

        locked = level_info(user.xp)["level"] < course.required_level
    next_lesson = next((l["lesson"] for l in lessons if not l["completed"]), None)
    teach_lesson = next_lesson or (lessons[0]["lesson"] if lessons else None)
    return render(request, "learning/course.html", {
        "course": course, "lessons": lessons, "pct": stats["pct"],
        "done": stats["done"], "total": stats["total"], "locked": locked,
        "next_lesson": next_lesson, "diff_label": DIFF_LABEL.get(course.difficulty, course.difficulty),
        "can_teach": can_teach_lesson(request.user, teach_lesson),
        "teach_lesson": teach_lesson,
        "page_title": course.title, "page_eyebrow": "Курс", "active_nav": "courses",
    })


def _lesson_context(request, lesson):
    course = lesson.course
    if not can_view_course(request.user, course):
        return None
    if not lesson.published and not (
        request.user.is_authenticated and course.owner_id == request.user.id
    ):
        return None
    blocks = [
        sanitize_block(b) if (
            str(b.get("type", "")).startswith("quiz_")
            or b.get("type") in ("monster", "canvas", "maze")
        ) else b
        for b in lesson_blocks(lesson)
    ]
    progress = (
        progress_dict(request.user, lesson)
        if request.user.is_authenticated
        else {"solved": [], "defeated": [], "hints": [], "drafts": {}, "completed": False,
              "done": 0, "total": 0, "pct": 0, "seconds": 0}
    )
    ordered = list(course.lessons.filter(published=True).order_by("order_idx", "id"))
    ids = [l.id for l in ordered]
    position = ids.index(lesson.id) + 1 if lesson.id in ids else 1
    prev_id = ids[position - 2] if position > 1 else None
    next_id = ids[position] if position < len(ids) else None
    return {
        "lesson": lesson, "course": course, "blocks": blocks,
        "progress": progress, "position": position, "total": len(ids),
        "prev_id": prev_id, "next_id": next_id,
    }


@require_GET
def lesson_detail(request, pk):
    lesson = get_object_or_404(Lesson.objects.select_related("course"), pk=pk)
    ctx = _lesson_context(request, lesson)
    if ctx is None:
        return render(request, "learning/course_locked.html", {
            "course": lesson.course, "page_title": lesson.title,
            "page_eyebrow": "Урок", "active_nav": "courses",
        }, status=403)
    if request.user.is_authenticated:
        ensure_personal_org(request.user)
    quiz_count = sum(1 for b in ctx["blocks"] if str(b["type"]).startswith("quiz_"))
    practice_count = sum(1 for b in ctx["blocks"] if b["type"] in ("monster", "canvas", "maze"))
    ctx.update({
        "page_title": lesson.title, "page_eyebrow": lesson.course.title,
        "active_nav": "courses", "quiz_count": quiz_count,
        "practice_count": practice_count,
        "remaining": max(0, ctx["progress"]["total"] - ctx["progress"]["done"]),
        "can_teach": can_teach_lesson(request.user, lesson),
        "lesson_payload": {
            "lesson": {
                "id": lesson.id, "title": lesson.title, "difficulty": lesson.difficulty,
                "blocks": ctx["blocks"],
            },
            "course": {"id": lesson.course_id, "title": lesson.course.title},
            "progress": ctx["progress"],
            "position": {"index": ctx["position"], "total": ctx["total"]},
            "prevId": ctx["prev_id"], "nextId": ctx["next_id"],
        },
    })
    return render(request, "learning/lesson.html", ctx)


def _teach_pages(lesson):
    """Шаги для режима урока: теория, код, квизы и практика."""
    pages = []
    chapter = "ТЕОРИЯ"
    chapter_title = lesson.title
    quiz_no = practice_no = 0
    for block in lesson_blocks(lesson):
        kind = str(block.get("type") or "")
        data = dict(block.get("data") or {})
        if kind == "heading":
            chapter = data.get("chapter") or "ТЕОРИЯ"
            chapter_title = data.get("title") or chapter
            continue
        if kind == "text":
            pages.append({"kind": "text", "type": kind, "data": data,
                          "chapter": chapter, "title": chapter_title, "icon": "📖"})
        elif kind == "code":
            pages.append({"kind": "code", "type": kind, "data": data,
                          "chapter": chapter, "title": data.get("title") or chapter_title,
                          "icon": "💻"})
        elif kind in ("monster", "canvas", "maze"):
            practice_no += 1
            title = data.get("name") or (
                "Холст" if kind == "canvas" else "Лабиринт" if kind == "maze"
                else f"Практика {practice_no}" if practice_no > 1 else "Практика"
            )
            pages.append({"kind": "practice", "type": kind, "data": data,
                          "chapter": chapter, "title": title, "icon": "✍️"})
        elif kind.startswith("quiz_"):
            quiz_no += 1
            pages.append({"kind": "quiz", "type": kind, "data": data,
                          "chapter": chapter, "title": f"Задание {quiz_no}", "icon": "❓"})
    if not pages:
        pages.append({
            "kind": "text", "type": "text",
            "data": {"content": "<p>В этом уроке пока нет материалов.</p>"},
            "chapter": chapter, "title": lesson.title, "icon": "📖",
        })
    return pages


@require_GET
def lesson_teach(request, pk):
    lesson = get_object_or_404(Lesson.objects.select_related("course"), pk=pk)
    if not request.user.is_authenticated:
        return redirect(f"/login/?next={request.path}")
    if not can_view_course(request.user, lesson.course) or not can_teach_lesson(request.user, lesson):
        return render(request, "learning/course_locked.html", {
            "course": lesson.course, "page_title": lesson.title,
            "page_eyebrow": "Режим урока", "active_nav": "courses",
        }, status=403)
    return render(request, "learning/teach.html", {
        "lesson": lesson, "course": lesson.course, "pages": _teach_pages(lesson),
        "page_title": lesson.title, "page_eyebrow": "Режим урока",
        "active_nav": "courses",
    })


@require_GET
def library_page(request):
    if not request.user.is_authenticated:
        return redirect(f"/login/?next={request.path}")
    return render(request, "learning/library.html", {
        "page_title": "Библиотека", "page_eyebrow": "Материалы",
        "active_nav": "library",
        "profile": public_user(request.user),
    })


@require_GET
def playground_page(request):
    if not request.user.is_authenticated:
        return redirect(f"/login/?next={request.path}")
    return render(request, "learning/playground.html", {
        "page_title": "Песочница", "page_eyebrow": "Python в браузере",
        "active_nav": "playground",
        "profile": public_user(request.user),
    })


@require_GET
def api_courses(request):
    items = [
        {"id": c.id, "title": c.title, "icon": c.icon, "description": c.description,
         "difficulty": c.difficulty, "lessonsCount": c.lessons.count()}
        for c in visible_courses(request.user)
    ]
    return JsonResponse({"courses": items})
