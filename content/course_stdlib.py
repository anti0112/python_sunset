"""Курс VI — стандартная библиотека: math, random, datetime, json, collections, itertools."""
from dsl import *

L1 = lesson("math и random", "🎲", "Математика и случайные числа из коробки.", [
    H("ШАГ 1", "math и random", "🎲"),
    T("<b>Стандартная библиотека</b> — модули, которые уже идут вместе с Python. "
      "<code>import math</code> даёт математические функции и константы, "
      "<code>import random</code> — случайные числа и перемешивание."),
    C("Полезные функции", 'import math\nimport random\n\nprint(math.sqrt(81))    # 9.0\nprint(math.floor(3.7))  # 3\nprint(math.ceil(3.2))   # 4\nprint(round(math.pi, 2))\n\nrandom.seed(7)          # повторяемая последовательность\nprint(random.randint(1, 6))\nprint(random.choice(["камень", "ножницы", "бумага"]))\ncards = [1, 2, 3]\nrandom.shuffle(cards)\nprint(cards)'),
    T("<code>random.seed(n)</code> фиксирует последовательность: при одном и том же seed случайные числа "
      "повторяются. Это удобно для тестов и воспроизводимых игр."),
    choice("Что вернёт <code>math.floor(3.7)</code>?", ["4", "3", "3.7", "Ошибку"], 1,
           "Верно: floor округляет вниз до целого."),
    whatif('import math\nprint(math.ceil(2.1))', 'print(int(2.1))',
           "Что выведет изменённый код?", ["3", "2", "2.1", "Ошибку"], 1,
           "ceil округляет вверх, а int просто отбрасывает дробную часть."),
    inp("Сколько разных значений может вернуть <code>random.randint(1, 6)</code>?", "6",
        "Обе границы включены."),
    fill("Вставь модуль для квадратного корня:", 'import ___\nprint(math.sqrt(81))', "math", "Четыре буквы."),
    parsons("Собери бросок кубика с воспроизводимым seed:",
            ['import random', 'random.seed(7)', 'roll = random.randint(1, 6)', 'print(roll)']),
    bugline("Код должен посчитать площадь круга, но падает с TypeError. Найди строку с ошибкой.",
            'import math\nradius = 5\narea = math.pi * radius ^ 2\nprint(area)', 3,
            "TypeError: unsupported operand type(s) for ^: 'float' and 'int'",
            "Верно: в Python степень записывается через **, а ^ — побитовое исключающее ИЛИ.",
            "Ищи необычный оператор."),
    practice("Напиши функцию <code>distance(x1, y1, x2, y2)</code>, которая возвращает расстояние "
             "между точками. Используй <code>math.hypot</code> или <code>math.sqrt</code>.",
             'import math\n\ndef distance(x1, y1, x2, y2):\n    # верни расстояние между точками\n    pass\n\nprint(distance(0, 0, 3, 4))\n',
             "Разность координат по X и Y, затем math.hypot(dx, dy).",
             tests=[test("(0,0) → (3,4) = 5.0", 'assert distance(0, 0, 3, 4) == 5.0'),
                    test("Одинаковые точки = 0.0", 'assert distance(1, 1, 1, 1) == 0.0'),
                    test("Отрицательные координаты", 'assert distance(-3, -4, 0, 0) == 5.0')],
             required=r"math\.(hypot|sqrt)", difficulty="MEDIUM", xp=100, gold=25,
             solution='import math\n\ndef distance(x1, y1, x2, y2):\n    return math.hypot(x2 - x1, y2 - y1)\n\nprint(distance(0, 0, 3, 4))'),
])

