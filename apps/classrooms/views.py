"""Страницы классов и домашних заданий."""
from django.shortcuts import render
from django.views.decorators.http import require_GET


@require_GET
def classes_page(request):
    return render(request, "classrooms/classes.html", {
        "page_title": "Классы", "page_eyebrow": "Класс учителя",
        "active_nav": "classes",
    })


@require_GET
def homework_page(request):
    return render(request, "classrooms/homework.html", {
        "page_title": "Домашки", "page_eyebrow": "Домашние задания",
        "active_nav": "homework",
    })


@require_GET
def teacher_page(request):
    return render(request, "classrooms/teacher.html", {
        "page_title": "Кабинет учителя", "page_eyebrow": "Аналитика классов",
        "active_nav": "teacher",
    })
