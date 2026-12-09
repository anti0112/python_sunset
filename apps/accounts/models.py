"""Пользователи Python Quest и перенос старых сессий.

Пароли из старой базы хранятся в legacy_hash/legacy_salt и проверяются
кастомным backend'ом. При первом успешном входе пароль перехешируется
штатным Django-хешером.
"""
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

from core.utils import now_iso


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create(self, nick, password, **extra):
        if not nick:
            raise ValueError("Ник обязателен")
        user = self.model(nick=nick, **extra)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, nick, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create(nick, password, **extra)

    def create_superuser(self, nick, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("is_admin_legacy", True)
        return self._create(nick, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    nick = models.CharField("ник", max_length=40, unique=True)
    avatar = models.CharField(max_length=8, default="🧙")
    hero_class = models.CharField(max_length=40, default="Питонист")
    is_guest = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    is_admin_legacy = models.BooleanField("админ старой базы", default=False)

    xp = models.IntegerField(default=0)
    gold = models.IntegerField(default=300)
    gems = models.IntegerField(default=5)
    hp = models.IntegerField(default=100)
    mp = models.IntegerField(default=60)
    streak = models.IntegerField(default=0)
    last_active = models.CharField(max_length=40, blank=True, null=True)
    created_at = models.CharField(max_length=40, blank=True, default="")

    counters = models.JSONField(default=dict, blank=True)
    boosters = models.JSONField(default=dict, blank=True)
    equipped = models.JSONField(default=dict, blank=True)
    pet_xp = models.JSONField(default=dict, blank=True)

    legacy_hash = models.CharField(max_length=128, blank=True, default="")
    legacy_salt = models.CharField(max_length=64, blank=True, default="")

    is_active = models.BooleanField(default=True)

    USERNAME_FIELD = "nick"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        db_table = "users"
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    def __str__(self):
        return self.nick

    @property
    def is_admin(self):
        return bool(self.is_staff or self.is_admin_legacy)

    def save(self, *args, **kwargs):
        if not self.created_at:
            self.created_at = now_iso()
        super().save(*args, **kwargs)


class LegacySession(models.Model):
    """Сессии старого сервера — только для истории и отладки."""

    token = models.CharField(max_length=128, primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="legacy_sessions")
    created_at = models.CharField(max_length=40, blank=True, default="")
    expires_at = models.FloatField(default=0)

    class Meta:
        db_table = "sessions"

    def __str__(self):
        return self.token[:8]
