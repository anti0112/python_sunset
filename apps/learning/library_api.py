"""JSON-эндпоинты редактора библиотеки (виджет, не публичный API)."""
import json
from functools import wraps

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from learning import library


def api_login_required(view):
    @wraps(view)
    def inner(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Требуется вход"}, status=401)
        return view(request, *args, **kwargs)

    return inner


def _body(request):
    try:
        return json.loads((request.body or b"{}").decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return {}


def _fail(message, status=400):
    return JsonResponse({"error": message}, status=status)


@api_login_required
@require_http_methods(["GET"])
def index(request):
    return JsonResponse(library.list_library(request.user))


@api_login_required
@require_http_methods(["POST"])
def course_create(request):
    data, err = library.create(request.user, _body(request))
    if err:
        return _fail(err)
    return JsonResponse(data)


@api_login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def course_detail(request, cid):
    if request.method == "GET":
        data, err = library.get_course(request.user, cid)
        if err:
            return _fail(err, 404 if err == "Курс не найден" else 403)
        return JsonResponse(data)
    if request.method == "DELETE":
        data, err = library.delete(request.user, cid)
        if err:
            return _fail(err, 404 if err == "Курс не найден" else 403)
        return JsonResponse(data)
    data, err = library.update(request.user, cid, _body(request))
    if err:
        return _fail(err, 404 if err == "Курс не найден" else 403)
    return JsonResponse(data)


@api_login_required
@require_http_methods(["POST"])
def course_duplicate(request, cid):
    data, err = library.duplicate(request.user, cid, _body(request))
    if err:
        return _fail(err, 404 if err == "Курс не найден" else 403)
    return JsonResponse(data)


@api_login_required
@require_http_methods(["POST"])
def lesson_create(request, cid):
    data, err = library.add_lesson(request.user, cid, _body(request))
    if err:
        return _fail(err, 404 if err == "Курс не найден" else 403)
    return JsonResponse(data)


@api_login_required
@require_http_methods(["PATCH", "DELETE"])
def lesson_detail(request, lid):
    if request.method == "DELETE":
        data, err = library.delete_lesson(request.user, lid)
    else:
        data, err = library.update_lesson(request.user, lid, _body(request))
    if err:
        return _fail(err, 404 if err == "Урок не найден" else 403)
    return JsonResponse(data)
