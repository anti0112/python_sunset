"""Курс III — Функции и ООП."""
from dsl import *

L1 = lesson("Функции: свитки заклинаний", "📜", "Объявляем функции, возвращаем результат и понимаем область видимости.", [
    H("ГЛАВА I", "Свиток с заклинанием", "📜"),
    T("<b>Функция</b> — именованный блок кода, который можно вызывать много раз. Объявляется словом <code>def</code>, "
      "результат возвращается через <code>return</code>. Без return функция возвращает <code>None</code>."),
    C("Заклинание урона", 'def attack(power, bonus=5):\n    return power * 2 + bonus\n\nprint(attack(10))        # 25\nprint(attack(10, 0))     # 20\nprint(attack(power=3))   # 11'),
    T("Переменные, созданные внутри функции, <b>локальные</b> — снаружи они не видны. Аргументы со значением по умолчанию можно не передавать."),
    choice("Что вернёт функция без <code>return</code>?", ["0", "None", "Пустую строку", "Ошибку"], 1,
           "Верно: по умолчанию возвращается None."),
    fill("Вставь ключевое слово объявления функции:", '___ heal(hp):\n    return hp + 10', "def",
         "Три буквы.", ok="Верно: def объявляет функцию."),
    fix('def heal(hp)\n    return hp + 10', "Найди ошибку:",
        ["Не хватает двоеточия после скобок", "Нужно слово function", "return должен быть внутри скобок", "Нужен ; в конце"], 0,
        "Верно: после заголовка функции ставится двоеточие."),
    inp("Что выведет код?<br><code>def f(x):<br>&nbsp;&nbsp;return x * 3<br>print(f(f(2)))</code>", "18",
        "f(2) = 6, f(6) = 18."),
    match("Соедини термин со смыслом:", ["def", "return", "аргумент", "локальная переменная"],
          ["объявление функции", "отдать результат", "входное значение", "живёт только внутри функции"], [0, 1, 2, 3]),
    monster("СВИТОК-ГОЛЕМ", "📜",
            "Напиши функцию <code>damage(power)</code>, которая возвращает <code>power * 2 + 5</code>. "
            "Вызови её для 10 и напечатай результат.",
            '# определи функцию damage\n\n\nprint(damage(10))\n',
            "def damage(power): return power * 2 + 5",
            tests=[test("damage(10) = 25", 'assert damage(10) == 25, f"damage(10) должен быть 25, а не {damage(10)}"'),
                   test("damage(0) = 5", 'assert damage(0) == 5, "damage(0) должен быть 5"'),
                   test("damage(7) = 19", 'assert damage(7) == 19, "damage(7) должен быть 19"')],
            required=r"def\s+damage", difficulty="MEDIUM", hp=180, xp=120, gold=35,
            solution='def damage(power):\n    return power * 2 + 5\n\nprint(damage(10))'),
])

L2 = lesson("Аргументы, *args и **kwargs", "🎛️", "Гибкие функции: произвольное число аргументов и распаковка.", [
    H("ГЛАВА II", "Многоголосое заклинание", "🎛️"),
    T("<code>*args</code> собирает лишние позиционные аргументы в кортеж, <code>**kwargs</code> — именованные в словарь. "
      "Звёздочка при вызове, наоборот, <b>распаковывает</b> список в аргументы."),
    C("Гибкая функция", 'def raid(*heroes, **buffs):\n    print("Отряд:", heroes)\n    print("Бафы:", buffs)\n    return len(heroes)\n\nraid("Воин", "Маг", xp=2)\n\nnums = [1, 2, 3]\nprint(sum(nums))\nprint(max(*nums))'),
    choice("Что напечатает <code>def f(*a): print(type(a))</code> при вызове <code>f(1,2)</code>?",
           ["<class 'list'>", "<class 'tuple'>", "<class 'dict'>", "<class 'int'>"], 1,
           "Верно: *args — это кортеж."),
    multi("Отметь верные утверждения:",
          ["**kwargs собирает именованные аргументы в словарь", "*args можно назвать любым именем, важны звёздочки",
           "Аргументы по умолчанию идут перед обязательными", "f(*[1,2]) равносильно f(1,2)"], [0, 1, 3],
          "Верно! Аргументы по умолчанию ставятся после обязательных."),
    whatif('def f(a, b=2):\n    return a + b\nprint(f(1))', 'def f(a, b=2):\n    return a + b\nprint(f(1, b=10))',
           "Что выведет новый код?", ["3", "11", "12", "Ошибку"], 1, "1 + 10 = 11."),
    monster("МНОГОГОЛОВЫЙ АРГУМЕНТ", "🐲",
            "Напиши функцию <code>total_power(*powers)</code>, которая возвращает сумму всех переданных чисел "
            "(без аргументов — 0). Напечатай <code>total_power(3, 5, 7)</code>.",
            '# функция с *args\n\n\nprint(total_power(3, 5, 7))\n',
            "def total_power(*powers): return sum(powers)",
            tests=[test("total_power(3,5,7) = 15", 'assert total_power(3, 5, 7) == 15'),
                   test("Без аргументов = 0", 'assert total_power() == 0, "без аргументов должен быть 0"'),
                   test("Один аргумент", 'assert total_power(42) == 42')],
            required=r"def\s+total_power\s*\(\s*\*", difficulty="HARD", hp=220, xp=150, gold=45,
            solution='def total_power(*powers):\n    return sum(powers)\n\nprint(total_power(3, 5, 7))'),
])

