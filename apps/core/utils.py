"""Общие утилиты: время в формате старой базы и JSON-помощники."""
import json
from datetime import date, datetime


def now_iso():
    return datetime.utcnow().isoformat(timespec="seconds")


def today_iso():
    return date.today().isoformat()


def jload(value, default):
    try:
        data = json.loads(value) if value else default
        return default if data is None else data
    except Exception:
        return default


def jdump(value):
    return json.dumps(value, ensure_ascii=False)
