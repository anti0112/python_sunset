"""Курс Git: версии, ветки и командная работа."""
from dsl import *

L1 = lesson("Что такое Git", "🌿", "Зачем нужен контроль версий и как сделать первый коммит.", [
    H("ШАГ 1", "История изменений", "🌿"),
    T("<b>Git</b> — распределённая система контроля версий. Она хранит историю изменений проекта: "
      "можно вернуться к любой сохранённой точке, сравнить версии и работать вместе с другими."),
    C("Первый репозиторий", "git init\ngit status\ngit add main.py\ngit commit -m \"feat: первый коммит\"\ngit log --oneline"),
    T("<b>Репозиторий</b> — папка проекта, за которой следит Git. <b>Коммит</b> — сохранённая точка истории. "
      "<b>Индекс</b> (staging area) — промежуточная область: файлы попадают в неё через <code>git add</code>."),
    choice("Какая команда сохраняет изменения в историю?", ["git add", "git commit", "git status", "git init"], 1,
           "Верно: git commit создаёт точку истории.", "git add только готовит файлы к коммиту."),
    fill("Подготовь файл app.py к коммиту:", "git ___ app.py", "add", "Команда добавляет файл в индекс."),
    inp("Какой командой посмотреть краткую историю коммитов?", "git log --oneline", "Флаг --oneline делает вывод компактным."),
    match("Соедини команду и действие:", ["git init", "git status", "git add", "git commit"],
          ["создать репозиторий", "показать состояние", "подготовить файлы", "сохранить точку истории"],
          [0, 1, 2, 3]),
    practice("Напиши функцию <code>commit_message(scope, text)</code>, которая возвращает сообщение в формате "
             "<code>feat(scope): text</code>. Например, <code>commit_message('auth', 'add login')</code> "
             "должна вернуть <code>feat(auth): add login</code>.",
             "def commit_message(scope, text):\n    # TODO: собери строку\n    return text\n",
             "Используй f-строку: f\"feat({scope}): {text}\".",
             tests=[test("auth + add login", "assert commit_message('auth', 'add login') == 'feat(auth): add login'"),
                    test("ui + fix button", "assert commit_message('ui', 'fix button') == 'feat(ui): fix button'")],
             xp=60, gold=15,
             solution="def commit_message(scope, text):\n    return f\"feat({scope}): {text}\""),
])

L2 = lesson("Ветки и слияния", "🌱", "Как вести параллельную работу и объединять изменения.", [
    H("ШАГ 2", "Ветки", "🌱"),
    T("<b>Ветка</b> — отдельная линия истории. Ветки позволяют делать новую функцию, не ломая основную версию. "
      "Основная ветка обычно называется <code>main</code>."),
    C("Работа с веткой", "git switch -c feature/login\ngit add .\ngit commit -m \"feat: login form\"\ngit switch main\ngit merge feature/login"),
    T("Команда <code>git switch -c</code> создаёт ветку и сразу переключается на неё. "
      "<code>git merge</code> вливает изменения из другой ветки в текущую."),
    choice("Что делает <code>git switch -c feature/login</code>?", [
        "Удаляет ветку feature/login", "Создаёт ветку и переключается на неё",
        "Сливает ветку с main", "Показывает список коммитов"], 1,
        "Верно: -c означает create.", "Флаг -c создаёт новую ветку."),
    parsons("Расставь команды, чтобы создать ветку, закоммитить и влить её в main:", [
        "git switch -c feature/login",
        "git add .",
        "git commit -m \"feat: login\"",
        "git switch main",
        "git merge feature/login",
    ]),
    inp("Какая команда вливает ветку feature в текущую ветку?", "git merge feature", "Название команды — merge."),
    bugline("Ветка должна называться feature/login, но Git ругается на команду. Найди строку с ошибкой.",
            "git switch -c feature login\ngit add .\ngit commit -m \"feat: login\"", 1,
            "fatal: too many arguments",
            "Верно: в имени ветки не должно быть пробела.", "Проверь имя ветки."),
    practice("Ветки часто проверяют по имени. Напиши функцию <code>branch_slug(name)</code>, которая "
             "переводит название задачи в имя ветки: нижний регистр, пробелы заменяются на дефис, "
             "лишние дефисы убираются. Пример: <code>'Fix Login Form'</code> → <code>'fix-login-form'</code>.",
             "def branch_slug(name):\n    # TODO\n    return name\n",
             "Пригодится name.lower(), name.split() и '-'.join(...).",
             tests=[test("Fix Login Form", "assert branch_slug('Fix Login Form') == 'fix-login-form'"),
                    test("лишние пробелы", "assert branch_slug('  Add   Tests  ') == 'add-tests'"),
                    test("один слово", "assert branch_slug('README') == 'readme'")],
             xp=70, gold=18,
             solution="def branch_slug(name):\n    return '-'.join(name.lower().split())"),
])

