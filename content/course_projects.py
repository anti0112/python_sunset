"""Курс VII — мини-проекты: собираем небольшие программы из изученного."""
from dsl import *

L1 = lesson("Копилка", "🐷", "Функции, циклы и сложный процент.", [
    H("ШАГ 1", "Проект: копилка", "🐷"),
    T("Мини-проект начинается с вопроса: <b>что на входе и что на выходе</b>. Копилка получает стартовую сумму, "
      "ежемесячное пополнение, срок и ставку, а возвращает итоговый баланс. Каждый шаг оформляем отдельной "
      "функцией — так программу проще проверять и менять."),
    C("Рост вклада", 'def deposit(amount, monthly, months, rate):\n    for _ in range(months):\n        amount = amount * (1 + rate / 100 / 12) + monthly\n    return round(amount, 2)\n\nprint(deposit(1000, 0, 12, 12))   # 1126.83\nprint(deposit(0, 100, 12, 0))     # 1200.0'),
    T("Ставка указана в процентах годовых, поэтому <code>rate / 100 / 12</code> — это месячная доля. "
      "<code>round(value, 2)</code> оставляет две цифры после запятой, чтобы не показывать длинные дроби."),
    choice("Что означает <code>rate / 100 / 12</code> при годовой ставке?",
           ["Месячную ставку", "Годовую ставку", "Налог", "Прибыль за весь срок"], 0,
           "Верно: проценты делим на 100 и на 12 месяцев."),
    parsons("Собери цикл роста вклада:",
            ['def grow(amount, months):', '    for _ in range(months):', '        amount *= 1.01',
             '    return round(amount, 2)']),
    canvas("Нарисуй диаграмму роста вклада: четыре столбика высотой <b>20, 40, 60, 80</b>. "
           "Первый столбик начинается в <code>x=40</code>, ширина <code>40</code>, шаг <code>60</code>, "
           "нижний край на <code>y=180</code>. Цвета по порядку: <code>coral</code>, <code>yellow</code>, "
           "<code>mint</code>, <code>blue</code>. Используй цикл <code>for</code>.",
           'heights = [20, 40, 60, 80]\ncolors = ["coral", "yellow", "mint", "blue"]\n\n# нарисуй столбики циклом\n',
           [{"op": "rect", "x": 40, "y": 160, "w": 40, "h": 20, "color": "coral"},
            {"op": "rect", "x": 100, "y": 140, "w": 40, "h": 40, "color": "yellow"},
            {"op": "rect", "x": 160, "y": 120, "w": 40, "h": 60, "color": "mint"},
            {"op": "rect", "x": 220, "y": 100, "w": 40, "h": 80, "color": "blue"}],
           hint="Высота i-го столбика heights[i], а верх — 180 - heights[i].",
           required=r"for\s+", difficulty="MEDIUM", xp=90, gold=20,
           ok="Диаграмма роста готова!", err="Проверь высоты, координаты и цвета столбиков.",
           solution='heights = [20, 40, 60, 80]\ncolors = ["coral", "yellow", "mint", "blue"]\nfor i in range(4):\n    rect(40 + i * 60, 180 - heights[i], 40, heights[i], colors[i])'),
    practice("Напиши функцию <code>deposit(amount, monthly, years, rate)</code>: каждый месяц к сумме "
             "добавляется пополнение, а затем начисляется <code>rate / 100 / 12</code> процентов. "
             "Верни итог, округлённый до двух знаков.",
             'def deposit(amount, monthly, years, rate):\n    # месяцы, проценты и пополнение\n    pass\n\nprint(deposit(1000, 0, 1, 12))\n',
             "Цикл по years * 12 месяцам: amount = amount * (1 + rate / 100 / 12) + monthly.",
             tests=[test("1000 под 12% на год", 'assert deposit(1000, 0, 1, 12) == 1126.83'),
                    test("Только пополнения", 'assert deposit(0, 100, 1, 0) == 1200.0'),
                    test("Нулевой срок", 'assert deposit(100, 0, 0, 50) == 100.0'),
                    test("Два года по 100", 'assert deposit(1000, 100, 2, 0) == 3400.0')],
             required=r"def\s+deposit", difficulty="HARD", xp=130, gold=30,
             solution='def deposit(amount, monthly, years, rate):\n    for _ in range(years * 12):\n        amount = amount * (1 + rate / 100 / 12) + monthly\n    return round(amount, 2)\n\nprint(deposit(1000, 0, 1, 12))'),
])

