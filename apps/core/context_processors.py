"""Контекст для всех шаблонов: пользователь и его HUD."""
from accounts.services import public_user


def pq(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {"pq_user": None, "pq_profile": None}
    return {"pq_user": user, "pq_profile": public_user(user, extra=False)}
