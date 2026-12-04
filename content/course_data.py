"""Курс II — структуры данных: списки, словари, множества, строки и включения."""
from dsl import *

L1 = lesson("Списки", "📋", "Индексы, срезы и основные методы списка.", [
    H("ШАГ 1", "Списки", "📋"),
    T("<b>Список</b> (<code>list</code>) хранит несколько значений по порядку. Индексы начинаются с нуля, "
      "отрицательные считают с конца: <code>items[-1]</code> — последний элемент."),
    C("Основные операции", 'items = ["ручка", "тетрадь", "линейка"]\nprint(items[0])       # ручка\nprint(items[-1])      # линейка\nitems.append("ластик")\nitems.remove("линейка")\nprint(items)\nprint(len(items))'),
    T("Срез <code>items[1:3]</code> берёт элементы с индекса 1 по 2. "
      "<code>items[0] = \"карандаш\"</code> заменяет элемент: списки изменяемы."),
    choice("Что выведет <code>print(['a', 'b', 'c'][1])</code>?", ["a", "b", "c", "Ошибку"], 1,
           "Верно: индекс 1 — второй элемент."),
    inp("Чему равно <code>len([1, 2, 3, 4])</code>?", "4", "Посчитай элементы."),
    stdout("Собери вывод программы по порядку.",
           'items = ["ручка", "тетрадь", "линейка"]\nitems.append("ластик")\nprint(items[0])\nprint(items[-1])\nprint(len(items))',
           ["ручка", "ластик", "4", "линейка", "3"], [0, 1, 2],
           "Верно: первый элемент, последний элемент и длина.",
           "append добавляет в конец, [-1] — последний элемент."),
    match("Соедини метод с действием:", ["append(x)", "pop()", "sort()", "len(xs)"],
          ["добавить в конец", "удалить последний", "отсортировать", "длина списка"], [0, 1, 2, 3]),
    fill("Вставь метод, который добавляет элемент в конец списка:", 'items.___("ластик")', "append",
         "Метод из 6 букв."),
    whatif('xs = [1, 2, 3]\nprint(xs[1:])', 'xs = [1, 2, 3]\nprint(xs[:2])',
           "Что выведет изменённый код?", ["[1, 2]", "[2, 3]", "[1, 2, 3]", "[2]"], 0,
           "Срез [:2] берёт элементы до индекса 2, не включая его."),
    practice("Дан список <code>items</code>. Добавь в него <code>\"ластик\"</code>, удали <code>\"линейка\"</code> "
             "и выведи итоговый список и его длину.",
             'items = ["ручка", "тетрадь", "линейка"]\n\n# измени список и выведи его и длину\n',
             "items.append(\"ластик\"), items.remove(\"линейка\"), затем print(items) и print(len(items)).",
             tests=[test("ластик добавлен", 'assert "ластик" in items, "ластик должен быть в списке"'),
                    test("линейка удалена", 'assert "линейка" not in items, "линейку нужно удалить"'),
                    test("длина = 3", 'assert len(items) == 3, f"ожидается 3 элемента, а не {len(items)}"')],
             difficulty="MEDIUM", xp=70, gold=20,
             solution='items = ["ручка", "тетрадь", "линейка"]\nitems.append("ластик")\nitems.remove("линейка")\nprint(items)\nprint(len(items))'),
])

