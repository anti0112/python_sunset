"""JSON-эндпоинты сообщества (виджет комментариев и уведомления)."""
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from community import services
from core.api import api_error, api_login_required, json_body


@require_http_methods(["GET", "POST"])
def comments(request):
    if request.method == "POST":
        if not request.user.is_authenticated:
            return api_error("Требуется вход", 401)
        data = json_body(request)
        result, err = services.add_comment(
            request.user.id, data.get("targetKind") or "", data.get("targetId") or "",
            data.get("body"), data.get("parentId"),
        )
        if err:
            return api_error(err)
        return JsonResponse({
            "comment": result,
            "comments": services.comments(
                request.user.id, data.get("targetKind") or "", data.get("targetId") or ""
            ),
        })
    kind = request.GET.get("targetKind") or ""
    target_id = request.GET.get("targetId") or ""
    if not kind or not target_id:
        return api_error("Не указан объект обсуждения")
    user_id = request.user.id if request.user.is_authenticated else None
    return JsonResponse({"comments": services.comments(user_id, kind, target_id)})


@api_login_required
@require_POST
def comment_vote(request, cid):
    result, err = services.vote(request.user.id, cid, json_body(request).get("value"))
    if err:
        return api_error(err, 404 if "не найден" in err else 400)
    return JsonResponse(result)


@api_login_required
@require_POST
def comment_report(request, cid):
    data = json_body(request)
    result, err = services.report(
        request.user.id, "comment", cid, data.get("reason", "")
    )
    if err:
        return api_error(err)
    return JsonResponse(result)


@api_login_required
@require_GET
def notifications(request):
    return JsonResponse(services.notifications(request.user.id, request.GET.get("limit") or 30))


@api_login_required
@require_POST
def notifications_read(request):
    data = json_body(request)
    return JsonResponse(services.mark_read(request.user.id, data.get("ids")))
