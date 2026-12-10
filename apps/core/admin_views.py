"""Страницы админки Python Quest."""
from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect, render


def admin_page(view):
    @wraps(view)
    def inner(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"/login/?next={request.path}")
        if not request.user.is_admin:
            messages.error(request, "Эта страница только для администраторов.")
            return redirect("dashboard")
        return view(request, *args, **kwargs)

    return inner


def _ctx(active, title):
    return {"active_admin": active, "page_title": title, "page_eyebrow": "Админка"}


@admin_page
def index(request):
    return render(request, "admin_panel/index.html", _ctx("index", "Обзор"))


@admin_page
def courses(request):
    return render(request, "admin_panel/courses.html", _ctx("courses", "Курсы"))


@admin_page
def lessons(request):
    return render(request, "admin_panel/lessons.html", _ctx("lessons", "Уроки"))


@admin_page
def constructor(request):
    return render(request, "admin_panel/constructor.html", _ctx("constructor", "Конструктор"))


@admin_page
def moderation(request):
    return render(request, "admin_panel/moderation.html", _ctx("moderation", "Модерация"))
