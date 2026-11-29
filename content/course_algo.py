<<<<<<< HEAD
"""Курс IV — Алгоритмы и задачи (продвинутый)."""
from dsl import *

L1 = lesson("Поиск и подсчёт", "🔍", "Линейный и бинарный поиск, подсчёт частот, максимум без max().", [
    H("ГЛАВА I", "Найти иголку в стоге", "🔍"),
    T("Простейший поиск — перебрать все элементы (<b>линейный</b>, O(n)). Если данные отсортированы, работает "
      "<b>бинарный</b> поиск: делим пополам и отбрасываем половину — O(log n)."),
    C("Бинарный поиск", 'def bsearch(xs, target):\n    lo, hi = 0, len(xs) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if xs[mid] == target:\n            return mid\n        if xs[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n\nprint(bsearch([1, 3, 5, 7, 9], 7))  # 3'),
    choice("Сколько сравнений примерно нужно бинарному поиску в списке из 1024 элементов?", ["1024", "512", "10", "1"], 2,
           "Верно: log2(1024) = 10."),
    trace("Проследи поиск числа 7 в [1,3,5,7,9]:", 'lo=0, hi=4\nmid=(lo+hi)//2\n...',
          ["Шаг", "lo", "hi", "mid"], [["1", "0", "4", "2"], ["2", "3", "4", "3"]],
          "Верно: сначала середина 2, затем 3 — нашли."),
    inp("Что вернёт <code>[1,2,3].count(2)</code>?", "1", "count считает вхождения."),
    monster("ОКО-ИСКАТЕЛЬ", "👁️",
            "Напиши функцию <code>find_max(xs)</code>, которая возвращает максимальное число списка <b>без</b> встроенных "
            "<code>max()</code> и <code>sorted()</code>. Для пустого списка верни <code>None</code>.",
            'def find_max(xs):\n    # твой алгоритм\n    pass\n\nprint(find_max([3, 9, 2]))\n',
            "Заведи best = None, перебирай элементы циклом и обновляй best.",
            tests=[test("Обычный список", 'assert find_max([3, 9, 2]) == 9'),
                   test("Отрицательные", 'assert find_max([-5, -1, -7]) == -1'),
                   test("Один элемент", 'assert find_max([42]) == 42'),
                   test("Пустой список → None", 'assert find_max([]) is None')],
            forbidden=r"\bmax\s*\(|\bsorted\s*\(", required=r"def\s+find_max", difficulty="HARD", hp=240, xp=170, gold=50,
            solution='def find_max(xs):\n    best = None\n    for x in xs:\n        if best is None or x > best:\n            best = x\n    return best'),
])

