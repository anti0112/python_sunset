"""Попытки тренажёра ЕГЭ."""
from django.conf import settings
from django.db import models


class ExamAttempt(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    ege = models.IntegerField(default=0)
    task_key = models.CharField(max_length=80, blank=True, default="")
    source = models.CharField(max_length=40, blank=True, default="")
    session_id = models.CharField(max_length=80, blank=True, default="")
    answer = models.TextField(blank=True, default="")
    correct = models.BooleanField(default=False)
    seconds = models.IntegerField(default=0)
    hint_used = models.BooleanField(default=False)
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "exam_attempts"
        ordering = ["-id"]
        indexes = [models.Index(fields=["user", "created_at"], name="idx_exam_attempts_user")]
