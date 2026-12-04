"""Курс III — функции и ООП."""
from dsl import *

L1 = lesson("Функции", "🔧", "Объявление, аргументы, return и область видимости.", [
    H("ШАГ 1", "Функции", "🔧"),
    T("<b>Функция</b> — именованный блок кода, который можно вызывать многократно. Объявление начинается "
      "со слова <code>def</code>, результат возвращается через <code>return</code>. "
      "Если return нет, функция возвращает <code>None</code>."),
    C("Пример функции", 'def area(width, height=1):\n    return width * height\n\nprint(area(4, 5))    # 20\nprint(area(4))       # 4\nprint(area(width=3, height=2))  # 6'),
    T("Переменные внутри функции <b>локальные</b>: снаружи они недоступны. "
      "Параметры со значением по умолчанию можно не передавать."),
    choice("Что вернёт функция без <code>return</code>?", ["0", "None", "Пустую строку", "Ошибку"], 1,
           "Верно: по умолчанию возвращается None."),
    fill("Вставь ключевое слово объявления функции:", '___ double(x):\n    return x * 2', "def", "Три буквы."),
    fix('def double(x)\n    return x * 2', "Найди ошибку:",
        ["Не хватает двоеточия после скобок", "Нужно слово function", "return должен быть внутри скобок",
         "Нужна точка с запятой в конце"], 0,
        "Верно: после заголовка функции ставится двоеточие."),
    inp("Что выведет код?<br><code>def f(x):<br>&nbsp;&nbsp;return x * 3<br>print(f(f(2)))</code>", "18",
        "f(2) = 6, затем f(6) = 18."),
    stdout("Собери вывод программы по порядку.",
           'def double(x):\n    return x * 2\n\nprint(double(3))\nprint(double(double(2)))',
           ["6", "8", "4", "7"], [0, 1],
           "Верно: double(3) = 6, double(double(2)) = 8.",
           "Сначала внутренний вызов, затем внешний."),
    match("Соедини термин со значением:", ["def", "return", "аргумент", "локальная переменная"],
          ["объявление функции", "вернуть результат", "входное значение", "существует только внутри функции"], [0, 1, 2, 3]),
    practice("Напиши функцию <code>area(width, height)</code>, которая возвращает площадь прямоугольника. "
             "Вызови её для 4 и 5 и напечатай результат.",
             '# определи функцию area\n\n\nprint(area(4, 5))\n',
             "def area(width, height): return width * height",
             tests=[test("area(4, 5) = 20", 'assert area(4, 5) == 20, f"получилось {area(4, 5)}"'),
                    test("area(0, 5) = 0", 'assert area(0, 5) == 0'),
                    test("area(3, 7) = 21", 'assert area(3, 7) == 21')],
             required=r"def\s+area", difficulty="MEDIUM", xp=80, gold=20,
             solution='def area(width, height):\n    return width * height\n\nprint(area(4, 5))'),
])

L2 = lesson("*args и **kwargs", "🎛️", "Функции с произвольным числом аргументов.", [
    H("ШАГ 2", "Гибкие аргументы", "🎛️"),
    T("<code>*args</code> собирает лишние позиционные аргументы в кортеж, <code>**kwargs</code> — "
      "именованные аргументы в словарь. Звёздочка при вызове, наоборот, распаковывает коллекцию."),
    C("Пример", 'def total(*numbers, **options):\n    print("Числа:", numbers)\n    print("Опции:", options)\n    return sum(numbers)\n\nprint(total(1, 2, 3, verbose=True))\n\nnums = [4, 5]\nprint(total(*nums))'),
    choice("Что напечатает <code>def f(*a): print(type(a))</code> при вызове <code>f(1, 2)</code>?",
           ["<class 'list'>", "<class 'tuple'>", "<class 'dict'>", "<class 'int'>"], 1,
           "Верно: *args — это кортеж."),
    multi("Отметь верные утверждения:",
          ["**kwargs собирает именованные аргументы в словарь",
           "*args можно назвать любым именем, важны звёздочки",
           "Аргументы по умолчанию идут перед обязательными",
           "f(*[1, 2]) равносильно f(1, 2)"], [0, 1, 3],
          "Верно: аргументы по умолчанию ставятся после обязательных."),
    whatif('def f(a, b=2):\n    return a + b\nprint(f(1))', 'def f(a, b=2):\n    return a + b\nprint(f(1, b=10))',
           "Что выведет новый код?", ["3", "11", "12", "Ошибку"], 1, "1 + 10 = 11."),
    expr("Функция <code>total(*numbers)</code> складывает аргументы. Собери выражение для вызова "
         "<code>total(1, 2, 3)</code> — результат должен быть <b>6</b>.",
         ["1", "2", "3", "+", "+"], 6, [0, 3, 1, 4, 2],
         "Верно: 1 + 2 + 3 = 6.", "Складывай все три числа."),
    practice("Напиши функцию <code>total(*numbers)</code>, которая возвращает сумму всех переданных чисел. "
             "Без аргументов функция должна вернуть 0. Напечатай <code>total(3, 5, 7)</code>.",
             '# функция с *args\n\n\nprint(total(3, 5, 7))\n',
             "def total(*numbers): return sum(numbers)",
             tests=[test("total(3, 5, 7) = 15", 'assert total(3, 5, 7) == 15'),
                    test("Без аргументов = 0", 'assert total() == 0, "без аргументов должен быть 0"'),
                    test("Один аргумент", 'assert total(42) == 42')],
             required=r"def\s+total\s*\(\s*\*", difficulty="HARD", xp=100, gold=25,
             solution='def total(*numbers):\n    return sum(numbers)\n\nprint(total(3, 5, 7))'),
])

