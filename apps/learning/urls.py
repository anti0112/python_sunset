"""URL обучения."""
from django.urls import path

from . import api, library_api, playground_api, views

urlpatterns = [
    path("library/", views.library_page, name="library"),
    path("playground/", views.playground_page, name="playground"),
    path("courses/", views.courses, name="courses"),
    path("courses/<int:pk>/", views.course_detail, name="course"),
    path("lessons/<int:pk>/", views.lesson_detail, name="lesson"),
    path("lessons/<int:pk>/teach/", views.lesson_teach, name="lesson_teach"),
    path("api/courses", views.api_courses, name="api_courses"),
    path("api/lessons/<int:pk>/check", api.CheckView.as_view(), name="api_lesson_check"),
    path("api/lessons/<int:pk>/blitz", api.BlitzView.as_view(), name="api_lesson_blitz"),
    path("api/lessons/<int:pk>/run", api.RunView.as_view(), name="api_lesson_run"),
    path("api/lessons/<int:pk>/hint", api.HintView.as_view(), name="api_lesson_hint"),
    path("api/lessons/<int:pk>/draft", api.DraftView.as_view(), name="api_lesson_draft"),
    path("api/lessons/<int:pk>/complete", api.CompleteView.as_view(), name="api_lesson_complete"),
    path("api/run", api.PlaygroundRunView.as_view(), name="api_run"),
    path("api/library", library_api.index, name="api_library"),
    path("api/library/courses", library_api.course_create, name="api_library_course_create"),
    path("api/library/courses/<int:cid>", library_api.course_detail, name="api_library_course"),
    path("api/library/courses/<int:cid>/duplicate", library_api.course_duplicate, name="api_library_course_duplicate"),
    path("api/library/courses/<int:cid>/lessons", library_api.lesson_create, name="api_library_lesson_create"),
    path("api/library/lessons/<int:lid>", library_api.lesson_detail, name="api_library_lesson"),
    path("api/examples", playground_api.examples, name="api_examples"),
    path("api/snippets", playground_api.snippets, name="api_snippets"),
    path("api/snippets/<int:sid>", playground_api.snippet_detail, name="api_snippet"),
]
