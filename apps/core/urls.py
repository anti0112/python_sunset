"""URL ядра: AI-тьютор и админка."""
from django.urls import path

from . import admin_api, admin_views, ai_api

urlpatterns = [
    path("api/ai/explain", ai_api.explain, name="api_ai_explain"),
    path("api/ai/status", ai_api.status, name="api_ai_status"),
    # ------------------------------------------------------------ админка
    path("admin/", admin_views.index, name="admin_index"),
    path("admin/courses/", admin_views.courses, name="admin_courses"),
    path("admin/lessons/", admin_views.lessons, name="admin_lessons"),
    path("admin/constructor/", admin_views.constructor, name="admin_constructor"),
    path("admin/moderation/", admin_views.moderation, name="admin_moderation"),
    path("api/admin/stats", admin_api.stats, name="api_admin_stats"),
    path("api/admin/courses", admin_api.courses, name="api_admin_courses"),
    path("api/admin/courses/<int:cid>", admin_api.course_detail, name="api_admin_course"),
    path("api/admin/lessons", admin_api.lessons, name="api_admin_lessons"),
    path("api/admin/lessons/<int:lid>", admin_api.lesson_detail, name="api_admin_lesson"),
    path("api/admin/lessons/<int:lid>/duplicate", admin_api.lesson_duplicate, name="api_admin_lesson_duplicate"),
    path("api/admin/users", admin_api.users, name="api_admin_users"),
    path("api/admin/users/<int:uid>", admin_api.user_detail, name="api_admin_user"),
    path("api/admin/projects/submissions", admin_api.project_submissions, name="api_admin_submissions"),
    path("api/admin/projects/submissions/<int:sid>", admin_api.project_submission_detail, name="api_admin_submission"),
    path("api/admin/reports", admin_api.reports, name="api_admin_reports"),
    path("api/admin/reports/<int:rid>/moderate", admin_api.report_moderate, name="api_admin_moderate"),
    path("api/admin/classrooms", admin_api.classrooms, name="api_admin_classrooms"),
    path("api/admin/classrooms/<int:cid>", admin_api.classroom_detail, name="api_admin_classroom"),
    path("api/admin/export", admin_api.export_all, name="api_admin_export"),
    path("api/admin/import", admin_api.import_all, name="api_admin_import"),
    path("api/admin/reseed", admin_api.reseed, name="api_admin_reseed"),
]