L3 = lesson("Классы и объекты", "🏗️", "class, __init__, self, атрибуты и методы.", [
    H("ШАГ 3", "Классы", "🏗️"),
    T("<b>Класс</b> — шаблон, <b>объект</b> — экземпляр этого шаблона. Метод <code>__init__</code> вызывается "
      "при создании объекта и задаёт атрибуты. Первый параметр методов — <code>self</code>, ссылка на объект."),
    C("Класс Book", 'class Book:\n    def __init__(self, title, pages):\n        self.title = title\n        self.pages = pages\n\n    def info(self):\n        return f"{self.title}, {self.pages} страниц"\n\nbook = Book("Python", 320)\nprint(book.title)\nprint(book.info())'),
    choice("Зачем нужен <code>self</code>?", ["Для ускорения программы", "Это ссылка на конкретный объект",
                                              "Это обязательное имя класса", "Для импорта модуля"], 1,
           "Верно: self — сам объект, у которого вызван метод."),
    hotspot("Выдели конструктор класса:", 'def __init__(self, title):',
            [("def ", False), ("__init__", True), ("(self, title):", False)],
            "__init__ вызывается при создании объекта.", "Ищи метод с двойными подчёркиваниями."),
    parsons("Собери класс и создание объекта:",
            ['class Book:', '    def __init__(self, title):', '        self.title = title',
             'book = Book("Python")', 'print(book.title)']),
    fix('class Book:\n    def __init__(title):\n        self.title = title', "Что не так?",
        ["В __init__ первым параметром должен быть self", "class пишется с большой буквы",
         "Нужно return self", "Нужны скобки после class"], 0,
        "Верно: без self метод не получит объект."),
    bugline("Класс не создаётся: Python ругается на аргументы. Найди строку с ошибкой.",
            'class Book:\n    def __init__(title):\n        self.title = title\n\nbook = Book("Python")\nprint(book.title)', 2,
            "TypeError: __init__() takes 1 positional argument but 2 were given",
            "Верно: первым параметром метода должен быть self.",
            "Ошибка в объявлении конструктора."),
    practice("Создай класс <code>Book</code> с конструктором <code>__init__(self, title, pages)</code> "
             "и методом <code>info(self)</code>, который возвращает строку вида <code>Python, 320 страниц</code>. "
             "Создай объект и напечатай результат <code>info()</code>.",
             '# class Book здесь\n\n\nbook = Book("Python", 320)\nprint(book.info())\n',
             'Верни f-строку: f"{self.title}, {self.pages} страниц"',
             tests=[test("Объект создаётся", 'b = Book("Тест", 10); assert b.title == "Тест" and b.pages == 10'),
                    test("info возвращает строку", 'b = Book("Python", 320); assert b.info() == "Python, 320 страниц", f"получилось: {b.info()}"'),
                    test("Другие значения", 'b = Book("Алгоритмы", 500); assert b.info() == "Алгоритмы, 500 страниц"')],
             required=r"class\s+Book", difficulty="HARD", xp=120, gold=30,
             solution='class Book:\n    def __init__(self, title, pages):\n        self.title = title\n        self.pages = pages\n\n    def info(self):\n        return f"{self.title}, {self.pages} страниц"\n\nbook = Book("Python", 320)\nprint(book.info())'),
])

