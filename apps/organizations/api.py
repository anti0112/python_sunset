"""JSON-эндпоинты организаций (виджет)."""
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from core.api import api_error, api_login_required, json_body
from organizations import services


def _status_for(error):
    if error == "Организация не найдена":
        return 404
    if "доступ" in error or "только" in error or "Нельзя" in error:
        return 403
    return 400


@api_login_required
@require_http_methods(["GET", "POST"])
def index(request):
    if request.method == "POST":
        data = json_body(request)
        result, err = services.create(request.user, data.get("name"), data.get("plan", "pilot"))
        if err:
            return api_error(err, _status_for(err))
        return JsonResponse(result)
    return JsonResponse(services.list_for(request.user))


@api_login_required
@require_GET
def options(request):
    return JsonResponse(services.options())


@api_login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def detail(request, oid):
    if request.method == "GET":
        result, err = services.get(request.user, oid)
    elif request.method == "DELETE":
        result, err = services.delete(request.user, oid)
    else:
        result, err = services.update(request.user, oid, json_body(request))
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_POST
def add_member(request, oid):
    data = json_body(request)
    result, err = services.add_member(
        request.user, oid, data.get("nick"), data.get("role", "teacher")
    )
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_http_methods(["PATCH"])
def update_member(request, oid, uid):
    result, err = services.update_member(
        request.user, oid, uid, json_body(request).get("role")
    )
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_POST
def remove_member(request, oid, uid):
    result, err = services.remove_member(request.user, oid, uid)
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_POST
def transfer_class(request, oid, cid):
    result, err = services.transfer_class(
        request.user, oid, cid, json_body(request).get("ownerId")
    )
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_POST
def archive(request, oid):
    result, err = services.archive(request.user, oid)
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_POST
def restore(request, oid):
    result, err = services.restore(request.user, oid)
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)
