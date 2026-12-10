"""JSON-эндпоинт AI-тьютора."""
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from core import ai
from core.api import api_error, api_login_required, json_body
from learning.models import Lesson
from learning.services import find_block, lesson_blocks


@api_login_required
@require_POST
def explain(request):
    data = json_body(request)
    task = None
    if data.get("lessonId") and data.get("blockId"):
        try:
            lesson = Lesson.objects.get(id=int(data["lessonId"]))
        except (Lesson.DoesNotExist, TypeError, ValueError):
            return api_error("Урок не найден", 404)
        block = find_block(lesson_blocks(lesson), data["blockId"])
        if not block:
            return api_error("Задание урока не найдено", 404)
        block_data = block.get("data") or {}
        task = {
            "prompt": block_data.get("question") or block_data.get("task") or "Задание урока",
            "answer": block_data.get("answer") if block_data.get("answer") is not None else block_data.get("correctIdx"),
            "explanation": block_data.get("hint") or block_data.get("successMsg") or "",
            "topic": lesson.title,
            "answer_kind": "str",
        }
    if not task:
        return api_error("Не передано задание для объяснения")
    return JsonResponse(ai.explain_error(request.user.id, task, data.get("answer") or ""))


@api_login_required
@require_POST
def status(request):
    data = ai.config()
    used = ai.usage(request.user.id)
    return JsonResponse({
        "enabled": data["enabled"], "model": data["model"] if data["enabled"] else "",
        "used": used["used"], "limit": used["limit"],
    })