L4 = lesson("Наследование", "🧬", "Дочерние классы, super() и __str__.", [
    H("ШАГ 4", "Наследование", "🧬"),
    T("<b>Наследование</b> позволяет новому классу получить атрибуты и методы родителя: "
      "<code>class EBook(Book)</code>. <code>super().__init__(...)</code> вызывает конструктор родителя. "
      "Метод <code>__str__</code> задаёт строковое представление объекта."),
    C("Наследник Book", 'class Book:\n    def __init__(self, title):\n        self.title = title\n\n    def info(self):\n        return self.title\n\nclass EBook(Book):\n    def __init__(self, title, size):\n        super().__init__(title)\n        self.size = size\n\n    def info(self):\n        return f"{self.title} ({self.size} МБ)"\n\n    def __str__(self):\n        return self.info()\n\nb = EBook("Python", 12)\nprint(b.info())\nprint(b)'),
    choice("Что делает <code>super().__init__(title)</code>?", ["Создаёт новый класс", "Вызывает конструктор родителя",
                                                               "Удаляет родителя", "Копирует объект"], 1,
           "Верно: super() обращается к родительскому классу."),
    equivalent('class A:\n    def hi(self):\n        return "A"\nclass B(A):\n    pass', "Что вернёт <code>B().hi()</code>?",
               ['"A"', '"B"', "None", "Ошибку"], 0, "Верно: метод унаследован без изменений."),
    inp("Какой метод отвечает за текст при <code>print(obj)</code>? Напиши имя с подчёркиваниями.", "__str__",
        "Два подчёркивания с каждой стороны.", accept=["__str__", "str", "__str__()"]),
    multi("Что верно про наследование?",
          ["Дочерний класс может переопределить метод родителя", "Дочерний класс наследует атрибуты и методы",
           "В Python можно наследовать только один класс", "super() даёт доступ к родителю"], [0, 1, 3],
          "Верно: в Python есть множественное наследование."),
    stdout("Собери вывод: что напечатают <code>info()</code> и сам объект?",
           'class Book:\n    def __init__(self, title):\n        self.title = title\n\n    def info(self):\n        return self.title\n\nclass EBook(Book):\n    def __str__(self):\n        return "E:" + self.title\n\nb = EBook("Python")\nprint(b.info())\nprint(b)',
           ["Python", "E:Python", "E: Python", "Book: Python"], [0, 1],
           "Верно: info() возвращает title, а print(b) вызывает __str__.",
           "print объекта использует __str__, а не info()."),
    practice("Есть класс <code>Book</code>. Создай наследника <code>EBook</code> с атрибутом <code>size</code> "
             "(по умолчанию 10), переопредели <code>info()</code> так, чтобы он возвращал "
             "<code>Название (размер МБ)</code>, и добавь <code>__str__</code>, возвращающий то же значение.",
             'class Book:\n    def __init__(self, title):\n        self.title = title\n\n    def info(self):\n        return self.title\n\n# class EBook здесь\n\n\nb = EBook("Python")\nprint(b.info())\nprint(b)\n',
             "class EBook(Book): super().__init__(title), self.size = size, свои info и __str__.",
             tests=[test("EBook наследует Book", 'assert issubclass(EBook, Book)'),
                    test("size по умолчанию 10", 'assert EBook("T").size == 10'),
                    test("info переопределён", 'assert EBook("Python", 12).info() == "Python (12 МБ)"'),
                    test("__str__ задан", 'assert str(EBook("Python", 12)) == "Python (12 МБ)"'),
                    test("title из родителя", 'assert EBook("Python").title == "Python"')],
             required=r"class\s+EBook\s*\(\s*Book\s*\)", difficulty="HARD", xp=140, gold=35,
             solution='class Book:\n    def __init__(self, title):\n        self.title = title\n\n    def info(self):\n        return self.title\n\nclass EBook(Book):\n    def __init__(self, title, size=10):\n        super().__init__(title)\n        self.size = size\n\n    def info(self):\n        return f"{self.title} ({self.size} МБ)"\n\n    def __str__(self):\n        return self.info()\n\nb = EBook("Python")\nprint(b.info())\nprint(b)'),
    blitz("Финальный блиц по ООП: что ты знаешь о классах?", [
        {"text": "__init__ вызывается при создании объекта", "answer": True},
        {"text": "self — ссылка на текущий объект", "answer": True},
        {"text": "Наследник получает методы родителя", "answer": True},
        {"text": "вызывает конструктор родителя", "code": "class B(A):\n    def __init__(self):\n        super().__init__()", "answer": True},
        {"text": "__str__ отвечает за текст при print(obj)", "answer": True},
        {"text": "Атрибут класса и атрибут объекта — всегда одно и то же", "answer": False},
        {"text": "Наследование позволяет переопределять методы", "answer": True},
        {"text": "В классе можно создать только один объект", "answer": False},
    ], seconds=45, pass_score=6,
        ok="Блиц пройден! ООП больше не выглядит магией.",
        err="Проверь утверждения про self и наследование — и попробуй снова."),
])

COURSE = course("Функции и ООП", "🔧",
                "Функции, гибкие аргументы, классы и наследование — следующий уровень после базового синтаксиса.",
                "HARD", 5, [L1, L2, L3, L4])
