"""URL обучения."""
from django.urls import path

from . import api, views

urlpatterns = [
    path("courses/", views.courses, name="courses"),
    path("courses/<int:pk>/", views.course_detail, name="course"),
    path("lessons/<int:pk>/", views.lesson_detail, name="lesson"),
    path("api/courses", views.api_courses, name="api_courses"),
    path("api/lessons/<int:pk>/check", api.CheckView.as_view(), name="api_lesson_check"),
    path("api/lessons/<int:pk>/blitz", api.BlitzView.as_view(), name="api_lesson_blitz"),
    path("api/lessons/<int:pk>/run", api.RunView.as_view(), name="api_lesson_run"),
    path("api/lessons/<int:pk>/hint", api.HintView.as_view(), name="api_lesson_hint"),
    path("api/lessons/<int:pk>/draft", api.DraftView.as_view(), name="api_lesson_draft"),
    path("api/lessons/<int:pk>/complete", api.CompleteView.as_view(), name="api_lesson_complete"),
    path("api/run", api.PlaygroundRunView.as_view(), name="api_run"),
]