L3 = lesson("Командная работа", "🤝", "Pull request, код-ревью и конфликты.", [
    H("ШАГ 3", "Работа в команде", "🤝"),
    T("В командной работе изменения обычно попадают в <code>main</code> через <b>pull request</b> (PR): "
      "коллеги смотрят код, оставляют комментарии и только потом сливают ветку. Это называется <b>код-ревью</b>."),
    C("Типичный цикл", "git switch -c fix/typo\ngit commit -am \"fix: typo\"\ngit push -u origin fix/typo\n# открыть Pull Request в GitHub\n# получить ревью и нажать Merge"),
    T("<b>Конфликт</b> возникает, когда две ветки изменили одну и ту же строку. Git помечает конфликтные места "
      "маркерами <code>&lt;&lt;&lt;&lt;&lt;&lt;&lt;</code>, <code>=======</code> и <code>&gt;&gt;&gt;&gt;&gt;&gt;&gt;</code>. "
      "Нужно вручную выбрать итоговый вариант, затем сделать <code>git add</code> и <code>git commit</code>."),
    choice("Что обычно происходит перед слиянием ветки в main?", [
        "Ветка удаляется", "Открывается pull request и проходит код-ревью",
        "Все коммиты отменяются", "Репозиторий создаётся заново"], 1,
        "Верно: PR — это обсуждение и проверка изменений.", "Сначала изменения проверяют."),
    multi("Отметь хорошие практики коммитов:", [
        "Один коммит — одна логическая правка",
        "Сообщение «fix» без контекста",
        "Понятное сообщение в повелительном наклонении",
        "Коммит после каждого символа"], [0, 2],
        "Верно: коммит должен быть атомарным и понятным."),
    extra("Части рабочего процесса Git", ["commit", "branch", "merge", "screenshot"], 3,
          "Верно: screenshot — не команда Git."),
    blitz("Быстрая проверка Git-команд", [
        ("git status показывает состояние файлов", True),
        ("git commit отправляет код на GitHub", False, "git push"),
        ("git switch переключает ветки", True),
        ("Конфликт нужно решать вручную", True),
        ("git add сразу создаёт коммит", False, "git add только готовит файлы"),
    ], seconds=45),
    practice("Напиши функцию <code>pr_title(branch)</code>, которая делает заголовок pull request из имени ветки. "
             "Для <code>'feat/login-form'</code> верни <code>'Feat: login form'</code>: убери префикс до слэша, "
             "замени дефисы на пробелы и сделай первую букву заглавной.",
             "def pr_title(branch):\n    # TODO\n    return branch\n",
             "Раздели строку по '/', затем замени '-' на ' ' и используй .capitalize().",
             tests=[test("feat/login-form", "assert pr_title('feat/login-form') == 'Feat: login form'"),
                    test("fix/api-timeout", "assert pr_title('fix/api-timeout') == 'Fix: api timeout'")],
             difficulty="MEDIUM", xp=80, gold=20,
             solution="def pr_title(branch):\n    prefix, name = branch.split('/', 1)\n    return f\"{prefix.capitalize()}: {name.replace('-', ' ')}\""),
])

COURSE = course("Git и командная работа", "🌿",
                "Контроль версий, ветки, pull request и код-ревью — без страха перед терминалом.",
                "MEDIUM", 2, [L1, L2, L3])