L2 = lesson("Анализ текста", "📊", "Считаем слова и находим самое частое.", [
    H("ШАГ 2", "Проект: анализ текста", "📊"),
    T("Чтобы проанализировать текст, его приводят к единому виду: <code>lower()</code> убирает разницу "
      "между заглавными и строчными, <code>split()</code> делит на слова. Затем <code>Counter</code> "
      "считает частоты, а <code>most_common()</code> сортирует их по убыванию."),
    C("Частотный анализ", 'from collections import Counter\n\ntext = "Python это просто Python"\nwords = text.lower().split()\ncounts = Counter(words)\nprint(counts.most_common(2))   # [("python", 2), ("это", 1)]\nprint(len(words), len(counts))'),
    T("<code>len(words)</code> — сколько всего слов, <code>len(counts)</code> — сколько уникальных. "
      "У <code>most_common(1)</code> результат — список пар, поэтому самое частое слово достаётся "
      "через <code>[0][0]</code>."),
    choice("Зачем вызывать <code>lower()</code> перед подсчётом слов?",
           ["Чтобы ускорить Counter", "Чтобы «Python» и «python» считались одним словом",
            "Чтобы удалить пробелы", "Чтобы отсортировать слова"], 1,
           "Верно: регистр не должен раздваивать слово."),
    inp("Сколько слов в строке <code>\"Привет, мир!\".split()</code>?", "2", "split() делит по пробелам."),
    multi("Какие шаги полезны при анализе текста?",
          ["Привести текст к нижнему регистру", "Разбить текст на слова", "Посчитать частоты через Counter",
           "Удалить все гласные"], [0, 1, 2], "Верно: гласные удалять не нужно."),
    parsons("Собери подсчёт частот слов:",
            ['from collections import Counter', 'text = "Python это просто Python"',
             'words = text.lower().split()', 'counts = Counter(words)', 'print(counts.most_common(2))']),
    bugline("Код должен взять самое частое слово, но падает с IndexError. Найди строку с ошибкой.",
            'from collections import Counter\nwords = "a b a".split()\ncounts = Counter(words)\nprint(counts.most_common()[5])', 4,
            "IndexError: list index out of range",
            "Верно: most_common() вернул только два элемента, индекса 5 нет.",
            "Посчитай, сколько уникальных слов в строке."),
    practice("Напиши функцию <code>word_stats(text)</code>, которая возвращает словарь с ключами "
             "<code>words</code> (всего слов), <code>unique</code> (уникальных) и <code>top</code> "
             "(самое частое слово в нижнем регистре). Для пустого текста top — пустая строка.",
             'from collections import Counter\n\ndef word_stats(text):\n    # верни words, unique и top\n    pass\n\nprint(word_stats("a b a"))\n',
             "words = text.lower().split(); counts = Counter(words); top = counts.most_common(1)[0][0] if words else \"\".",
             tests=[test("a b a", 'assert word_stats("a b a") == {"words": 3, "unique": 2, "top": "a"}'),
                    test("Пустой текст", 'assert word_stats("") == {"words": 0, "unique": 0, "top": ""}'),
                    test("Регистр не важен", 'assert word_stats("Привет привет мир") == {"words": 3, "unique": 2, "top": "привет"}')],
             required=r"Counter", difficulty="HARD", xp=140, gold=35,
             solution='from collections import Counter\n\ndef word_stats(text):\n    words = text.lower().split()\n    counts = Counter(words)\n    top = counts.most_common(1)[0][0] if words else ""\n    return {"words": len(words), "unique": len(counts), "top": top}\n\nprint(word_stats("a b a"))'),
])

