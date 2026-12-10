"""JSON-эндпоинты админки."""
from functools import wraps

from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from classrooms.services import admin_delete as classroom_delete
from classrooms.services import admin_list as classroom_list
from community.services import admin_reports, moderate
from core import admin_services
from core.api import api_error, json_body
from career.services import admin_submissions, review_submission


def admin_required(view):
    @wraps(view)
    def inner(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Требуется вход"}, status=401)
        if not request.user.is_admin:
            return JsonResponse({"error": "Только для администраторов"}, status=403)
        return view(request, *args, **kwargs)

    return inner


def _run(callback, *args):
    """Вызывает сервис и превращает доменные ошибки в JSON-ответы."""
    try:
        return JsonResponse(callback(*args))
    except LookupError as exc:
        return api_error(str(exc), 404)
    except ValueError as exc:
        return api_error(str(exc), 400)


def _run_result(callback, *args):
    """Сервисы старого формата возвращают пару (результат, ошибка)."""
    result, error = callback(*args)
    if error:
        return api_error(error, 400)
    return JsonResponse(result)


@admin_required
@require_GET
def stats(request):
    return JsonResponse(admin_services.dashboard(request.user))


@admin_required
@require_http_methods(["GET", "POST"])
def courses(request):
    if request.method == "POST":
        return _run(admin_services.course_create, request.user, json_body(request))
    return JsonResponse({"courses": admin_services.course_list(request.user)})


@admin_required
@require_http_methods(["PATCH", "DELETE"])
def course_detail(request, cid):
    if request.method == "DELETE":
        return _run(admin_services.course_delete, cid)
    return _run(admin_services.course_update, cid, json_body(request))


@admin_required
@require_http_methods(["GET", "POST"])
def lessons(request):
    if request.method == "POST":
        return _run(admin_services.lesson_create, json_body(request))
    course_id = request.GET.get("courseId")
    if course_id and not str(course_id).isdigit():
        return api_error("Неверный курс")
    return JsonResponse({"lessons": admin_services.lesson_list(course_id)})


@admin_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def lesson_detail(request, lid):
    if request.method == "GET":
        return _run(lambda: {"lesson": admin_services.lesson_get(lid)})
    if request.method == "DELETE":
        return _run(admin_services.lesson_delete, lid)
    return _run(admin_services.lesson_update, lid, json_body(request))


@admin_required
@require_POST
def lesson_duplicate(request, lid):
    return _run(admin_services.lesson_duplicate, lid)


@admin_required
@require_GET
def users(request):
    return JsonResponse({"users": admin_services.user_list()})


@admin_required
@require_http_methods(["PATCH"])
def user_detail(request, uid):
    return _run(admin_services.user_update, uid, json_body(request))


@admin_required
@require_GET
def project_submissions(request):
    return JsonResponse({"submissions": admin_submissions(request.GET.get("status") or None)})


@admin_required
@require_http_methods(["PATCH"])
def project_submission_detail(request, sid):
    data = json_body(request)
    return _run_result(
        review_submission, sid, data.get("status"), data.get("score"), data.get("feedback") or ""
    )


@admin_required
@require_GET
def reports(request):
    return JsonResponse({"reports": admin_reports()})


@admin_required
@require_POST
def report_moderate(request, rid):
    return _run_result(moderate, rid, json_body(request).get("action"))


@admin_required
@require_GET
def classrooms(request):
    return JsonResponse({"classrooms": classroom_list()})


@admin_required
@require_http_methods(["DELETE"])
def classroom_detail(request, cid):
    return _run_result(classroom_delete, cid)


@admin_required
@require_GET
def export_all(request):
    return JsonResponse(admin_services.export_all())


@admin_required
@require_POST
def import_all(request):
    return _run(admin_services.import_payload, json_body(request))


@admin_required
@require_POST
def reseed(request):
    return _run(admin_services.reseed)