L2 = lesson("Словари", "🗂️", "Пары ключ — значение и доступ по ключу.", [
    H("ШАГ 2", "Словари", "🗂️"),
    T("<b>Словарь</b> (<code>dict</code>) хранит пары <code>ключ: значение</code>. Доступ выполняется по ключу, "
      "а не по номеру: <code>student[\"name\"]</code>."),
    C("Карточка студента", 'student = {"name": "Анна", "age": 17, "grade": 5}\nprint(student["name"])\nstudent["city"] = "Москва"   # новый ключ\nstudent["age"] += 1           # изменить значение\nfor key in student:\n    print(key, "=", student[key])'),
    T("<code>student.get(\"email\", \"нет\")</code> вернёт значение по ключу или запасной вариант, если ключа нет. "
      "<code>.keys()</code>, <code>.values()</code> и <code>.items()</code> дают ключи, значения и пары."),
    choice("Что вернёт <code>{'a': 1}.get('b', 0)</code>?", ["None", "0", "Ошибку KeyError", "1"], 1,
           "Верно: get возвращает запасное значение."),
    fix('student = {"name": "Анна", "age": 17}\nprint(student["email"])', "Код падает с KeyError. Как исправить безопасно?",
        ['print(student.get("email", "нет"))', 'print(student["email"])', 'print(student.email)', 'print(student[0])'], 0,
        "Верно: get с запасным значением не вызывает ошибку."),
    bugline("Код должен безопасно прочитать email, но падает с KeyError. Найди строку с ошибкой.",
            'student = {"name": "Анна", "age": 17}\nemail = student["email"]\nprint(email)', 2,
            "KeyError: 'email'",
            "Верно: ключа email нет — нужен student.get().",
            "Ошибка там, где читается несуществующий ключ."),
    assemble("Собери код, который печатает все пары «ключ: значение»:",
             ['student = {"name": "Анна", "age": 17}', 'for k, v in student.items():', '    print(f"{k}: {v}")',
              'print(student)', 'student.clear()', 'for i in range(3):'], [0, 1, 2]),
    multi("Отметь все верные утверждения о словарях:",
          ["Ключи должны быть уникальными", "Значение можно получить по индексу [0]",
           "Словарь можно менять после создания", "Ключом может быть строка или число"], [0, 2, 3],
          "Верно: индексация по номеру относится к спискам."),
    practice("Создай словарь <code>student</code> с ключами <code>name</code> (строка), <code>age</code> (число) "
             "и <code>grade</code> (число). Выведи значение по ключу <code>name</code>.",
             'student = {}\n\n# заполни словарь и выведи name\n',
             'student = {"name": "Анна", "age": 17, "grade": 5}; print(student["name"])',
             tests=[test("name — строка", 'assert isinstance(student.get("name"), str) and student["name"]'),
                    test("age — число", 'assert isinstance(student.get("age"), int)'),
                    test("grade — число", 'assert isinstance(student.get("grade"), int)')],
             difficulty="MEDIUM", xp=75, gold=20,
             solution='student = {"name": "Анна", "age": 17, "grade": 5}\nprint(student["name"])'),
])

L3 = lesson("Кортежи и множества", "🧩", "Неизменяемые кортежи и уникальные значения.", [
    H("ШАГ 3", "Кортежи и множества", "🧩"),
    T("<b>Кортеж</b> (<code>tuple</code>) похож на список, но его нельзя изменить. "
      "<b>Множество</b> (<code>set</code>) хранит только уникальные значения и поддерживает объединение <code>|</code>, "
      "пересечение <code>&amp;</code> и разность <code>-</code>."),
    C("Примеры", 'point = (3, 7)\nx, y = point          # распаковка\nprint(x, y)\n\nnumbers = {1, 2, 2, 3, 3}\nprint(numbers)        # {1, 2, 3}\nprint(numbers & {2, 4})  # {2}'),
    choice("Что произойдёт при выполнении <code>(1, 2)[0] = 9</code>?",
           ["Кортеж станет (9, 2)", "TypeError: кортеж неизменяем", "Создастся новый кортеж", "Ничего"], 1,
           "Верно: элементы кортежа менять нельзя."),
    inp("Сколько элементов в <code>len({1, 2, 2, 3, 3, 3})</code>?", "3", "Множество убирает повторы."),
    equivalent("xs = [1, 2, 2, 3]\nprint(len(set(xs)))", "Какой код даст тот же результат?",
               ["print(3)", "print(4)", "print(len(xs))"], 0, "Верно: уникальных значений три."),
    hotspot("Выдели кортеж:", 'data = (1, 2)', [("data", False), (" = ", False), ("(1, 2)", True)],
            "Круглые скобки — признак кортежа.", "Ищи круглые скобки."),
    practice("В списке <code>numbers</code> есть повторы. Создай множество <code>unique</code> и переменную "
             "<code>count</code> — количество уникальных значений. Выведи <code>count</code>.",
             'numbers = [1, 2, 2, 3, 4, 4, 5]\n\nunique = \ncount = \nprint(count)\n',
             "unique = set(numbers); count = len(unique).",
             tests=[test("unique — множество", 'assert isinstance(unique, set), "unique должен быть set"'),
                    test("count = 5", 'assert count == 5, f"уникальных значений 5, а не {count}"')],
             difficulty="MEDIUM", xp=70, gold=20,
             solution='numbers = [1, 2, 2, 3, 4, 4, 5]\nunique = set(numbers)\ncount = len(unique)\nprint(count)'),
])

