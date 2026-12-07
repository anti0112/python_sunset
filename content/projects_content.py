"""Проекты Python Quest: этапы, рубрики и автотесты.

Проект сдаётся кодом. Сервер запускает его в песочнице с набором тестов,
затем (если настроен AI) добавляет ревью по рубрике.
"""

PROJECTS = [
    {
        "slug": "cli-organizer",
        "title": "CLI-органайзер файлов",
        "icon": "🗂️",
        "level": "EASY",
        "description": (
            "Разложи файлы по папкам по расширению. Научись писать чистые функции, "
            "работать со словарями и сортировкой — база любого CLI-инструмента."
        ),
        "skills": ["функции", "словари", "сортировка", "обработка строк"],
        "stages": [
            "Функция classify(filename) определяет категорию по расширению.",
            "Функция organize(files) группирует имена по категориям.",
            "Крайние случаи: файл без точки, верхний регистр расширения, пустой список.",
            "Вывод: аккуратный отчёт по категориям.",
        ],
        "rubric": [
            "classify возвращает одну из категорий: images, docs, audio, video, archives, other",
            "organize не меняет исходный список",
            "имена внутри категории отсортированы",
            "код читаемый: понятные имена и без дублирования",
        ],
        "starter": (
            "CATEGORIES = {\n"
            "    'images': {'.png', '.jpg', '.jpeg', '.gif', '.svg'},\n"
            "    'docs': {'.txt', '.pdf', '.doc', '.docx', '.md'},\n"
            "    'audio': {'.mp3', '.wav', '.ogg'},\n"
            "    'video': {'.mp4', '.mov', '.avi'},\n"
            "    'archives': {'.zip', '.rar', '.7z'},\n"
            "}\n\n"
            "def classify(filename):\n"
            "    \"\"\"Верни категорию файла по расширению.\"\"\"\n"
            "    # TODO: отдели расширение и найди категорию\n"
            "    return 'other'\n\n"
            "def organize(files):\n"
            "    \"\"\"Сгруппируй имена файлов по категориям.\"\"\"\n"
            "    # TODO: верни словарь {категория: отсортированный список}\n"
            "    return {}\n\n"
            "if __name__ == '__main__':\n"
            "    demo = ['photo.PNG', 'notes.txt', 'song.mp3', 'archive.zip', 'README']\n"
            "    print(organize(demo))\n"
        ),
        "tests": [
            {"name": "classify: картинка", "code": "assert classify('photo.PNG') == 'images', classify('photo.PNG')"},
            {"name": "classify: документ", "code": "assert classify('notes.txt') == 'docs'"},
            {"name": "classify: без расширения", "code": "assert classify('README') == 'other'"},
            {"name": "organize: группировка", "code": "res = organize(['a.png', 'b.txt', 'c.mp3']); assert res.get('images') == ['a.png'], res; assert res.get('docs') == ['b.txt'], res; assert res.get('audio') == ['c.mp3'], res"},
            {"name": "organize: сортировка", "code": "res = organize(['b.png', 'a.png']); assert res.get('images') == ['a.png', 'b.png'], res"},
            {"name": "organize: исходный список не меняется", "code": "src = ['b.png', 'a.txt']; organize(src); assert src == ['b.png', 'a.txt'], src"},
        ],
        "reward": {"xp": 150, "gold": 60},
    },
    {
        "slug": "task-tracker",
        "title": "Трекер задач в терминале",
        "icon": "✅",
        "level": "MEDIUM",
        "description": (
            "Собери мини-приложение для списка дел: добавление, выполнение и "
            "сортировка по приоритету. Хорошая тренировка списков словарей."
        ),
        "skills": ["списки", "словари", "сортировка", "функции"],
        "stages": [
            "add_task добавляет задачу с приоритетом и статусом.",
            "complete_task отмечает задачу выполненной по индексу.",
            "pending возвращает невыполненные задачи от высокого приоритета к низкому.",
            "Обработай неверный индекс и пустой список.",
        ],
        "rubric": [
            "add_task не теряет существующие задачи",
            "complete_task корректно обрабатывает индекс",
            "pending сортирует по приоритету (1 — самый важный)",
            "функции не печатают лишнего и возвращают значения",
        ],
        "starter": (
            "def add_task(tasks, title, priority=2):\n"
            "    \"\"\"Добавь задачу и верни список.\"\"\"\n"
            "    # TODO\n"
            "    return tasks\n\n"
            "def complete_task(tasks, index):\n"
            "    \"\"\"Отметь задачу выполненной. Верни True/False.\"\"\"\n"
            "    # TODO\n"
            "    return False\n\n"
            "def pending(tasks):\n"
            "    \"\"\"Верни названия невыполненных задач по приоритету.\"\"\"\n"
            "    # TODO\n"
            "    return []\n\n"
            "if __name__ == '__main__':\n"
            "    tasks = []\n"
            "    add_task(tasks, 'Сдать проект', 1)\n"
            "    add_task(tasks, 'Повторить циклы', 2)\n"
            "    print(pending(tasks))\n"
        ),
        "tests": [
            {"name": "add_task добавляет задачу", "code": "t = []; add_task(t, 'A', 1); assert len(t) == 1 and t[0]['title'] == 'A', t"},
            {"name": "add_task сохраняет старые", "code": "t = []; add_task(t, 'A'); add_task(t, 'B'); assert [x['title'] for x in t] == ['A', 'B'], t"},
            {"name": "complete_task: успех", "code": "t = []; add_task(t, 'A'); assert complete_task(t, 0) is True and t[0]['done'] is True, t"},
            {"name": "complete_task: неверный индекс", "code": "t = []; add_task(t, 'A'); assert complete_task(t, 5) is False"},
            {"name": "pending: порядок приоритетов", "code": "t = []; add_task(t, 'low', 3); add_task(t, 'high', 1); add_task(t, 'mid', 2); assert pending(t) == ['high', 'mid', 'low'], pending(t)"},
            {"name": "pending: выполненные не попадают", "code": "t = []; add_task(t, 'A', 1); add_task(t, 'B', 2); complete_task(t, 0); assert pending(t) == ['B'], pending(t)"},
        ],
        "reward": {"xp": 220, "gold": 90},
    },
    {
        "slug": "api-client",
        "title": "Клиент публичного API",
        "icon": "🌐",
        "level": "MEDIUM",
        "description": (
            "Научись готовить запросы и разбирать ответы API. В песочнице сеть "
            "запрещена, поэтому тренируем чистые функции: URL, query-строка и разбор JSON."
        ),
        "skills": ["строки", "словари", "JSON", "HTTP"],
        "stages": [
            "build_query(params) собирает query-строку с сортировкой ключей.",
            "build_url(base, resource, params) склеивает адрес без двойных слэшей.",
            "parse_users(payload) достаёт имена и email из ответа.",
            "Обработай пустые параметры и отсутствующие поля.",
        ],
        "rubric": [
            "build_query сортирует ключи и пропускает None",
            "build_url корректно работает со слэшами",
            "parse_users устойчив к отсутствию email",
            "нет жёсткого кодирования тестовых данных",
        ],
        "starter": (
            "def build_query(params):\n"
            "    \"\"\"Собери query-строку: {'b': 2, 'a': 1} -> '?a=1&b=2'.\"\"\"\n"
            "    # TODO\n"
            "    return ''\n\n"
            "def build_url(base, resource, params=None):\n"
            "    \"\"\"Склей base и resource, добавь query.\"\"\"\n"
            "    # TODO\n"
            "    return base\n\n"
            "def parse_users(payload):\n"
            "    \"\"\"Верни список словарей {'name': ..., 'email': ...}.\"\"\"\n"
            "    # TODO\n"
            "    return []\n\n"
            "if __name__ == '__main__':\n"
            "    print(build_url('https://api.example.com', '/users', {'page': 2}))\n"
        ),
        "tests": [
            {"name": "build_query: сортировка", "code": "assert build_query({'b': 2, 'a': 1}) == '?a=1&b=2', build_query({'b': 2, 'a': 1})"},
            {"name": "build_query: пустые параметры", "code": "assert build_query({}) == ''"},
            {"name": "build_query: None пропускается", "code": "assert build_query({'a': 1, 'b': None}) == '?a=1'"},
            {"name": "build_url: склейка", "code": "assert build_url('https://x.dev/', '/users', {'page': 2}) == 'https://x.dev/users?page=2', build_url('https://x.dev/', '/users', {'page': 2})"},
            {"name": "parse_users: имена и email", "code": "p = {'data': [{'name': 'Ann', 'email': 'a@x.dev'}, {'name': 'Bob'}]}; r = parse_users(p); assert r[0] == {'name': 'Ann', 'email': 'a@x.dev'}, r; assert r[1]['email'] == '', r"},
            {"name": "parse_users: пустой ответ", "code": "assert parse_users({}) == []"},
        ],
        "reward": {"xp": 260, "gold": 110},
    },
]
