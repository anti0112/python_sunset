"""Базовые страницы: health, лендинг и кабинет."""
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET

from accounts.services import level_info, public_user
from analytics.models import Activity
from classrooms.services import homework_overview
from gamification import services as game
from learning.access import visible_courses
from learning.models import Lesson
from learning.services import progress_dict


@require_GET
def health(request):
    return JsonResponse(
        {
            "ok": True,
            "time": timezone.now().isoformat(timespec="seconds"),
            "lessons": Lesson.objects.count(),
            "engine": "django",
        }
    )


@require_GET
def home(request):
    return render(request, "core/home.html", {
        "page_title": "Python Quest",
        "authenticated": request.user.is_authenticated,
    })


@require_GET
def dashboard(request):
    if not request.user.is_authenticated:
        return redirect(f"{reverse('login')}?next={request.path}")
    profile = public_user(request.user, extra=False)
    cards = []
    for course in visible_courses(request.user).prefetch_related("lessons")[:4]:
        lessons = list(course.lessons.filter(published=True))
        done = sum(
            1 for l in lessons
            if progress_dict(request.user, l)["completed"]
        )
        cards.append({
            "course": course,
            "pct": round(done / len(lessons) * 100) if lessons else 0,
            "done": done, "total": len(lessons),
        })
    days = []
    for row in Activity.objects.filter(user=request.user).order_by("-day")[:7]:
        days.append({"day": row.day, "xp": row.xp, "tasks": row.tasks})
    today = Activity.objects.filter(user=request.user, day=timezone.localdate().isoformat()).first()
    shop_data = game.shop_items(request.user)
    return render(request, "core/dashboard.html", {
        "page_title": "Кабинет", "page_eyebrow": "Обзор дня",
        "active_nav": "dashboard", "profile": profile, "cards": cards,
        "days": days,
        "today": {"xp": today.xp if today else 0, "tasks": today.tasks if today else 0},
        "next_level": level_info(request.user.xp)["toNext"],
        "dailies": game.daily_quests(request.user),
        "daily_chest": game.daily_chest(request.user),
        "campaign": game.campaign_quests(request.user),
        "week_plan": game.week_plan(request.user),
        "streak_days": game.streak_calendar(request.user),
        "raid": game.raid_payload(request.user),
        "shop_items": shop_data["items"][:4],
        "shop_next": shop_data["next_unlock"],
        "inventory_items": game.inventory_items(request.user)["items"][:6],
        "recent_achievements": game.achievements(request.user),
        "leaders": game.leaderboard(request.user, limit=5)["leaders"],
        "homework": homework_overview(request.user),
    })


PLACEHOLDERS = {
    "tracks": ("tracks", "Карьерные треки", "Цель и путь"),
    "classes": ("classes", "Классы", "Учитель и ученики"),
    "orgs": ("orgs", "Команда", "Пространство репетитора"),
    "library": ("library", "Библиотека", "Свои курсы и уроки"),
    "projects": ("projects", "Проекты", "Портфолио"),
    "practice": ("practice", "Тренажёр ЕГЭ", "Практика"),
    "errors": ("errors", "Тетрадь ошибок", "Повторение"),
    "playground": ("playground", "Песочница", "Python в браузере"),
    "notifications": ("notifications", "Уведомления", "События"),
}


def placeholder(request, key):
    nav, title, eyebrow = PLACEHOLDERS[key]
    return render(request, "core/soon.html", {
        "page_title": title, "page_eyebrow": eyebrow, "active_nav": nav,
        "title": title,
    })
