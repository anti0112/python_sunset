<<<<<<< HEAD
"""Курс II — Структуры данных."""
from dsl import *

L1 = lesson("Списки: инвентарь героя", "🎒", "Создаём, изменяем и перебираем списки — основной контейнер Python.", [
    H("ГЛАВА I", "Рюкзак со снаряжением", "🎒"),
    T("<b>Список</b> (<code>list</code>) хранит несколько значений по порядку. Индексы начинаются с <b>0</b>, "
      "отрицательные считают с конца: <code>bag[-1]</code> — последний предмет."),
    C("Инвентарь", 'bag = ["меч", "зелье", "щит"]\nprint(bag[0])      # меч\nprint(bag[-1])     # щит\nbag.append("лук")  # добавить в конец\nbag.remove("щит")  # удалить по значению\nprint(len(bag))    # количество'),
    T("Срез <code>bag[1:3]</code> берёт элементы с индекса 1 до 2. <code>bag[0] = \"топор\"</code> заменяет элемент — списки изменяемы."),
    choice("Что выведет <code>print(['a','b','c'][1])</code>?", ["a", "b", "c", "Ошибку"], 1,
           "Верно: индекс 1 — второй элемент."),
    inp("Чему равно <code>len([1, 2, 3, 4])</code>?", "4", "Просто посчитай элементы."),
    match("Соедини метод со действием:", ["append(x)", "pop()", "sort()", "len(xs)"],
          ["добавить в конец", "убрать последний", "отсортировать", "длина списка"], [0, 1, 2, 3]),
    fill("Вставь метод, который добавляет предмет в конец списка:", 'bag.___("лук")', "append",
         "Метод из 6 букв.", ok="Верно: append добавляет в конец."),
    whatif('xs = [1, 2, 3]\nprint(xs[1:])', 'xs = [1, 2, 3]\nprint(xs[:2])',
           "Что выведет изменённый код?", ["[1, 2]", "[2, 3]", "[1, 2, 3]", "[2]"], 0,
           "Срез [:2] — от начала до индекса 2 (не включая)."),
    monster("СУНДУК-МИМИК", "🧰",
            "Дан список <code>bag</code>. Добавь в него <code>\"факел\"</code>, удали <code>\"сломанный меч\"</code> "
            "и выведи итоговый список и его длину.",
            'bag = ["сломанный меч", "зелье", "верёвка"]\n\n# измени список и выведи его и длину\n',
            "bag.append(\"факел\"), bag.remove(\"сломанный меч\"), затем print(bag) и print(len(bag)).",
            tests=[test("факел добавлен", 'assert "факел" in bag, "факел должен быть в списке"'),
                   test("сломанный меч удалён", 'assert "сломанный меч" not in bag, "сломанный меч нужно удалить"'),
                   test("длина = 3", 'assert len(bag) == 3, f"ожидается 3 предмета, а не {len(bag)}"')],
            difficulty="MEDIUM", hp=150, xp=90, gold=25,
            solution='bag = ["сломанный меч", "зелье", "верёвка"]\nbag.append("факел")\nbag.remove("сломанный меч")\nprint(bag)\nprint(len(bag))'),
])

L2 = lesson("Словари: карта сокровищ", "🗺️", "Пары ключ-значение, доступ по ключу и перебор словаря.", [
    H("ГЛАВА II", "Ключ и сокровище", "🗺️"),
    T("<b>Словарь</b> (<code>dict</code>) хранит пары <code>ключ: значение</code>. Доступ — по ключу, а не по индексу: <code>hero[\"hp\"]</code>."),
    C("Карточка героя", 'hero = {"name": "Пифагор", "hp": 100, "level": 12}\nprint(hero["name"])\nhero["gold"] = 250      # новый ключ\nhero["hp"] -= 20          # изменяем\nfor key in hero:\n    print(key, "=", hero[key])'),
    T("<code>hero.get(\"mp\", 0)</code> вернёт 0, если ключа нет — без ошибки. <code>.keys()</code>, <code>.values()</code>, "
      "<code>.items()</code> дают ключи, значения и пары."),
    choice("Что вернёт <code>{'a': 1}.get('b', 0)</code>?", ["None", "0", "Ошибку KeyError", "1"], 1,
           "Верно: get возвращает запасное значение."),
    fix('hero = {"name": "Маг", "hp": 100}\nprint(hero["mp"])', "Код падает с KeyError. Как исправить безопаснее всего?",
        ['print(hero.get("mp", 0))', 'print(hero["mp"])', 'print(hero.mp)', 'print(hero[0])'], 0,
        "Верно! get с запасным значением не падает."),
    assemble("Собери код, который печатает все пары «ключ: значение» (3 строки):",
             ['hero = {"name": "Маг", "hp": 100}', 'for k, v in hero.items():', '    print(f"{k}: {v}")',
              'print(hero)', 'hero.clear()', 'for i in range(3):'], [0, 1, 2]),
    multi("Отметь ВСЕ верные утверждения о словарях:",
          ["Ключи должны быть уникальными", "Значение можно получить по индексу [0]", "Словарь можно менять после создания",
           "Ключом может быть строка или число"], [0, 2, 3],
          "Верно! Индексация по номеру — это про списки."),
    monster("ХРАНИТЕЛЬ КАРТЫ", "🗺️",
            "Собери словарь <code>chest</code> с ключами <code>gold</code> (число 500), <code>gems</code> (число 3) "
            "и <code>owner</code> (строка с твоим именем). Выведи значение по ключу <code>gold</code>.",
            'chest = {}\n\n# заполни словарь и выведи gold\n',
            'chest = {"gold": 500, "gems": 3, "owner": "Пифагор"}; print(chest["gold"])',
            tests=[test("gold = 500", 'assert chest.get("gold") == 500, "gold должен быть 500"'),
                   test("gems = 3", 'assert chest.get("gems") == 3, "gems должен быть 3"'),
                   test("owner — непустая строка", 'assert isinstance(chest.get("owner"), str) and chest["owner"], "owner должен быть строкой"')],
            difficulty="MEDIUM", hp=160, xp=100, gold=30,
            solution='chest = {"gold": 500, "gems": 3, "owner": "Пифагор"}\nprint(chest["gold"])'),
])