L3 = lesson("Телефонный справочник", "📞", "Словарь как маленькая база данных.", [
    H("ШАГ 3", "Проект: справочник", "📞"),
    T("Справочник удобно хранить в словаре: имя — ключ, телефон — значение. "
      "Добавление и обновление делаются одной строкой <code>contacts[name] = phone</code>, "
      "а безопасное чтение — через <code>get(name, \"нет\")</code>, чтобы не получить KeyError."),
    C("Контакты", 'contacts = {"Анна": "123"}\ncontacts["Борис"] = "456"      # добавить\ncontacts["Анна"] = "789"       # обновить\nprint(contacts["Анна"])          # 789\nprint(contacts.get("Игорь", "нет"))  # нет\nprint(len(contacts))             # 2\n\ndel contacts["Борис"]\nprint("Борис" in contacts)       # False'),
    T("Проверка <code>name in contacts</code> не создаёт ошибку и показывает, есть ли ключ. "
      "Удаление — <code>del contacts[name]</code> или <code>contacts.pop(name, None)</code>."),
    choice("Как безопасно получить телефон, если имя может отсутствовать?",
           ["contacts[name]", "contacts.get(name, \"нет\")", "contacts[name] or 0", "contacts.index(name)"], 1,
           "Верно: get возвращает запасное значение."),
    fill("Вставь операцию, которая добавляет новый контакт:",
         'contacts = {}\ncontacts[___] = "123"', "name", "Ключом служит имя."),
    parsons("Собери добавление и безопасное чтение:",
            ['contacts = {"Анна": "123"}', 'contacts["Борис"] = "456"',
             'phone = contacts.get("Игорь", "нет")', 'print(phone)']),
    bugline("Код должен показать телефон, но падает с KeyError. Найди строку с ошибкой.",
            'contacts = {"Анна": "123"}\nprint(contacts["Борис"])', 2,
            "KeyError: 'Борис'",
            "Верно: ключа «Борис» в словаре нет — нужен get().",
            "Проверь, какие ключи реально есть в словаре."),
    stdout("Собери вывод программы по порядку.",
           'contacts = {"Анна": "123"}\ncontacts["Борис"] = "456"\ncontacts["Анна"] = "789"\nprint(len(contacts))\nprint(contacts["Анна"])',
           ["2", "789", "3", "123"], [0, 1],
           "Верно: контактов два, а телефон Анны обновился.",
           "Повторная запись по ключу заменяет значение."),
    practice("Напиши функцию <code>find_phone(contacts, name)</code>, которая возвращает телефон "
             "по имени или строку <code>\"нет\"</code>, если контакта нет.",
             'def find_phone(contacts, name):\n    # верни телефон или "нет"\n    pass\n\nprint(find_phone({"Анна": "123"}, "Анна"))\n',
             "Используй contacts.get(name, \"нет\").",
             tests=[test("Существующий контакт", 'assert find_phone({"Анна": "123"}, "Анна") == "123"'),
                    test("Пустой словарь", 'assert find_phone({}, "Борис") == "нет"'),
                    test("Неизвестное имя", 'assert find_phone({"a": "1"}, "b") == "нет"')],
             required=r"\.get\s*\(", difficulty="HARD", xp=130, gold=30,
             solution='def find_phone(contacts, name):\n    return contacts.get(name, "нет")\n\nprint(find_phone({"Анна": "123"}, "Анна"))'),
])

