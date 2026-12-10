"""JSON-эндпоинты песочницы: примеры и сниппеты."""
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_http_methods

from core.api import api_error, api_login_required, json_body
from core.utils import now_iso
from gamification.models import Snippet
from learning.playground_examples import EXAMPLES


@require_GET
def examples(request):
    return JsonResponse({"examples": [{"title": t, "code": code} for t, code in EXAMPLES]})


@api_login_required
@require_http_methods(["GET", "POST"])
def snippets(request):
    if request.method == "POST":
        data = json_body(request)
        title = str(data.get("title") or "Без названия")[:60]
        code = str(data.get("code") or "")[:20000]
        if not code.strip():
            return api_error("Сначала напиши код")
        row = Snippet.objects.create(
            user=request.user, title=title, code=code, created_at=now_iso()
        )
        return JsonResponse({"id": row.id})
    rows = Snippet.objects.filter(user=request.user).order_by("-id")[:50]
    return JsonResponse({"snippets": [
        {"id": row.id, "title": row.title, "code": row.code, "created_at": row.created_at}
        for row in rows
    ]})


@api_login_required
@require_http_methods(["DELETE"])
def snippet_detail(request, sid):
    Snippet.objects.filter(id=sid, user=request.user).delete()
    return JsonResponse({"ok": True})
