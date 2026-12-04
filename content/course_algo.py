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
    stdout("Собери вывод программы по порядку.",
           'xs = [1, 3, 5, 7, 9]\nprint(xs[2])\nprint(len(xs) - 1)\nprint(xs[-1] - xs[0])',
           ["5", "4", "8", "7"], [0, 1, 2],
           "Верно: 5, 4 и 8.", "Индексы начинаются с нуля, [-1] — последний элемент."),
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
           "Верно: сортировка по длине строки."),
    whatif("a = [3, 1, 2]\nb = a.sort()\nprint(b)", "a = [3, 1, 2]\nb = sorted(a)\nprint(b)",
           "Что напечатает изменённый код?", ["None", "[1, 2, 3]", "[3, 1, 2]", "Ошибку"], 1,
           "Верно: sorted возвращает новый отсортированный список."),
    bugline("Сортировка по возрастанию не работает: вывод получился [3, 2, 1]. Найди строку с ошибкой.",
            'a = [3, 1, 2]\nfor i in range(len(a)):\n    for j in range(len(a) - 1 - i):\n        if a[j] < a[j + 1]:\n            a[j], a[j + 1] = a[j + 1], a[j]\nprint(a)', 4,
            "Вывод: [3, 2, 1], ожидалось [1, 2, 3]",
            "Верно: для возрастания меняем пары, когда a[j] > a[j + 1].",
            "Сравнение стоит не в ту сторону."),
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
    expr("Собери выражение, которое считает <b>2 · 3 · 4</b> и даёт <b>24</b>.",
         ["2", "3", "4", "*", "*"], 24, [0, 3, 1, 4, 2],
         "Верно: 2 * 3 * 4 = 24.", "Все три числа перемножаются."),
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
    blitz("Финальный блиц по алгоритмам: рекурсия и сложность.", [
        {"text": "У рекурсии должен быть базовый случай", "answer": True},
        {"text": "Без базового случая рекурсия может уйти в бесконечность", "answer": True},
        {"text": "fact(3) равно 6", "code": "def fact(n):\n    return 1 if n <= 1 else n * fact(n - 1)", "answer": True},
        {"text": "Рекурсия всегда быстрее цикла", "answer": False},
        {"text": "Словарь удобен для подсчёта частот", "answer": True},
        {"text": "fib(0) равно 1", "answer": False},
        {"text": "Сортировка пузырьком обычно работает за O(n²)", "answer": True},
        {"text": "выведет [1, 2, 3]", "code": "print(sorted([3, 1, 2]))", "answer": True},
    ], seconds=45, pass_score=6,
        ok="Блиц пройден! Алгоритмическое мышление прокачано.",
        err="Вспомни базовый случай и сложность сортировок — и попробуй снова."),
])

COURSE = course("Алгоритмы", "🔍",
                "Поиск, сортировки и рекурсия. Для тех, кто уже уверенно пишет код.",
                "HARD", 8, [L1, L2, L3])
