#!/usr/bin/env python
"""Django-обёртка для Python Quest."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "python_quest.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Django не установлен. Установи зависимости из requirements.txt."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
