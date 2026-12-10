"""Страница организаций."""
from django.shortcuts import render
from django.views.decorators.http import require_GET


@require_GET
def orgs_page(request):
    return render(request, "organizations/orgs.html", {
        "page_title": "Команда", "page_eyebrow": "Команда репетитора",
        "active_nav": "orgs",
    })