L2 = lesson("datetime", "📅", "Даты, интервалы и форматирование.", [
    H("ШАГ 2", "Даты", "📅"),
    T("Модуль <b>datetime</b> хранит даты и время. <code>date(2026, 1, 1)</code> — конкретная дата, "
      "<code>timedelta(days=7)</code> — интервал, а <code>strftime</code> превращает дату в строку."),
    C("Даты и интервалы", 'from datetime import date, datetime, timedelta\n\ntoday = date(2026, 1, 1)\nweek_later = today + timedelta(days=7)\nprint(week_later)                  # 2026-01-08\nprint((date(2026, 3, 1) - today).days)  # 59\nprint(today.strftime("%d.%m.%Y"))  # 01.01.2026\nprint(datetime.now().year)'),
    T("<code>strptime</code> разбирает строку в дату по формату: "
      "<code>datetime.strptime(\"01.02.2026\", \"%d.%m.%Y\")</code>. "
      "Вычитание двух дат даёт <code>timedelta</code>, у которой есть <code>.days</code>."),
    choice("Что вернёт <code>datetime.now()</code>?", ["Строку с датой", "Объект datetime",
                                                       "Число секунд", "Объект timedelta"], 1,
           "Верно: now() возвращает объект datetime."),
    inp("Сколько часов в <code>timedelta(days=2, hours=3)</code>?", "51", "2 · 24 + 3."),
    fill("Вставь метод, который форматирует дату в строку:",
         'from datetime import date\nprint(date(2026, 1, 1).___("%d.%m.%Y"))', "strftime", "Восемь букв."),
    stdout("Собери вывод программы по порядку.",
           'from datetime import date, timedelta\nd = date(2026, 1, 1)\nprint(d + timedelta(days=31))\nprint((date(2026, 3, 1) - d).days)',
           ["2026-02-01", "59", "2026-01-31", "60", "31"], [0, 1],
           "Верно: 1 января + 31 день = 1 февраля, а до 1 марта — 59 дней.",
           "Январь + февраль 2026: 31 + 28 = 59 дней."),
    match("Соедини выражение с его смыслом:",
          ['date.today()', 'strftime("%Y")', 'timedelta(days=7)', 'strptime("01.02.2026", "%d.%m.%Y")'],
          ["сегодняшняя дата", "год в виде строки", "интервал в 7 дней", "разобрать строку в дату"], [0, 1, 2, 3]),
    fix('from datetime import datetime\nd = datetime(2026, 2, 30)\nprint(d)', "Код падает с ValueError. Почему?",
        ["В феврале 2026 нет 30-го числа", "Нужно date вместо datetime", "Не хватает timedelta", "Год должен быть строкой"], 0,
        "Верно: datetime проверяет календарь и не принимает несуществующую дату."),
    practice("Напиши функцию <code>days_between(d1, d2)</code>, которая возвращает количество дней "
             "между двумя датами по модулю. Аргументы — объекты <code>date</code>.",
             'from datetime import date\n\ndef days_between(d1, d2):\n    # верни количество дней между датами\n    pass\n\nprint(days_between(date(2026, 1, 1), date(2026, 1, 31)))\n',
             "Разность дат даёт timedelta, у неё возьми .days и abs().",
             tests=[test("1 → 31 января = 30", 'from datetime import date\nassert days_between(date(2026, 1, 1), date(2026, 1, 31)) == 30'),
                    test("Порядок не важен", 'from datetime import date\nassert days_between(date(2026, 1, 31), date(2026, 1, 1)) == 30'),
                    test("Одна и та же дата = 0", 'from datetime import date\nassert days_between(date(2026, 1, 1), date(2026, 1, 1)) == 0'),
                    test("Год = 365", 'from datetime import date\nassert days_between(date(2026, 1, 1), date(2027, 1, 1)) == 365')],
             required=r"def\s+days_between", difficulty="MEDIUM", xp=110, gold=25,
             solution='from datetime import date\n\ndef days_between(d1, d2):\n    return abs((d2 - d1).days)\n\nprint(days_between(date(2026, 1, 1), date(2026, 1, 31)))'),
])

