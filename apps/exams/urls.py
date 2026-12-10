"""URL тренажёра ЕГЭ."""
from django.urls import path

from . import views

urlpatterns = [
    path("practice/", views.practice, name="practice"),
    path("practice/start/", views.start, name="practice_start"),
    path("practice/answer/", views.answer, name="practice_answer"),
    path("practice/next/", views.next_task, name="practice_next"),
    path("practice/finish/", views.finish, name="practice_finish"),
    path("errors/", views.errors, name="errors"),
]