L4 = lesson("Строки и f-строки", "🔤", "Методы строк, срезы и форматирование.", [
    H("ШАГ 4", "Строки", "🔤"),
    T("Строка — последовательность символов. Основные методы: <code>.upper()</code>, <code>.lower()</code>, "
      "<code>.strip()</code>, <code>.replace(a, b)</code>, <code>.split()</code>, <code>.join()</code>. "
      "Строки неизменяемы: методы возвращают новую строку."),
    C("Форматирование", 'name = "Анна"\nscore = 92\nprint(f"{name} набрала {score} баллов")\nprint("python".upper())      # PYTHON\nprint("  текст  ".strip())    # текст\nprint("a,b,c".split(","))     # [\'a\', \'b\', \'c\']'),
    choice("Что вернёт <code>'Python'[1:4]</code>?", ["Pyt", "yth", "ytho", "yt"], 1,
           "Верно: символы с индекса 1 по 3."),
    fill("Вставь метод перевода в верхний регистр:", 'print("python".___())', "upper", "Метод из 5 букв."),
    inp("Что выведет <code>print(len('Python Quest'))</code>? Пробел тоже считается.", "12",
        "6 + 1 + 5 = 12 символов."),
    parsons("Собери программу: разбей строку на список и напечатай каждый элемент заглавными буквами:",
            ['items = "ручка,тетрадь,линейка".split(",")', 'for item in items:', '    print(item.upper())']),
    practice("Дана строка <code>phrase = \"  python программирование  \"</code>. Убери пробелы по краям, "
             "переведи в верхний регистр и выведи результат в виде <code>Результат: PYTHON ПРОГРАММИРОВАНИЕ</code>.",
             'phrase = "  python программирование  "\n\n# обработай строку и выведи\n',
             'clean = phrase.strip().upper(); print(f"Результат: {clean}")',
             expected_output="Результат: PYTHON ПРОГРАММИРОВАНИЕ",
             difficulty="MEDIUM", xp=75, gold=20,
             solution='phrase = "  python программирование  "\nclean = phrase.strip().upper()\nprint(f"Результат: {clean}")'),
])

