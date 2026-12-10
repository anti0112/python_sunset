"""JSON-эндпоинты тарифов и подписок."""
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from billing import services
from core.api import api_error, api_login_required, json_body


def _status_for(error):
    if "не найдена" in error:
        return 404
    if "доступ" in error or "владелец" in error:
        return 403
    return 400


@api_login_required
@require_GET
def index(request):
    result, err = services.overview(request.user, request.GET.get("org"))
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_POST
def change(request):
    data = json_body(request)
    result, err = services.change_plan(
        request.user, data.get("orgId") or data.get("org"), data.get("plan")
    )
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)
