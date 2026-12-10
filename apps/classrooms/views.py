"""Страница классов."""
from django.shortcuts import render
from django.views.decorators.http import require_GET


@require_GET
def classes_page(request):
    return render(request, "classrooms/classes.html", {
        "page_title": "Классы", "page_eyebrow": "Класс учителя",
        "active_nav": "classes",
    })
