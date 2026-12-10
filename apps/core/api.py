"""Общие помощники JSON-виджетов."""
import json
from functools import wraps

from django.http import JsonResponse


def api_login_required(view):
    @wraps(view)
    def inner(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Требуется вход"}, status=401)
        return view(request, *args, **kwargs)

    return inner


def json_body(request):
    try:
        return json.loads((request.body or b"{}").decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return {}


def api_error(message, status=400):
    return JsonResponse({"error": message}, status=status)
