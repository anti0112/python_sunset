"""Комментарии, голоса, жалобы и уведомления."""
from django.conf import settings
from django.db import models


class Comment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    target_kind = models.CharField(max_length=40)
    target_id = models.CharField(max_length=80)
    parent_id = models.IntegerField(null=True, blank=True)
    body = models.TextField()
    hidden = models.BooleanField(default=False)
    score = models.IntegerField(default=0)
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "comments"
        ordering = ["-id"]
        indexes = [models.Index(fields=["target_kind", "target_id", "created_at"], name="idx_comments_target")]


class CommentVote(models.Model):
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, db_column="comment_id")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    value = models.IntegerField(default=1)

    class Meta:
        db_table = "comment_votes"
        constraints = [models.UniqueConstraint(fields=["comment", "user"], name="uniq_comment_vote")]


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    kind = models.CharField(max_length=40, blank=True, default="")
    title = models.CharField(max_length=200, blank=True, default="")
    body = models.TextField(blank=True, default="")
    link = models.CharField(max_length=200, blank=True, default="")
    read = models.BooleanField(default=False)
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "notifications"
        ordering = ["-id"]
        indexes = [models.Index(fields=["user", "read", "created_at"], name="idx_notifications_user")]


class Report(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    target_kind = models.CharField(max_length=40, blank=True, default="")
    target_id = models.CharField(max_length=80, blank=True, default="")
    reason = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, default="open")
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "reports"
        ordering = ["-id"]
