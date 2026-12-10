"""URL классов."""
from django.urls import path

from . import api, views

urlpatterns = [
    path("classes/", views.classes_page, name="classes"),
    path("homework/", views.homework_page, name="homework"),
    path("teacher/", views.teacher_page, name="teacher"),
    path("api/teacher", api.teacher_overview, name="api_teacher"),
    path("api/teacher/export.csv", api.teacher_export, name="api_teacher_export"),
    path("api/classrooms", api.index, name="api_classrooms"),
    path("api/classrooms/options", api.options, name="api_classrooms_options"),
    path("api/classrooms/join", api.join, name="api_classrooms_join"),
    path("api/classrooms/<int:cid>", api.detail, name="api_classroom"),
    path("api/classrooms/<int:cid>/rotate-code", api.rotate_code, name="api_classroom_rotate"),
    path("api/classrooms/<int:cid>/leave", api.leave, name="api_classroom_leave"),
    path("api/classrooms/<int:cid>/members/<int:uid>/remove", api.remove_member, name="api_classroom_remove_member"),
    path("api/classrooms/<int:cid>/assignments", api.add_assignment, name="api_classroom_assignment_add"),
    path("api/classrooms/<int:cid>/assignments/<int:aid>", api.delete_assignment, name="api_classroom_assignment"),
    path("api/homework", api.homework_index, name="api_homework"),
    path("api/homework/<int:hid>", api.homework_detail, name="api_homework_detail"),
    path("api/homework/<int:hid>/submit", api.homework_submit, name="api_homework_submit"),
    path("api/homework/<int:hid>/submissions/<int:sid>/review", api.homework_review, name="api_homework_review"),
]