L3 = lesson("json", "🧾", "Сохраняем данные в понятном формате.", [
    H("ШАГ 3", "JSON", "🧾"),
    T("<b>JSON</b> — текстовый формат обмена данными. <code>json.dumps(obj)</code> превращает Python-объект "
      "в строку, <code>json.loads(text)</code> — строку обратно в объект. Словари становятся объектами, "
      "списки — массивами, а <code>True</code> — это <code>true</code>."),
    C("Туда и обратно", 'import json\n\ndata = {"name": "Анна", "scores": [5, 4], "active": True}\ntext = json.dumps(data, ensure_ascii=False, indent=2)\nprint(text)\n\nback = json.loads(text)\nprint(back["name"])       # Анна\nprint(back["scores"][0])  # 5'),
    T("<code>ensure_ascii=False</code> сохраняет кириллицу читаемой, <code>indent</code> добавляет отступы, "
      "а <code>sort_keys=True</code> сортирует ключи. Множества <code>set</code> в JSON не поддерживаются."),
    choice("Что вернёт <code>json.loads('{\"a\": 1}')</code>?", ["Строку", "Словарь", "Список", "Число"], 1,
           "Верно: JSON-объект превращается в dict."),
    inp("Что вернёт <code>json.dumps({\"ok\": True})</code>? Напиши строку без пробелов вокруг двоеточия.",
        '{"ok": true}', "Ключи и строки — в двойных кавычках, True — в нижнем регистре.",
        accept=['{"ok":true}', '{"ok": true}']),
    multi("Что можно сериализовать в JSON без дополнительных преобразований?",
          ["dict", "list", "int", "set"], [0, 1, 2],
          "Верно: set не входит в стандарт JSON."),
    parsons("Собери сохранение и чтение словаря:",
            ['import json', 'data = {"name": "Анна", "score": 5}', 'text = json.dumps(data, ensure_ascii=False)',
             'back = json.loads(text)', 'print(back["name"])']),
    bugline("Код должен напечатать имя, но падает с KeyError. Найди строку с ошибкой.",
            'import json\ntext = \'{"name": "Анна"}\'\ndata = json.loads(text)\nprint(data["name"])\nprint(data[0])', 5,
            "KeyError: 0",
            "Верно: после loads это словарь, а не список — доступ по индексу 0 невозможен.",
            "Проверь, какому типу соответствует JSON-объект."),
    practice("Напиши функцию <code>to_json(obj)</code>, которая возвращает JSON-строку "
             "с кириллицей без экранирования и отсортированными ключами.",
             'import json\n\ndef to_json(obj):\n    # верни JSON-строку с ensure_ascii=False и sort_keys=True\n    pass\n\nprint(to_json({"b": 2, "a": 1}))\n',
             "json.dumps(obj, ensure_ascii=False, sort_keys=True).",
             tests=[test("Ключи отсортированы", 'assert to_json({"b": 2, "a": 1}) == \'{"a": 1, "b": 2}\''),
                    test("Список", "assert to_json([1, 2]) == '[1, 2]'"),
                    test("Кириллица не экранируется", 'assert to_json({"name": "Анна"}) == \'{"name": "Анна"}\'')],
             required=r"json\.dumps", difficulty="MEDIUM", xp=110, gold=25,
             solution='import json\n\ndef to_json(obj):\n    return json.dumps(obj, ensure_ascii=False, sort_keys=True)\n\nprint(to_json({"b": 2, "a": 1}))'),
])

