"""Треки и проекты."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from accounts.services import public_user
from career import services
from career.models import Project, Track


@require_GET
def tracks(request):
    return render(request, "career/tracks.html", {
        "tracks": services.list_tracks(request.user if request.user.is_authenticated else None),
        "page_title": "Карьерные треки", "page_eyebrow": "Цель и путь",
        "active_nav": "tracks",
    })


@require_GET
def track_detail(request, slug):
    data = services.get_track(slug, request.user if request.user.is_authenticated else None)
    if data is None:
        return render(request, "career/track_missing.html", {
            "page_title": "Трек не найден", "page_eyebrow": "Треки",
            "active_nav": "tracks",
        }, status=404)
    return render(request, "career/track.html", {
        **data, "page_title": data["track"].title, "page_eyebrow": "Карьерный трек",
        "active_nav": "tracks",
    })


@login_required
@require_POST
def enroll(request, slug):
    try:
        services.enroll(request.user, slug, request.POST.get("deadline") or None)
        messages.success(request, "Трек добавлен в план. Двигайся по шагам.")
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect("track", slug=slug)


@require_GET
def projects(request):
    data = services.list_projects(request.user if request.user.is_authenticated else None)
    return render(request, "career/projects.html", {
        "projects": data, "page_title": "Проекты", "page_eyebrow": "Портфолио",
        "active_nav": "projects",
    })


@require_GET
def project_detail(request, slug):
    data = services.get_project(slug, request.user if request.user.is_authenticated else None)
    if data is None:
        return render(request, "career/track_missing.html", {
            "page_title": "Проект не найден", "page_eyebrow": "Проекты",
            "active_nav": "projects",
        }, status=404)
    return render(request, "career/project.html", {
        **data, "page_title": data["project"].title, "page_eyebrow": "Проект",
        "active_nav": "projects",
    })


@login_required
@require_POST
def project_submit(request, slug):
    try:
        result = services.submit_project(
            request.user, slug, request.POST.get("code", ""), request.POST.get("repo_url", "")
        )
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect("project", slug=slug)
    if result["passed"]:
        if result["rewards"]["xp"]:
            messages.success(
                request,
                f"Проект принят! +{result['rewards']['xp']} XP, +{result['rewards']['gold']} золота",
            )
        else:
            messages.success(request, "Проект принят. Тесты пройдены.")
    else:
        messages.error(request, "Тесты не пройдены — смотри отчёт ниже.")
    return render(request, "career/project.html", {
        **services.get_project(slug, request.user),
        "submit_result": result,
        "page_title": Project.objects.get(slug=slug).title,
        "page_eyebrow": "Проект", "active_nav": "projects",
    })


@require_GET
def portfolio(request, pk=None):
    from django.contrib.auth import get_user_model

    User = get_user_model()
    target = get_object_or_404(User, pk=pk) if pk else request.user
    if not target.is_authenticated:
        return redirect("login")
    return render(request, "career/portfolio.html", {
        "target": target, "profile": public_user(target, extra=False),
        "projects": services.portfolio(target),
        "submissions": services.my_submissions(target) if request.user == target else [],
        "page_title": "Портфолио", "page_eyebrow": "Проекты", "active_nav": "projects",
    })