L3 = lesson("Классы: создаём героя", "🧙", "class, __init__, self, атрибуты и методы — своё собственное существо.", [
    H("ГЛАВА III", "Чертеж живого существа", "🧙"),
    T("<b>Класс</b> — чертёж, <b>объект</b> — существо по чертежу. Метод <code>__init__</code> вызывается при создании "
      "и заполняет атрибуты. Первый параметр любого метода — <code>self</code>, ссылка на сам объект."),
    C("Класс Hero", 'class Hero:\n    def __init__(self, name, hp=100):\n        self.name = name\n        self.hp = hp\n\n    def hit(self, dmg):\n        self.hp -= dmg\n        return self.hp\n\nh = Hero("Пифагор")\nprint(h.name, h.hp)\nprint(h.hit(30))   # 70'),
    choice("Зачем нужен <code>self</code>?", ["Чтобы функция работала быстрее", "Это ссылка на конкретный объект",
                                             "Это ключевое слово Python для класса", "Чтобы импортировать модуль"], 1,
           "Верно: self — сам объект, у которого вызван метод."),
    hotspot("Кликни на КОНСТРУКТОР класса:", 'def __init__(self, name):', [("def ", False), ("__init__", True), ("(self, name):", False)],
            "__init__ вызывается при создании объекта."),
    parsons("Собери класс и создание объекта:",
            ['class Pet:', '    def __init__(self, name):', '        self.name = name', 'p = Pet("Питончик")', 'print(p.name)']),
    fix('class Hero:\n    def __init__(name):\n        self.name = name', "Что не так?",
        ["В __init__ первым параметром должен быть self", "class пишется с большой буквы", "Нужно return self", "Нужны скобки у class"], 0,
        "Верно: без self метод не получит объект."),
    monster("ДВОЙНИК-КОНСТРУКТОР", "🪞",
            "Создай класс <code>Hero</code> с конструктором <code>__init__(self, name, hp=100)</code> и методом "
            "<code>heal(self, amount)</code>, который увеличивает <code>hp</code>, но не выше 100, и возвращает новое hp. "
            "Создай героя и вылечите его на 30 после урона 50.",
            '# class Hero здесь\n\n\nh = Hero("Пифагор", 80)\nprint(h.heal(30))\n',
            "hp = min(100, self.hp + amount); return self.hp",
            tests=[test("Объект создаётся", 'x = Hero("Тест"); assert x.name == "Тест" and x.hp == 100'),
                   test("heal лечит", 'x = Hero("Тест", 50); assert x.heal(20) == 70, "heal(20) при hp=50 должен дать 70"'),
                   test("hp не выше 100", 'x = Hero("Тест", 95); assert x.heal(50) == 100, "hp не должен превышать 100"'),
                   test("hp изменился в объекте", 'x = Hero("Тест", 10); x.heal(5); assert x.hp == 15, "нужно менять self.hp"')],
            required=r"class\s+Hero", difficulty="HARD", hp=250, xp=180, gold=50,
            solution='class Hero:\n    def __init__(self, name, hp=100):\n        self.name = name\n        self.hp = hp\n\n    def heal(self, amount):\n        self.hp = min(100, self.hp + amount)\n        return self.hp'),
])