L3 = lesson("Кортежи и множества", "🧊", "Неизменяемые кортежи, уникальные множества и операции над ними.", [
    H("ГЛАВА III", "Замороженные данные", "🧊"),
    T("<b>Кортеж</b> (<code>tuple</code>) похож на список, но его <b>нельзя изменить</b>. "
      "<b>Множество</b> (<code>set</code>) хранит только уникальные значения и умеет объединение <code>|</code>, пересечение <code>&amp;</code>, разность <code>-</code>."),
    C("Кортеж и множество", 'point = (3, 7)\nx, y = point            # распаковка\nprint(x, y)\n\nskills = {"огонь", "лёд", "огонь"}\nprint(len(skills))      # 2 — дубликаты исчезли\nprint(skills & {"лёд", "яд"})  # пересечение'),
    choice("Что произойдёт при <code>(1,2)[0] = 9</code>?", ["Кортеж станет (9,2)", "TypeError — кортеж неизменяем",
                                                            "Создастся новый кортеж", "Ничего"], 1,
=======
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
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
           "Верно: элементы кортежа менять нельзя."),
    inp("Сколько элементов в <code>len({1, 2, 2, 3, 3, 3})</code>?", "3", "Множество убирает повторы."),
    equivalent("xs = [1, 2, 2, 3]\nprint(len(set(xs)))", "Какой код даст тот же результат?",
               ["print(3)", "print(4)", "print(len(xs))"], 0, "Верно: уникальных значений три."),
<<<<<<< HEAD
    hotspot("Кликни на КОРТЕЖ:", 'data = (1, 2)', [("data", False), (" = ", False), ("(1, 2)", True)],
            "Круглые скобки — признак кортежа."),
    monster("ЛЕДЯНОЙ ДУБЛИКАТ", "🧊",
            "В списке <code>loot</code> есть повторы. Создай переменную <code>unique</code> — множество уникальных предметов, "
            "и <code>count</code> — их количество. Выведи <code>count</code>.",
            'loot = ["меч", "щит", "меч", "зелье", "щит"]\n\nunique = \ncount = \nprint(count)\n',
            "unique = set(loot); count = len(unique).",
            tests=[test("unique — множество", 'assert isinstance(unique, set), "unique должен быть set"'),
                   test("count = 3", 'assert count == 3, f"уникальных предметов 3, а не {count}"')],
            difficulty="MEDIUM", hp=150, xp=95, gold=25,
            solution='loot = ["меч", "щит", "меч", "зелье", "щит"]\nunique = set(loot)\ncount = len(unique)\nprint(count)'),
])