L5 = lesson("Списковые включения", "⚡", "Короткая запись создания и фильтрации списков.", [
    H("ШАГ 5", "Списковые включения", "⚡"),
    T("<b>Списковое включение</b> создаёт список в одну строку: "
      "<code>[выражение for элемент in коллекция if условие]</code>. "
      "Это короче цикла с <code>append</code>."),
    C("Примеры", 'nums = [1, 2, 3, 4, 5]\nsquares = [n ** 2 for n in nums]\nevens = [n for n in nums if n % 2 == 0]\nnames = [f"строка_{n}" for n in range(3)]\nprint(squares)\nprint(evens)\nprint(names)'),
    compare("[n * 2 for n in range(3)]", "[n * 2 for n in range(1, 3)]", "Чем отличаются результаты?",
            ["[0, 2, 4] и [2, 4]", "[2, 4] и [0, 2, 4]", "Оба [0, 2, 4]", "Оба [2, 4]"], 0,
            "Верно: во втором случае range начинается с 1."),
    equivalent("res = []\nfor n in range(4):\n    res.append(n * n)", "Какой код эквивалентен?",
               ["res = [n * n for n in range(4)]", "res = [n * n for n in range(1, 4)]",
                "res = [n for n in range(4)]"], 0),
    inp("Что напечатает <code>print(len([n for n in range(10) if n % 3 == 0]))</code>?", "4",
        "Это числа 0, 3, 6, 9."),
    expr("Собери выражение для суммы квадратов 3 и 4 — оно должно дать <b>25</b>.",
         ["3", "**", "2", "+", "4", "**", "2"], 25, [0, 1, 2, 3, 4, 5, 6],
         "Верно: 3 ** 2 + 4 ** 2 = 25.", "Сначала степени, потом сложение."),
    canvas("Построй столбчатую диаграмму по списку <code>values</code>: высота столбика = значение × 10. "
           "Столбики шириной 34 стоят с шагом 48, нижний край — на <code>y = 170</code>. "
           "Используй цикл и цвета из списка <code>colors</code>.",
           'values = [4, 7, 5, 9]\ncolors = ["coral", "yellow", "mint", "blue"]\n\n# нарисуй столбики циклом\n',
           [{"op": "rect", "x": 40, "y": 130, "w": 34, "h": 40, "color": "coral"},
            {"op": "rect", "x": 88, "y": 100, "w": 34, "h": 70, "color": "yellow"},
            {"op": "rect", "x": 136, "y": 120, "w": 34, "h": 50, "color": "mint"},
            {"op": "rect", "x": 184, "y": 80, "w": 34, "h": 90, "color": "blue"}],
           hint="<code>for i, v in enumerate(values):</code> даёт и номер, и значение.",
           required=r"for\s+", difficulty="MEDIUM", xp=80, gold=20,
           ok="Диаграмма построена!", err="Проверь высоты и порядок столбиков.",
           solution='values = [4, 7, 5, 9]\ncolors = ["coral", "yellow", "mint", "blue"]\nfor i, v in enumerate(values):\n    rect(40 + i * 48, 170 - v * 10, 34, v * 10, colors[i])'),
    practice("Из списка <code>nums</code> создай <code>big</code> — квадраты только тех чисел, которые больше 3. "
             "Используй списковое включение и выведи <code>big</code>.",
             'nums = [1, 2, 3, 4, 5, 6]\n\nbig = \nprint(big)\n',
             "big = [n ** 2 for n in nums if n > 3]",
             expected_output="[16, 25, 36]", required=r"\[.*for\s+\w+\s+in\s+nums.*\]",
             difficulty="HARD", xp=90, gold=25,
             solution='nums = [1, 2, 3, 4, 5, 6]\nbig = [n ** 2 for n in nums if n > 3]\nprint(big)'),
    blitz("Финальный блиц: коллекции под контролем?", [
        {"text": "Список можно изменить после создания", "answer": True},
        {"text": "Кортеж можно изменить после создания", "answer": False},
        {"text": 'd["a"] вернёт 1', "code": 'd = {"a": 1}', "answer": True},
        {"text": "Множество хранит только уникальные элементы", "answer": True},
        {"text": "вернёт [20, 30]", "code": "nums = [10, 20, 30, 40]\nnums[1:3]", "answer": True},
        {"text": "выведет 3", "code": "print(len({1, 2, 2, 3}))", "answer": True},
        {"text": "выведет [0, 2, 4]", "code": "print([x * 2 for x in range(3)])", "answer": True},
        {"text": "выведет 4", "code": 'print(len({"a": 1, "b": 2}))', "answer": False},
    ], seconds=45, pass_score=6,
        ok="Блиц пройден! Коллекции тебе подчиняются.",
        err="Есть промахи — вспомни срезы и уникальность множеств."),
])

COURSE = course("Структуры данных", "📦",
                "Списки, словари, кортежи, множества, строки и включения — как хранить и обрабатывать данные.",
                "MEDIUM", 3, [L1, L2, L3, L4, L5])
