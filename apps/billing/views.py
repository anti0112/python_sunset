"""Страница тарифов."""
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.views.decorators.http import require_GET


@login_required
@require_GET
def tariffs_page(request):
    return render(request, "billing/tariffs.html", {
        "page_title": "Тарифы",
        "page_eyebrow": "Тарифы и подписка",
        "active_nav": "tariffs",
    })
