"""Служебные модели ядра: кеш AI и запросы к модели."""
from django.conf import settings
from django.db import models


class AiRequest(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, db_column="user_id"
    )
    kind = models.CharField(max_length=40, blank=True, default="")
    model = models.CharField(max_length=80, blank=True, default="")
    ok = models.BooleanField(default=True)
    cache_key = models.CharField(max_length=120, blank=True, default="")
    prompt_tokens = models.IntegerField(default=0)
    reply_tokens = models.IntegerField(default=0)
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "ai_requests"
        ordering = ["-id"]


class AiCache(models.Model):
    cache_key = models.CharField(max_length=120, primary_key=True)
    response = models.TextField()
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "ai_cache"