L2 = lesson("Сортировки своими руками", "🫧", "Пузырьковая сортировка, сортировка по ключу и устойчивость.", [
    H("ГЛАВА II", "Навести порядок", "🫧"),
    T("<b>Пузырьковая сортировка</b> много раз проходит по списку и меняет местами соседние элементы, если они стоят неверно. "
      "Медленно (O(n²)), зато отлично показывает идею алгоритма."),
    C("Пузырёк", 'def bubble(xs):\n    a = xs[:]\n    for i in range(len(a)):\n        for j in range(len(a) - 1 - i):\n            if a[j] > a[j + 1]:\n                a[j], a[j + 1] = a[j + 1], a[j]\n    return a\n\nprint(bubble([5, 2, 9, 1]))'),
    T("В реальном коде используют <code>sorted(xs)</code> (новый список) или <code>xs.sort()</code> (меняет сам список). "
      "Параметр <code>key=</code> задаёт, по чему сортировать, <code>reverse=True</code> — по убыванию."),
    compare("sorted(xs)", "xs.sort()", "Главное отличие?",
            ["sorted возвращает новый список, sort меняет исходный и возвращает None", "Они одинаковые",
             "sort работает только с числами", "sorted медленнее в 100 раз"], 0),
    choice("Что вернёт <code>sorted(['bbb','a','cc'], key=len)</code>?", ["['a','cc','bbb']", "['bbb','cc','a']",
                                                                          "['a','bbb','cc']", "Ошибку"], 0,
=======
"""Курс IV — алгоритмы: поиск, сортировки, рекурсия и частоты."""
from dsl import *

L1 = lesson("Поиск и подсчёт", "🔍", "Линейный и бинарный поиск, подсчёт и максимум без max().", [
    H("ШАГ 1", "Поиск", "🔍"),
    T("Простейший поиск — перебрать все элементы: это <b>линейный поиск</b>, O(n). "
      "Если данные отсортированы, работает <b>бинарный поиск</b>: делим диапазон пополам и отбрасываем половину — O(log n)."),
    C("Бинарный поиск", 'def bsearch(xs, target):\n    lo, hi = 0, len(xs) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if xs[mid] == target:\n            return mid\n        if xs[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n\nprint(bsearch([1, 3, 5, 7, 9], 7))  # 3'),
    choice("Сколько сравнений примерно нужно бинарному поиску в списке из 1024 элементов?",
           ["1024", "512", "10", "1"], 2, "Верно: log2(1024) = 10."),
    trace("Проследи поиск числа 7 в [1, 3, 5, 7, 9]:", 'lo = 0\nhi = 4\nmid = (lo + hi) // 2\n...',
          ["Шаг", "lo", "hi", "mid"], [["1", "0", "4", "2"], ["2", "3", "4", "3"]],
          "Верно: сначала середина 2, затем 3."),
    inp("Что вернёт <code>[1, 2, 3].count(2)</code>?", "1", "count считает вхождения."),
    practice("Напиши функцию <code>find_max(xs)</code>, которая возвращает максимальное число списка "
             "<b>без</b> встроенных <code>max()</code> и <code>sorted()</code>. Для пустого списка верни <code>None</code>.",
             'def find_max(xs):\n    # твой алгоритм\n    pass\n\nprint(find_max([3, 9, 2]))\n',
             "Заведи best = None, перебирай элементы и обновляй best.",
             tests=[test("Обычный список", 'assert find_max([3, 9, 2]) == 9'),
                    test("Отрицательные числа", 'assert find_max([-5, -1, -7]) == -1'),
                    test("Один элемент", 'assert find_max([42]) == 42'),
                    test("Пустой список → None", 'assert find_max([]) is None')],
             forbidden=r"\bmax\s*\(|\bsorted\s*\(", required=r"def\s+find_max",
             difficulty="HARD", xp=120, gold=30,
             solution='def find_max(xs):\n    best = None\n    for x in xs:\n        if best is None or x > best:\n            best = x\n    return best'),
])

L2 = lesson("Сортировки", "📊", "Пузырьковая сортировка и встроенная сортировка по ключу.", [
    H("ШАГ 2", "Сортировка", "📊"),
    T("<b>Пузырьковая сортировка</b> многократно проходит по списку и меняет соседние элементы, если они стоят "
      "в неправильном порядке. Сложность O(n²), зато алгоритм хорошо показывает идею сортировки."),
    C("Пузырёк", 'def bubble(xs):\n    a = xs[:]\n    for i in range(len(a)):\n        for j in range(len(a) - 1 - i):\n            if a[j] > a[j + 1]:\n                a[j], a[j + 1] = a[j + 1], a[j]\n    return a\n\nprint(bubble([5, 2, 9, 1]))'),
    T("В обычном коде используют <code>sorted(xs)</code> (новый список) или <code>xs.sort()</code> "
      "(меняет исходный список). Параметр <code>key=</code> задаёт ключ сортировки, "
      "<code>reverse=True</code> — порядок по убыванию."),
    compare("sorted(xs)", "xs.sort()", "Главное отличие?",
            ["sorted возвращает новый список, sort меняет исходный и возвращает None",
             "Они одинаковые", "sort работает только с числами", "sorted всегда медленнее"], 0),
    choice("Что вернёт <code>sorted(['bbb', 'a', 'cc'], key=len)</code>?",
           ["['a', 'cc', 'bbb']", "['bbb', 'cc', 'a']", "['a', 'bbb', 'cc']", "Ошибку"], 0,
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
           "Верно: сортировка по длине строки."),
    whatif("a = [3, 1, 2]\nb = a.sort()\nprint(b)", "a = [3, 1, 2]\nb = sorted(a)\nprint(b)",
           "Что напечатает изменённый код?", ["None", "[1, 2, 3]", "[3, 1, 2]", "Ошибку"], 1,
           "Верно: sorted возвращает новый отсортированный список."),
<<<<<<< HEAD
    monster("ХАОС-СОРТИРОВЩИК", "🌀",
            "Напиши функцию <code>sort_desc(xs)</code>, которая возвращает новый список, отсортированный по убыванию, "
            "не изменяя исходный. Реализуй сортировку сам (без sorted/sort).",
            'def sort_desc(xs):\n    # сортировка по убыванию\n    pass\n\nprint(sort_desc([3, 1, 2]))\n',
            "Скопируй список (a = xs[:]) и пузырьком меняй соседние, если a[j] < a[j+1].",
            tests=[test("По убыванию", 'assert sort_desc([3, 1, 2]) == [3, 2, 1]'),
                   test("Исходный не изменён", 'src = [3, 1, 2]; sort_desc(src); assert src == [3, 1, 2], "нельзя менять исходный список"'),
                   test("Пустой список", 'assert sort_desc([]) == []'),
                   test("Повторы", 'assert sort_desc([2, 2, 1]) == [2, 2, 1]')],
            forbidden=r"\bsorted\s*\(|\.sort\s*\(", required=r"def\s+sort_desc", difficulty="HARD", hp=260, xp=190, gold=55,
            solution='def sort_desc(xs):\n    a = xs[:]\n    for i in range(len(a)):\n        for j in range(len(a) - 1 - i):\n            if a[j] < a[j + 1]:\n                a[j], a[j + 1] = a[j + 1], a[j]\n    return a'),
])

L3 = lesson("Рекурсия и словари частот", "🌀", "Факториал, Фибоначчи и подсчёт символов — классика собеседований.", [
    H("ГЛАВА III", "Заклинание зовёт себя", "🌀"),
    T("<b>Рекурсия</b> — функция вызывает саму себя. Обязательны <b>базовый случай</b> (когда останавливаться) "
      "и шаг, приближающий к нему, иначе получишь <code>RecursionError</code>."),
    C("Факториал и частоты", 'def fact(n):\n    if n <= 1:          # базовый случай\n        return 1\n    return n * fact(n - 1)\n\nprint(fact(5))   # 120\n\ndef freq(text):\n    d = {}\n    for ch in text:\n        d[ch] = d.get(ch, 0) + 1\n    return d\n\nprint(freq("мама"))'),
    choice("Что случится с рекурсией без базового случая?", ["Вернёт 0", "RecursionError", "Зависнет навсегда", "Вернёт None"], 1,
           "Верно: Python ограничивает глубину рекурсии."),
    inp("Чему равно <code>fact(4)</code> для функции из примера?", "24", "4*3*2*1."),
    fill("Вставь базовый случай факториала:", 'def fact(n):\n    if n <= 1:\n        return ___\n    return n * fact(n - 1)', "1",
         "Факториал 0 и 1 равен одному."),
    parsons("Собери функцию подсчёта символов:",
            ['def freq(text):', '    d = {}', '    for ch in text:', '        d[ch] = d.get(ch, 0) + 1', '    return d']),
    monster("РЕКУРСИВНЫЙ ФАНТОМ", "🌀",
            "Напиши рекурсивную функцию <code>fib(n)</code>: fib(0)=0, fib(1)=1, дальше сумма двух предыдущих. "
            "Напечатай <code>fib(10)</code>.",
            'def fib(n):\n    # база + рекурсия\n    pass\n\nprint(fib(10))\n',
            "if n < 2: return n; return fib(n-1) + fib(n-2)",
            tests=[test("fib(0) = 0", 'assert fib(0) == 0'),
                   test("fib(1) = 1", 'assert fib(1) == 1'),
                   test("fib(10) = 55", 'assert fib(10) == 55'),
                   test("fib(15) = 610", 'assert fib(15) == 610')],
            required=r"def\s+fib[\s\S]*fib\s*\(", difficulty="HARD", hp=300, xp=220, gold=70,
            solution='def fib(n):\n    if n < 2:\n        return n\n    return fib(n - 1) + fib(n - 2)\n\nprint(fib(10))'),
])

COURSE = course("Алгоритмы и задачи", "⚔️",
                "Поиск, сортировки и рекурсия своими руками. Для тех, кто уже уверенно пишет код.",
=======
    practice("Напиши функцию <code>sort_desc(xs)</code>, которая возвращает новый список, отсортированный "
             "по убыванию, не изменяя исходный. Реализуй сортировку самостоятельно, без <code>sorted</code> и <code>sort</code>.",
             'def sort_desc(xs):\n    # сортировка по убыванию\n    pass\n\nprint(sort_desc([3, 1, 2]))\n',
             "Скопируй список (a = xs[:]) и пузырьком меняй соседние элементы, если a[j] < a[j+1].",
             tests=[test("По убыванию", 'assert sort_desc([3, 1, 2]) == [3, 2, 1]'),
                    test("Исходный не изменён", 'src = [3, 1, 2]; sort_desc(src); assert src == [3, 1, 2]'),
                    test("Пустой список", 'assert sort_desc([]) == []'),
                    test("Повторы", 'assert sort_desc([2, 2, 1]) == [2, 2, 1]')],
             forbidden=r"\bsorted\s*\(|\.sort\s*\(", required=r"def\s+sort_desc",
             difficulty="HARD", xp=140, gold=35,
             solution='def sort_desc(xs):\n    a = xs[:]\n    for i in range(len(a)):\n        for j in range(len(a) - 1 - i):\n            if a[j] < a[j + 1]:\n                a[j], a[j + 1] = a[j + 1], a[j]\n    return a'),
])

L3 = lesson("Рекурсия и частоты", "🌀", "Базовый случай, факториал, Фибоначчи и подсчёт символов.", [
    H("ШАГ 3", "Рекурсия", "🌀"),
    T("<b>Рекурсия</b> — функция вызывает саму себя. Нужны <b>базовый случай</b> (когда остановиться) "
      "и шаг, который приближает к нему, иначе возникнет <code>RecursionError</code>."),
    C("Факториал и частоты", 'def fact(n):\n    if n <= 1:          # базовый случай\n        return 1\n    return n * fact(n - 1)\n\nprint(fact(5))   # 120\n\ndef freq(text):\n    d = {}\n    for ch in text:\n        d[ch] = d.get(ch, 0) + 1\n    return d\n\nprint(freq("мама"))'),
    choice("Что случится с рекурсией без базового случая?",
           ["Вернёт 0", "RecursionError", "Зависнет навсегда", "Вернёт None"], 1,
           "Верно: Python ограничивает глубину рекурсии."),
    inp("Чему равно <code>fact(4)</code> для функции из примера?", "24", "4 · 3 · 2 · 1."),
    fill("Вставь базовый случай факториала:", 'def fact(n):\n    if n <= 1:\n        return ___\n    return n * fact(n - 1)',
         "1", "Факториал 0 и 1 равен единице."),
    parsons("Собери функцию подсчёта символов:",
            ['def freq(text):', '    d = {}', '    for ch in text:', '        d[ch] = d.get(ch, 0) + 1', '    return d']),
    practice("Напиши рекурсивную функцию <code>fib(n)</code>: fib(0) = 0, fib(1) = 1, "
             "каждое следующее значение — сумма двух предыдущих. Напечатай <code>fib(10)</code>.",
             'def fib(n):\n    # базовый случай и рекурсия\n    pass\n\nprint(fib(10))\n',
             "if n < 2: return n; return fib(n - 1) + fib(n - 2)",
             tests=[test("fib(0) = 0", 'assert fib(0) == 0'),
                    test("fib(1) = 1", 'assert fib(1) == 1'),
                    test("fib(10) = 55", 'assert fib(10) == 55'),
                    test("fib(15) = 610", 'assert fib(15) == 610')],
             required=r"def\s+fib[\s\S]*fib\s*\(", difficulty="HARD", xp=160, gold=40,
             solution='def fib(n):\n    if n < 2:\n        return n\n    return fib(n - 1) + fib(n - 2)\n\nprint(fib(10))'),
])

COURSE = course("Алгоритмы", "🔍",
                "Поиск, сортировки и рекурсия. Для тех, кто уже уверенно пишет код.",
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
                "HARD", 8, [L1, L2, L3])
