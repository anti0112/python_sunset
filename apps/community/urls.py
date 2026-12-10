"""URL сообщества."""
from django.urls import path

from . import api, views

urlpatterns = [
    path("notifications/", views.notifications_page, name="notifications"),
    path("api/comments", api.comments, name="api_comments"),
    path("api/comments/<int:cid>/vote", api.comment_vote, name="api_comment_vote"),
    path("api/comments/<int:cid>/report", api.comment_report, name="api_comment_report"),
    path("api/notifications", api.notifications, name="api_notifications"),
    path("api/notifications/read", api.notifications_read, name="api_notifications_read"),
]
