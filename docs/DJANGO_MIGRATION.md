# План миграции Python Quest на Django

Документ фиксирует цель, целевую архитектуру, этапы, риски и критерии готовности.
Это план полного переписывания сайта и всех составляющих на Django 5.

## Принятые решения

- **Всё переписываем на Django**: backend, шаблоны, формы, URL, модели, тесты.
- **Данные переносим** из существующей `data/quest.db` с сохранением `id`.
- **Совместимость `/api/*` не нужна**: страницы — Django-вью и формы с redirect.
- **Зависимости**: Django, Django REST Framework, WhiteNoise.
- DRF используем только для интерактивных JS-виджетов (проверка квизов, запуск
  кода, тренажёр, сцены), а не как отдельный публичный API-слой.


## 1. Что переносим

Сейчас проект — кастомный HTTP-сервер на стандартной библиотеке Python.

| Слой | Сейчас | Объём |
|---|---|---|
| HTTP/API | `server/app.py`, regex-роутинг | 112 эндпоинтов |
| Бизнес-логика | 18 модулей в `server/` | ~6 000 строк |
| Данные | Сырой SQLite, `SCHEMA` в `server/db.py` | 37 таблиц |
| Контент | Python-модули `content/course_*.py`, `catalog.py`, `tracks_content.py`, `projects_content.py`, `exam_bank.json` | 10 курсов, 41 урок, 191 квиз, 41 практика, 3 трека, 3 проекта |
| Frontend | 17 HTML + 25 JS + 5 CSS в `public/` | ванильный JS, Sunset Pop / V2 |
| Тесты | 8 скриптов в `tests/` | модульные + HTTP smoke |

Цель — полностью перевести backend на Django, данные — на Django-модели и миграции,
frontend — на Django-шаблоны, сохранив текущее поведение и дизайн.

## 2. Целевая архитектура

- **Python 3.12, Django 5.x, SQLite** (Django 5.0.6 уже установлен).
- Новый пакет `python_quest/` (project): `settings/`, `urls.py`, `wsgi.py`, `asgi.py`.
- Приложения:
  - `accounts` — пользователь (`AUTH_USER_MODEL`), Django-сессии, гости, профиль.
  - `learning` — курсы, уроки, блоки, прогресс, попытки, библиотека преподавателя.
  - `gamification` — товары, инвентарь, достижения, квесты, дейлики, рейд, навыки.
  - `exams` — банк ЕГЭ, сессии, режимы, проверка ответов.
  - `analytics` — активность, тетрадь ошибок, повторение, обзор аналитики.
  - `career` — треки, проекты, зачисления, сдачи.
  - `community` — комментарии, голоса, жалобы, уведомления.
  - `classrooms` — классы, участники, задания.
  - `organizations` — организации, роли, приглашения, лимиты.
  - `core` — health, запуск кода, AI-объяснения, админ-инструменты, импорт/экспорт.
- **API `/api/*` не сохраняем.** Страницы и действия — обычные Django-вью,
  формы и redirect. JSON-эндпоинты остаются только там, где без них нельзя
  (проверка ответа квиза, запуск кода, таймеры, подгрузка данных в виджетах).
- **DRF** — для этих небольших JSON-эндпоинтов: сериализаторы, `APIView`,
  единая обработка ошибок. Публичного REST-каталога не делаем.
- **Frontend**: полностью Django-шаблоны с наследованием `base.html`, серверный
  рендер списков и карточек, Django-формы для создания/редактирования, redirect
  после POST. Остаются только JS-виджеты игрового слоя (квизы, запуск кода,
  сцены, тренажёр).
- **Статика**: `collectstatic` + WhiteNoise в продакшене; в dev — `runserver`.


## 3. Данные и модели

### 3.1 Пользователь
- Свой `AUTH_USER_MODEL` (`accounts.User`) с полями: `nick` (уникальный),
  `avatar`, `hero_class`, `is_guest`, `xp`, `gold`, `gems`, `hp`, `mp`, `streak`,
  `last_active`, `counters`, `boosters`, `equipped`, `pet_xp`.
- Пароли — штатный Django-хешер; старые pbkdf2-хеши импортируются и помечаются
  как «требуют сброса/непрозрачны», либо переносятся проверкой в кастомном
  backend на время.
- Сессии: Django session для шаблонов + token-таблица для API-совместимости.