L4 = lesson("Строки и f-строки", "🔤", "Методы строк, срезы, форматирование и разбор текста.", [
    H("ГЛАВА IV", "Сила слова", "🔤"),
    T("Строка — последовательность символов. Методы: <code>.upper()</code>, <code>.lower()</code>, <code>.strip()</code>, "
      "<code>.replace(a, b)</code>, <code>.split()</code>, <code>.join()</code>. Строки неизменяемы: методы возвращают <b>новую</b> строку."),
    C("Форматирование", 'name = "Пифагор"\nlevel = 12\nprint(f"{name} достиг {level} уровня!")\nprint("маг".upper())        # МАГ\nprint("  меч  ".strip())      # меч\nprint("a,b,c".split(","))      # [\'a\', \'b\', \'c\']'),
    choice("Что вернёт <code>'Python'[1:4]</code>?", ["Pyt", "yth", "ytho", "yt"], 1,
           "Верно: символы с индекса 1 по 3."),
    fill("Вставь метод перевода в верхний регистр:", 'print("маг".___())', "upper", "Метод из 5 букв."),
    inp("Что выведет <code>print(len('Python Quest'))</code>? (пробел тоже символ)", "12",
        "6 + 1 + 5 = 12 символов."),
    parsons("Собери программу: из строки «меч,щит,лук» получить список и напечатать каждый предмет:",
            ['items = "меч,щит,лук".split(",")', 'for it in items:', '    print(it.upper())'],
            ok="Верный порядок: разбор → цикл → вывод."),
    monster("ЭХО-ПРИЗРАК", "👻",
            "Дана строка <code>phrase = \"  привет герой  \"</code>. Убери пробелы по краям, переведи в верхний регистр "
            "и выведи результат через f-строку вида <code>Герой сказал: ПРИВЕТ ГЕРОЙ</code>.",
            'phrase = "  привет герой  "\n\n# обработай строку и выведи\n',
            'clean = phrase.strip().upper(); print(f"Герой сказал: {clean}")',
            expected_output="Герой сказал: ПРИВЕТ ГЕРОЙ", difficulty="MEDIUM", hp=160, xp=100, gold=30,
            solution='phrase = "  привет герой  "\nclean = phrase.strip().upper()\nprint(f"Герой сказал: {clean}")'),
])

L5 = lesson("Списковые включения", "⚡", "Компактное создание списков, фильтрация и словари-включения.", [
    H("ГЛАВА V", "Магия одной строки", "⚡"),
    T("<b>Списковое включение</b> собирает список в одну строку: <code>[выражение for элемент in коллекция if условие]</code>. "
      "Это короче и быстрее обычного цикла с <code>append</code>."),
    C("Три примера", 'nums = [1, 2, 3, 4, 5]\nsquares = [n ** 2 for n in nums]\nevens = [n for n in nums if n % 2 == 0]\nnames = [f"герой_{n}" for n in range(3)]\nprint(squares, evens, names)'),
    compare("[n*2 for n in range(3)]", "[n*2 for n in range(1, 3)]", "В чём разница?",
            ["[0, 2, 4] и [2, 4]", "[2, 4] и [0, 2, 4]", "Оба [0, 2, 4]", "Оба [2, 4]"], 0,
            "Верно: во втором range начинается с 1."),
    equivalent("res = []\nfor n in range(4):\n    res.append(n*n)", "Какой код эквивалентен?",
               ["res = [n*n for n in range(4)]", "res = [n*n for n in range(1,4)]", "res = [n for n in range(4)]"], 0),
    inp("Что напечатает <code>print(len([n for n in range(10) if n % 3 == 0]))</code>?", "4",
        "Это 0, 3, 6, 9.", ok="Верно: 0, 3, 6, 9."),
    monster("КРИСТАЛЛ ФИЛЬТРА", "💠",
            "Из списка <code>nums</code> создай <code>big</code> — квадраты только тех чисел, которые больше 3. "
            "Используй списковое включение и выведи <code>big</code>.",
            'nums = [1, 2, 3, 4, 5, 6]\n\nbig = \nprint(big)\n',
            "big = [n**2 for n in nums if n > 3]",
            expected_output="[16, 25, 36]", required=r"\[.*for\s+\w+\s+in\s+nums.*\]",
            difficulty="HARD", hp=200, xp=130, gold=40,
            solution='nums = [1, 2, 3, 4, 5, 6]\nbig = [n**2 for n in nums if n > 3]\nprint(big)'),
])

COURSE = course("Структуры данных", "📦",
                "Списки, словари, кортежи, множества, строки и включения — учимся хранить данные как профи.",
=======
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
    practice("Из списка <code>nums</code> создай <code>big</code> — квадраты только тех чисел, которые больше 3. "
             "Используй списковое включение и выведи <code>big</code>.",
             'nums = [1, 2, 3, 4, 5, 6]\n\nbig = \nprint(big)\n',
             "big = [n ** 2 for n in nums if n > 3]",
             expected_output="[16, 25, 36]", required=r"\[.*for\s+\w+\s+in\s+nums.*\]",
             difficulty="HARD", xp=90, gold=25,
             solution='nums = [1, 2, 3, 4, 5, 6]\nbig = [n ** 2 for n in nums if n > 3]\nprint(big)'),
])

COURSE = course("Структуры данных", "📦",
                "Списки, словари, кортежи, множества, строки и включения — как хранить и обрабатывать данные.",
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
                "MEDIUM", 3, [L1, L2, L3, L4, L5])
