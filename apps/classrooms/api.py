"""JSON-эндпоинты классов (виджет)."""
import csv

from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from classrooms import services, teacher
from core.api import api_error, api_login_required, json_body


def _status_for(error):
    if error in ("Класс не найден", "Домашка не найдена", "Работа не найдена"):
        return 404
    if "доступ" in error or "только" in error or "Нельзя" in error:
        return 403
    return 400


@api_login_required
@require_http_methods(["GET", "POST"])
def index(request):
    if request.method == "POST":
        data = json_body(request)
        result, err = services.create(
            request.user, data.get("name"), data.get("subject", "python"),
            data.get("description", ""), data.get("orgId"),
        )
        if err:
            return api_error(err, _status_for(err))
        return JsonResponse(result)
    return JsonResponse(services.list_for(request.user))


@api_login_required
@require_POST
def join(request):
    result, err = services.join(request.user, json_body(request).get("code"))
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_GET
def options(request):
    return JsonResponse(services.options(request.user))


@api_login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def detail(request, cid):
    if request.method == "GET":
        result, err = services.get(request.user, cid)
    elif request.method == "DELETE":
        result, err = services.delete(request.user, cid)
    else:
        result, err = services.update(request.user, cid, json_body(request))
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_POST
def rotate_code(request, cid):
    result, err = services.rotate_code(request.user, cid)
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_POST
def leave(request, cid):
    result, err = services.leave(request.user, cid)
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_POST
def remove_member(request, cid, uid):
    result, err = services.remove_member(request.user, cid, uid)
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_POST
def add_assignment(request, cid):
    result, err = services.add_assignment(request.user, cid, json_body(request))
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_http_methods(["DELETE"])
def delete_assignment(request, cid, aid):
    result, err = services.delete_assignment(request.user, cid, aid)
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


# ---------------------------------------------------------------- домашки
@api_login_required
@require_http_methods(["GET", "POST"])
def homework_index(request):
    if request.method == "POST":
        result, err = services.homework_create(request.user, json_body(request))
    else:
        return JsonResponse(services.homework_list(request.user))
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def homework_detail(request, hid):
    if request.method == "GET":
        result, err = services.homework_get(request.user, hid)
    elif request.method == "DELETE":
        result, err = services.homework_delete(request.user, hid)
    else:
        result, err = services.homework_update(request.user, hid, json_body(request))
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_POST
def homework_submit(request, hid):
    result, err = services.homework_submit(request.user, hid, json_body(request))
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


@api_login_required
@require_POST
def homework_review(request, hid, sid):
    result, err = services.homework_review(request.user, hid, sid, json_body(request))
    if err:
        return api_error(err, _status_for(err))
    return JsonResponse(result)


# ---------------------------------------------------------------- кабинет учителя
@api_login_required
@require_GET
def teacher_overview(request):
    return JsonResponse(teacher.overview(request.user))


@api_login_required
@require_GET
def teacher_export(request):
    kind = "topics" if request.GET.get("kind") == "topics" else "students"
    filename, rows = teacher.csv_report(request.user, kind)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("\ufeff")
    writer = csv.writer(response, delimiter=";")
    for row in rows:
        writer.writerow(row)
    return response