### 3.2 Основные таблицы → модели
`users`, `sessions`, `courses`, `lessons`, `progress`, `attempts`, `products`,
`inventory`, `achievements`, `user_achievements`, `quests`, `user_quests`,
`dailies`, `raid`, `raid_hits`, `activity`, `review_items`, `exam_attempts`,
`tracks`, `track_items`, `track_enrollments`, `projects`, `project_submissions`,
`comments`, `comment_votes`, `reports`, `notifications`, `classrooms`,
`classroom_members`, `classroom_assignments`, `organizations`, `org_members`,
`ai_cache`, `ai_requests`, `snippets`.
- JSON-поля (`blocks`, `counters`, `boosters`, `equipped`, `pet_xp`) — `JSONField`.
- Сохраняем текущие `id` при переносе, чтобы не порвать ссылки и прогресс.

### 3.3 Перенос данных
- Management-команда `migrate_legacy_sqlite` читает старую `data/quest.db` и
  наполняет Django-БД с сохранением id и связей.
- Контент: `seed_content` как management-команда, идемпотентная, на основе
  существующих `content/*.py`.
- Проверка: `django-admin dumpdata` до/после и сверка количества строк по таблицам.

## 4. Frontend

- `templates/base.html` — каркас V2: сайдбар, appbar, toast, подключение CSS/JS.
- Частичные шаблоны: `partials/sidebar.html`, `appbar.html`, карточки курсов,
  классы, организации, библиотека.
- Страницы: `dashboard`, `courses`, `course`, `lesson`, `tracks`, `projects`,
  `practice`, `errors`, `playground`, `profile`, `classes`, `orgs`, `library`,
  `login`, `notifications`, `404`.
- JS: оставляем `quizzes.js`, `scene.js`, `lesson.js`, `practice.js`,
  `playground.js`; переписываем навигационные/списочные модули под данные из
  шаблонов. `ui.js` → `static/js/ui.js` (шелл, тосты, модалки).
- CSS: `sunset.css` и `app-v2.css` переносим без изменения палитры (без
  фиолетового), ссылки через `{% static %}`.
- Гидрация: данные для интерактивных страниц передаём через
  `{{ value|json_script:"..." }}`; отдельный REST-каталог не нужен.
- Формы: `django.forms.ModelForm` для курсов, уроков, классов, организаций,
  библиотеки; POST → redirect → сообщение через messages framework.
- Никаких SPA-навигаций: все ссылки — `{% url %}`, все действия — формы.

## 5. Этапы

Этапы идут последовательно, каждый заканчивается зелёными тестами и рабочим
срезом. Порядок выбран так, чтобы не держать «полусломанный» сайт.

### Этап 0. Базовый слепок и подготовка (1–2 дня)
- Зафиксировать текущее поведение: прогнать все тесты, снять дамп БД.
- Создать `docs/` и этот план, завести ветку `django`.
- Зафиксировать `requirements.txt`: Django, djangorestframework, whitenoise.
- Проверить установку и импорт пакетов на Python 3.12.

### Этап 1. Каркас проекта (1–2 дня)
- `django-admin startproject python_quest .`
- Настройки: SQLite (`PQ_DB`), `AUTH_USER_MODEL`, статика, шаблоны, `TIME_ZONE`,
  WhiteNoise, DRF.
- `core` с health-вью, `accounts` с заглушкой профиля.
- Поднять `runserver`, проверить health и статику.

### Этап 2. Модели и перенос данных (3–5 дней)
- Описать все модели по текущей схеме, миграции.
- `migrate_legacy_sqlite`, `seed_content`.
- Сверить строки и связи с оригиналом.
- Django admin для базовых сущностей.

### Этап 3. Аккаунты и авторизация (2–3 дня)
- Django auth: регистрация, вход, гость, выход, профиль, сброс.
- Django forms + redirect, сообщения через messages.
- Тесты на доступ и гостя.

### Этап 4. Обучение: курсы, уроки, прогресс (4–6 дней)
- Шаблоны и вью: список курсов, карточка, урок, проверка квизов, блиц, черновик,
  подсказка, завершение.
- Перенос `game.py`, `runner.py`, `progression.py`.
- Библиотека преподавателя (`library`) — CRUD курсов/уроков, видимость, импорт.
- Тесты `check_library`, часть `check_content`.