L4 = lesson("Наследование и магия методов", "👑", "Наследуем классы, переопределяем методы, добавляем __str__.", [
    H("ГЛАВА IV", "Родословная героев", "👑"),
    T("<b>Наследование</b> позволяет новому классу взять всё у родителя: <code>class Mage(Hero)</code>. "
      "<code>super().__init__(...)</code> вызывает конструктор родителя. Метод <code>__str__</code> задаёт вид объекта при печати."),
    C("Маг — потомок героя", 'class Hero:\n    def __init__(self, name):\n        self.name = name\n    def shout(self):\n        return "Я герой!"\n\nclass Mage(Hero):\n    def __init__(self, name, mana=50):\n        super().__init__(name)\n        self.mana = mana\n    def shout(self):\n        return "Я маг!"\n    def __str__(self):\n        return f"{self.name} (мана {self.mana})"\n\nm = Mage("Гера")\nprint(m.shout())\nprint(m)'),
    choice("Что делает <code>super().__init__(name)</code>?", ["Создаёт новый класс", "Вызывает конструктор родителя",
                                                              "Удаляет родителя", "Копирует объект"], 1,
           "Верно: super() обращается к родителю."),
    equivalent('class A:\n    def hi(self):\n        return "A"\nclass B(A):\n    pass', "Что вернёт <code>B().hi()</code>?",
               ['"A"', '"B"', "None", "Ошибку"], 0, "Верно: метод унаследован без изменений."),
    inp("Какой метод отвечает за текст при <code>print(obj)</code>? (напиши имя с подчёркиваниями)", "__str__",
        "Два подчёркивания с двух сторон, 3 буквы внутри.", accept=["__str__", "str", "__str__()"]),
    multi("Что верно про наследование?",
          ["Дочерний класс может переопределить метод родителя", "Дочерний класс наследует атрибуты и методы",
           "Наследовать можно только один класс в Python", "super() даёт доступ к родителю"], [0, 1, 3],
          "Верно! В Python есть множественное наследование."),
    monster("КОРОЛЬ-НАСЛЕДНИК", "👑",
            "Есть класс <code>Hero</code>. Создай наследника <code>Mage</code> с атрибутом <code>mana</code> (по умолчанию 50), "
            "переопредели <code>shout()</code> → <code>Я маг!</code> и добавь <code>__str__</code> вида <code>Имя (мана 50)</code>.",
            'class Hero:\n    def __init__(self, name):\n        self.name = name\n    def shout(self):\n        return "Я герой!"\n\n# class Mage здесь\n\n\nm = Mage("Гера")\nprint(m.shout())\nprint(m)\n',
            "class Mage(Hero): super().__init__(name), self.mana = mana, свои shout и __str__.",
            tests=[test("Mage наследует Hero", 'assert issubclass(Mage, Hero), "Mage должен наследовать Hero"'),
                   test("shout переопределён", 'assert Mage("Т").shout() == "Я маг!"'),
                   test("mana по умолчанию 50", 'assert Mage("Т").mana == 50'),
                   test("__str__ задан", 'assert str(Mage("Гера")) == "Гера (мана 50)", f"получилось: {str(Mage(\'Гера\'))}"'),
                   test("name из родителя", 'assert Mage("Гера").name == "Гера", "нужно вызвать super().__init__"')],
            required=r"class\s+Mage\s*\(\s*Hero\s*\)", difficulty="HARD", hp=280, xp=200, gold=60,
            solution='class Hero:\n    def __init__(self, name):\n        self.name = name\n    def shout(self):\n        return "Я герой!"\n\nclass Mage(Hero):\n    def __init__(self, name, mana=50):\n        super().__init__(name)\n        self.mana = mana\n    def shout(self):\n        return "Я маг!"\n    def __str__(self):\n        return f"{self.name} (мана {self.mana})"\n\nm = Mage("Гера")\nprint(m.shout())\nprint(m)'),
])

COURSE = course("Функции и ООП", "🧙",
                "Свитки-функции, гибкие аргументы, классы и наследование — уровень настоящего мага кода.",
                "HARD", 5, [L1, L2, L3, L4])