L4 = lesson("collections", "🗃️", "Counter, defaultdict, deque и namedtuple.", [
    H("ШАГ 4", "Коллекции", "🗃️"),
    T("Модуль <b>collections</b> даёт удобные контейнеры: <code>Counter</code> считает элементы, "
      "<code>defaultdict</code> создаёт значение по умолчанию, <code>deque</code> — очередь с быстрыми "
      "операциями с двух концов, <code>namedtuple</code> — кортеж с именами полей."),
    C("Четыре инструмента", 'from collections import Counter, defaultdict, deque, namedtuple\n\nc = Counter("мама")\nprint(c["м"])                 # 2\nprint(c.most_common(1))       # [("м", 2)]\n\ngroups = defaultdict(list)\ngroups["чёт"].append(2)\nprint(groups["нечёт"])        # []\n\nq = deque([1, 2])\nq.appendleft(0)\nprint(q.popleft())            # 0\n\nPoint = namedtuple("Point", "x y")\nprint(Point(3, 4).x)          # 3'),
    T("<code>Counter</code> возвращает 0 для отсутствующего элемента, а не KeyError. "
      "<code>defaultdict(list)</code> создаёт пустой список при первом обращении к новому ключу."),
    choice("Чему равно <code>Counter(\"мама\")[\"м\"]</code>?", ["1", "2", "4", "0"], 1,
           "Верно: буква «м» встречается дважды."),
    inp("С какой стороны добавляет элемент <code>deque.appendleft(x)</code>?", "слева",
        "Противоположность append.", accept=["слева", "left", "в начало"]),
    match("Соедини инструмент с его назначением:",
          ['Counter', 'defaultdict', 'deque', 'namedtuple'],
          ["подсчёт элементов", "словарь со значением по умолчанию", "очередь с двумя концами", "кортеж с именами полей"],
          [0, 1, 2, 3]),
    fill("Вставь класс для подсчёта частот:", 'from collections import ___\nc = Counter("abracadabra")\nprint(c.most_common(1))',
         "Counter", "Семь букв."),
    bugline("Код должен достать два элемента из очереди, но падает с IndexError. Найди строку с ошибкой.",
            'from collections import deque\n\nq = deque([1, 2])\nprint(q.popleft())\nprint(q.popleft())\nprint(q.popleft())', 6,
            "IndexError: pop from an empty deque",
            "Верно: в очереди было только два элемента, третий popleft лишний.",
            "Посчитай, сколько элементов добавлено и сколько раз вызывается popleft."),
    practice("Напиши функцию <code>top_words(text, n)</code>, которая возвращает список из <code>n</code> "
             "самых частых слов в виде пар <code>(слово, количество)</code>. Слова разделены пробелами.",
             'from collections import Counter\n\ndef top_words(text, n):\n    # верни n самых частых слов\n    pass\n\nprint(top_words("a b a c a b", 2))\n',
             "Counter(text.split()).most_common(n).",
             tests=[test("Топ-2", 'assert top_words("a b a c a b", 2) == [("a", 3), ("b", 2)]'),
                    test("Пустой текст", 'assert top_words("", 3) == []'),
                    test("Одно слово", 'assert top_words("a a b", 1) == [("a", 2)]')],
             required=r"Counter", difficulty="MEDIUM", xp=120, gold=30,
             solution='from collections import Counter\n\ndef top_words(text, n):\n    return Counter(text.split()).most_common(n)\n\nprint(top_words("a b a c a b", 2))'),
])