### Этап 5. Геймификация (3–5 дней)
- Товары, инвентарь, достижения, квесты, дейлики, рейд, рейтинг, награды.
- Перенос `db.py` игровой части и `catalog.py`.

### Этап 6. Экзамены и аналитика (3–4 дня)
- `exam.py`, `exam_bank`, режимы, сессии, проверка/разбор.
- `analytics.py`, тетрадь ошибок, повторение, обзор.

### Этап 7. Треки и проекты (2–3 дня)
- `tracks.py`, `projects.py`, сдачи и принятие.

### Этап 8. Сообщество (2–3 дня)
- Комментарии, голоса, жалобы, уведомления, модерация.

### Этап 9. Классы и организации (4–6 дней)
- `classrooms.py`, `orgs.py`: роли, приглашения, лимиты, общие классы,
  изоляция данных по `org_id`.
- Тесты `check_classrooms`, `check_orgs`.

### Этап 10. Админка и импорт/экспорт (2–3 дня)
- Кастомный Django admin под текущие экраны.
- Админ-вью: курсы, уроки, пользователи, проекты, жалобы, классы,
  экспорт/импорт, reseed.

### Этап 11. Frontend-переписывание (5–8 дней)
- `base.html`, частичные шаблоны, все 17 страниц.
- Перенос CSS и JS-виджетов, ссылки через `{% static %}`, `{% url %}`.
- Серверный рендер списков и форм; JS — только для игрового интерактива.

### Этап 12. Тесты и QA (3–5 дней)
- Переписать `tests/*` на Django `TestCase`/`django.test.Client` или
  pytest-django.
- Smoke-тест перевести на Django client: формы, redirect, коды ответов.
- Браузерная проверка ключевых сценариев.

### Этап 13. Переключение (1–2 дня)
- Бэкап старой БД, миграция данных, прогон приёмки.
- Запуск Django (gunicorn/waitress + WhiteNoise) вместо кастомного сервера.
- План отката: старый сервер и дамп остаются доступными N дней.

## 6. Соответствие модулей

| Сейчас | Куда |
|---|---|
| `server/app.py` | `python_quest/urls.py` + views по приложениям |
| `server/db.py` (схема) | модели + миграции |
| `server/db.py` (игровая логика) | `gamification/services.py`, `accounts/services.py` |
| `server/auth.py` | `accounts` |
| `server/game.py`, `runner.py`, `progression.py` | `learning` / `core` |
| `server/exam.py`, `exam_bank.py` | `exams` |
| `server/analytics.py` | `analytics` |
| `server/tracks.py`, `projects.py` | `career` |
| `server/community.py` | `community` |
| `server/classrooms.py` | `classrooms` |
| `server/orgs.py` | `organizations` |
| `server/library.py` | `learning` (библиотека) |
| `server/ai.py`, `scene.py` | `core` |
| `content/*` | `seed_content` management-команда |
| `public/*.html` | `templates/*.html` |
| `public/assets/js/*` | `static/js/*` |
| `public/assets/css/*` | `static/css/*` |

## 7. Тесты и критерии готовности

- Все текущие сценарии зелёные после переноса: `check_content`, `check_review`,
  `check_exam_modes`, `check_orgs`, `check_classrooms`, `check_library`.
- Вью и формы: smoke-тест на Django client проверяет коды ответов, редиректы,
  сообщения и права доступа.
- Данные: количество строк по 37 таблицам совпадает после миграции.
- Браузер: вход, курсы, урок с квизом, тренажёр, классы, организации,
  библиотека, админка — без ошибок консоли.
- Производительность не хуже текущей на типовых страницах.

## 8. Решённые вопросы

1. **Frontend** — полностью Django-шаблоны, формы и redirect; JS только для
   игровых виджетов.
2. **API** — `/api/*` не сохраняем; JSON остаётся только внутри виджетов через DRF.
3. **Данные** — переносим существующую БД с сохранением `id`.
4. **Зависимости** — Django + DRF + WhiteNoise.
5. **Продакшен** — Django + WhiteNoise; сервер (waitress/gunicorn + nginx)
   выбрать на этапе переключения.

## 9. Оценка

Суммарно ~35–50 рабочих дней для одного разработчика при полном переписывании
backend и frontend. Критический путь: модели/данные → обучение → классы/организации
→ frontend. Геймификация и сообщество можно вести параллельно после этапа 2.

