"""Страница уведомлений."""
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET


@require_GET
def notifications_page(request):
    if not request.user.is_authenticated:
        return redirect(f"/login/?next={request.path}")
    return render(request, "community/notifications.html", {
        "page_title": "Уведомления", "page_eyebrow": "События",
        "active_nav": "notifications",
    })
