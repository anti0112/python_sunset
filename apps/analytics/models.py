"""Активность, повторение и аналитика."""
from django.conf import settings
from django.db import models


class Activity(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    day = models.CharField(max_length=20)
    xp = models.IntegerField(default=0)
    tasks = models.IntegerField(default=0)
    minutes = models.IntegerField(default=0)
    lessons = models.IntegerField(default=0)

    class Meta:
        db_table = "activity"
        constraints = [models.UniqueConstraint(fields=["user", "day"], name="uniq_activity")]


class ReviewItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    item_key = models.CharField(max_length=120)
    ege = models.IntegerField(default=0)
    topic = models.CharField(max_length=120, blank=True, default="")
    source = models.CharField(max_length=40, blank=True, default="")
    task_json = models.JSONField(default=dict, blank=True)
    interval_days = models.IntegerField(default=1)
    ease = models.FloatField(default=2.5)
    reps = models.IntegerField(default=0)
    lapses = models.IntegerField(default=0)
    due_at = models.CharField(max_length=40, blank=True, default="")
    last_result = models.BooleanField(null=True, blank=True)
    created_at = models.CharField(max_length=40, blank=True, default="")
    updated_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "review_items"
        constraints = [models.UniqueConstraint(fields=["user", "item_key"], name="uniq_review_item")]
        indexes = [models.Index(fields=["user", "due_at"], name="idx_review_due")]
