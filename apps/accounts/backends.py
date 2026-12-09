"""Аутентификация по паролям старой базы (pbkdf2 + salt)."""
import hashlib
import hmac

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import BaseBackend


class LegacyPasswordBackend(BaseBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()
        nick = username or kwargs.get("nick") or kwargs.get(User.USERNAME_FIELD)
        if not nick or password is None:
            return None
        try:
            user = User.objects.get(nick__iexact=nick)
        except User.DoesNotExist:
            return None
        if not user.legacy_hash or not user.legacy_salt:
            return None
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), user.legacy_salt.encode("ascii"), 120_000
        ).hex()
        if not hmac.compare_digest(digest, user.legacy_hash):
            return None
        # Первый вход после миграции — переводим на штатный хеш Django.
        user.set_password(password)
        user.legacy_hash = ""
        user.legacy_salt = ""
        user.save(update_fields=["password", "legacy_hash", "legacy_salt"])
        return user

    def get_user(self, user_id):
        User = get_user_model()
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
