# Python Quest (Django)

Учебная платформа по Python: курсы и уроки, тренажёр ЕГЭ, геймификация,
классы и организации, домашки с проверкой, кабинет учителя с аналитикой и
CSV-отчётами, режим урока для занятий с классом, тарифы и подписки, библиотека
преподавателя, проекты, песочница и админка.

Проект полностью переведён на Django 5. Старый кастомный сервер (`server/`) и
статический сайт (`public/`) удалены после переключения; при необходимости их
можно восстановить из истории git.

## Быстрый старт

```powershell
C:\python3-12\python.exe -m pip install -r requirements.txt
C:\python3-12\python.exe manage.py migrate
# перенести данные старой базы (сохраняет id)
C:\python3-12\python.exe manage.py migrate_legacy_sqlite
# идемпотентно добавить/обновить контент курсов
C:\python3-12\python.exe manage.py seed_content
C:\python3-12\python.exe manage.py runserver 127.0.0.1:8001
```

База по умолчанию — `data/django.db`. Путь можно переопределить переменной
`PQ_DJANGO_DB`. Старая база для импорта — `data/quest.db` (параметр
`--source`).

Демо-доступы после `seed_content`:

- ученик — `demo` / `demo123`
- админ — `admin` / `admin123`

## Проверки

```powershell
C:\python3-12\python.exe manage.py check
C:\python3-12\python.exe manage.py makemigrations --check --dry-run
C:\python3-12\python.exe manage.py test
```

Полный прогон — 38 тестов: страницы, права, LMS, аналитика учителя, режим
урока, биллинг, организации, сообщество, песочница и админка.

## Структура

- `python_quest/` — настройки и корневые URL.
- `apps/` — Django-приложения: `accounts`, `learning`, `gamification`, `exams`,
  `analytics`, `career`, `community`, `classrooms`, `organizations`, `billing`,
  `core`.
- `templates/` — Django-шаблоны страниц и оболочек.
- `static/` — CSS/JS (Sunset Pop, оболочка V2).
- `docs/DJANGO_MIGRATION.md` — план и журнал миграции.
- `data/` — runtime-база (в git не попадает).

## Продакшен

```powershell
$env:DJANGO_DEBUG = "0"
$env:DJANGO_SECRET_KEY = "<секрет>"
$env:DJANGO_ALLOWED_HOSTS = "example.com"
C:\python3-12\python.exe manage.py collectstatic --no-input
C:\python3-12\python.exe manage.py runserver 0.0.0.0:8000
```

Точка входа WSGI — `python_quest.wsgi:application`, её можно запустить любым
продакшен-сервером (waitress/gunicorn), установленным отдельно. Статику отдаёт
WhiteNoise, отдельный nginx не обязателен.