L4 = lesson("Мини-игра: угадай число", "🎯", "Случайность, цикл и счёт попыток.", [
    H("ШАГ 4", "Проект: угадай число", "🎯"),
    T("В игре «угадай число» компьютер загадывает число, а игрок пробует варианты. "
      "Нужны случайное число, цикл по попыткам и счётчик. Чтобы игра была воспроизводимой, "
      "перед генерацией вызывают <code>random.seed(n)</code>."),
    C("Каркас игры", 'import random\n\nrandom.seed(42)\nsecret = random.randint(1, 10)\nattempts = 0\nfor guess in [3, 7, 9]:\n    attempts += 1\n    if guess == secret:\n        print("Угадал за", attempts)\n        break\nelse:\n    print("Не угадал")'),
    T("Конструкция <code>for ... else</code> выполняет <code>else</code>, только если цикл не прервался "
      "через <code>break</code>. Это удобно для игр: дошли до конца попыток — значит, не угадали."),
    choice("Зачем нужен <code>random.seed(n)</code> в тестах игры?",
           ["Чтобы числа были больше", "Чтобы последовательность была воспроизводимой",
            "Чтобы отключить random", "Чтобы ускорить цикл"], 1,
           "Верно: одинаковый seed даёт одинаковые числа."),
    inp("Сколько значений может выдать <code>random.randint(1, 10)</code>?", "10",
        "Обе границы включены."),
    parsons("Собери генерацию секретного числа:",
            ['import random', 'random.seed(1)', 'secret = random.randint(1, 10)', 'print(secret)']),
    bugline("Код должен напечатать число, но падает с TypeError. Найди строку с ошибкой.",
            'import random\nsecret = random.randint(1, 10)\nprint(secret[0])', 3,
            "TypeError: 'int' object is not subscriptable",
            "Верно: randint возвращает число, а не список — индексы к нему не применяются.",
            "Проверь, что возвращает randint."),
    practice("Напиши функцию <code>guess_game(secret, guesses)</code>: она возвращает номер попытки, "
             "на которой угадали число, или <code>-1</code>, если попытки закончились. Нумерация с 1.",
             'def guess_game(secret, guesses):\n    # верни номер попытки или -1\n    pass\n\nprint(guess_game(5, [1, 3, 5]))\n',
             "Перебирай enumerate(guesses, start=1) и возвращай i при совпадении.",
             tests=[test("Угадали со второй попытки", 'assert guess_game(5, [1, 5]) == 2'),
                    test("Не угадали", 'assert guess_game(5, [1, 2]) == -1'),
                    test("С первой попытки", 'assert guess_game(1, [1]) == 1'),
                    test("Пустой список", 'assert guess_game(7, []) == -1')],
             required=r"def\s+guess_game", difficulty="HARD", xp=140, gold=35,
             solution='def guess_game(secret, guesses):\n    for i, guess in enumerate(guesses, start=1):\n        if guess == secret:\n            return i\n    return -1\n\nprint(guess_game(5, [1, 3, 5]))'),
    blitz("Финальный блиц по мини-проектам.", [
        {"text": "Функция должна делать одну понятную вещь", "answer": True},
        {"text": "random.seed делает случайность воспроизводимой", "answer": True},
        {"text": "dict хранит пары ключ — значение", "answer": True},
        {"text": "Counter удобен для подсчёта частот", "answer": True},
        {"text": "round всегда математически округляет вверх", "answer": False},
        {"text": "while подходит для игры до победы", "answer": True},
        {"text": "contacts[name] вернёт None, если ключа нет", "answer": False},
        {"text": "enumerate даёт индекс и значение", "answer": True},
    ], seconds=45, pass_score=6,
        ok="Блиц пройден! Ты собрал четыре мини-проекта.",
        err="Повтори словари, Counter и random — и попробуй снова."),
])

COURSE = course("Мини-проекты", "🚀",
                "Копилка, анализ текста, телефонный справочник и игра. Собираем программы из функций, циклов и словарей.",
                "HARD", 10, [L1, L2, L3, L4])
