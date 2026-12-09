"""JSON-виджеты урока: квизы, запуск кода, подсказки, черновики."""
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.services import public_user
from core import runner
from learning.access import can_view_course
from learning.models import Lesson
from learning.services import (
    check_blitz_item,
    check_quiz,
    find_block,
    lesson_blocks,
    progress_dict,
    run_practice,
    save_draft,
    try_complete,
    use_hint,
)


def _lesson(user, pk):
    lesson = get_object_or_404(Lesson.objects.select_related("course"), pk=pk)
    if not can_view_course(user, lesson.course):
        raise NotFound("Урок недоступен")
    return lesson


def _block(lesson, block_id):
    block = find_block(lesson_blocks(lesson), block_id)
    if not block:
        raise NotFound("Блок не найден")
    return block


class CheckView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        lesson = _lesson(request.user, pk)
        block_id = request.data.get("blockId")
        block = _block(lesson, block_id)
        if not str(block["type"]).startswith("quiz_"):
            raise ValidationError("Этот блок проверяется запуском кода")
        data = check_quiz(
            request.user, lesson, block, request.data.get("answer"),
            seconds=int(request.data.get("seconds") or 0),
        )
        data["user"] = public_user(request.user)
        return Response(data)


class BlitzView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        lesson = _lesson(request.user, pk)
        block = _block(lesson, request.data.get("blockId"))
        if block["type"] != "quiz_blitz":
            raise NotFound("Блиц не найден")
        try:
            correct = check_blitz_item(lesson, block, request.data.get("index"), request.data.get("value"))
        except (TypeError, ValueError):
            raise ValidationError("Неверный номер утверждения")
        return Response({"correct": correct})


class RunView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        lesson = _lesson(request.user, pk)
        block = _block(lesson, request.data.get("blockId"))
        if block["type"] not in ("monster", "canvas", "maze"):
            raise ValidationError("Этот блок не практика")
        data = run_practice(
            request.user, lesson, block,
            request.data.get("code", ""), request.data.get("stdin", ""),
        )
        data["user"] = public_user(request.user)
        return Response(data)


class HintView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        lesson = _lesson(request.user, pk)
        block = _block(lesson, request.data.get("blockId"))
        try:
            data = use_hint(request.user, lesson, block)
        except ValueError as exc:
            raise ValidationError(str(exc))
        data["user"] = public_user(request.user)
        return Response(data)


class DraftView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        lesson = _lesson(request.user, pk)
        save_draft(
            request.user, lesson,
            request.data.get("blockId", ""), request.data.get("code", ""),
        )
        return Response({"ok": True})


class CompleteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        lesson = _lesson(request.user, pk)
        data, error = try_complete(request.user, lesson)
        if error:
            raise ValidationError(error)
        data["user"] = public_user(request.user)
        data["progress"] = progress_dict(request.user, lesson)
        nxt = lesson.course.lessons.filter(
            published=True, order_idx__gt=lesson.order_idx
        ).order_by("order_idx", "id").first()
        data["nextId"] = nxt.id if nxt else None
        return Response(data)


class PlaygroundRunView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from accounts.services import bump, check_achievements, grant

        result = runner.run_safe(request.data.get("code", ""), stdin=request.data.get("stdin", ""))
        bump(request.user, "runs", 1)
        rewards = {"xp": 0, "gold": 0}
        if result.get("ok"):
            rewards = grant(request.user, xp=2)
        check_achievements(request.user)
        return Response({"result": result, "rewards": rewards, "user": public_user(request.user)})