L5 = lesson("itertools и functools", "🧰", "Комбинации, цепочки и кэширование.", [
    H("ШАГ 5", "itertools и functools", "🧰"),
    T("<b>itertools</b> собирает комбинации и цепочки: <code>product</code> — все пары, "
      "<code>combinations</code> — наборы без повторов, <code>chain</code> — склеить последовательности. "
      "<b>functools</b> даёт <code>reduce</code> и <code>lru_cache</code> для мемоизации."),
    C("Комбинации и кэш", 'from itertools import combinations, product, chain\nfrom functools import reduce, lru_cache\n\nprint(list(combinations([1, 2, 3], 2)))\nprint(list(product([1, 2], "ab")))\nprint(list(chain([1, 2], [3])))\nprint(reduce(lambda a, b: a + b, [1, 2, 3, 4]))  # 10\n\n@lru_cache(maxsize=None)\ndef fib(n):\n    return n if n < 2 else fib(n - 1) + fib(n - 2)\n\nprint(fib(30))'),
    T("<code>combinations(xs, 2)</code> не учитывает порядок: <code>(1, 2)</code> и <code>(2, 1)</code> — "
      "одна пара. <code>product</code>, наоборот, перебирает все комбинации с повторами позиций."),
    choice("Сколько пар вернёт <code>list(combinations([1, 2, 3], 2))</code>?", ["2", "3", "6", "9"], 1,
           "Верно: (1,2), (1,3), (2,3) — три пары."),
    inp("Чему равно <code>reduce(lambda a, b: a + b, [1, 2, 3, 4])</code>?", "10", "Сложи все числа."),
    fill("Вставь функцию для набора без повторов:", 'from itertools import ___\nprint(list(combinations([1, 2], 2)))',
         "combinations", "Двенадцать букв."),
    parsons("Собери кэшированную функцию Фибоначчи:",
            ['from functools import lru_cache', '@lru_cache(maxsize=None)', 'def fib(n):',
             '    return n if n < 2 else fib(n - 1) + fib(n - 2)', 'print(fib(10))']),
    bugline("Код должен напечатать пары, но падает с IndexError. Найди строку с ошибкой.",
            'from itertools import product\n\npairs = list(product([1, 2], [3, 4]))\nprint(len(pairs))\nprint(pairs[4])', 5,
            "IndexError: list index out of range",
            "Верно: product из 2×2 даёт 4 пары с индексами 0–3.",
            "Посчитай количество пар."),
    practice("Напиши функцию <code>unique_pairs(xs)</code>, которая возвращает отсортированный список "
             "всех пар элементов без повторов. Используй <code>combinations</code>.",
             'from itertools import combinations\n\ndef unique_pairs(xs):\n    # верни отсортированные пары\n    pass\n\nprint(unique_pairs([1, 2, 3]))\n',
             "Сначала отсортируй элементы, затем combinations(xs, 2).",
             tests=[test("Три элемента → три пары",
                         'assert unique_pairs([1, 2, 3]) == [(1, 2), (1, 3), (2, 3)]'),
                    test("Один элемент → пусто", 'assert unique_pairs([1]) == []'),
                    test("Пустой список", 'assert unique_pairs([]) == []'),
                    test("Порядок не важен", 'assert unique_pairs([3, 1, 2]) == [(1, 2), (1, 3), (2, 3)]')],
             required=r"combinations", difficulty="MEDIUM", xp=120, gold=30,
             solution='from itertools import combinations\n\ndef unique_pairs(xs):\n    return list(combinations(sorted(xs), 2))\n\nprint(unique_pairs([1, 2, 3]))'),
    blitz("Финальный блиц по стандартной библиотеке.", [
        {"text": "вернёт 9.0", "code": "import math\nprint(math.sqrt(81))", "answer": True},
        {"text": "random.randint(1, 6) может вернуть 7", "answer": False},
        {"text": "json.loads превращает строку в Python-объект", "answer": True},
        {"text": "Counter подсчитывает количество элементов", "answer": True},
        {"text": "date(2026, 2, 30) — корректная дата", "answer": False},
        {"text": "combinations([1, 2], 2) вернёт [(1, 2)]", "answer": True},
        {"text": "reduce принимает функцию и последовательность", "answer": True},
        {"text": "math.floor(2.9) возвращает 3", "answer": False},
    ], seconds=45, pass_score=6,
        ok="Блиц пройден! Стандартная библиотека теперь под рукой.",
        err="Проверь math, random и collections — и попробуй снова."),
])

COURSE = course("Стандартная библиотека", "📚",
                "math, random, datetime, json, collections, itertools и functools — инструменты, которые уже есть в Python.",
                "MEDIUM", 6, [L1, L2, L3, L4, L5])
