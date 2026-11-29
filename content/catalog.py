"""Каталог магазина, достижения, квесты, примеры для песочницы."""

PRODUCTS = [
    # id, name, icon, category, rarity, price, effect, description
    ("keyboard_basic", "Базовая клавиатура", "⌨️", "weapon", "common", 100, {"damage": 0.10}, "+10% к урону по монстрам"),
    ("keyboard_rgb", "Механическая RGB", "🌈", "weapon", "rare", 500, {"damage": 0.25}, "+25% к урону по монстрам"),
    ("pycharm_pro", "PyCharm Pro", "🔮", "weapon", "epic", 3000, {"damage": 0.75}, "+75% к урону по монстрам"),
    ("vim_master", "Vim Master", "⚡", "weapon", "legendary", 10000, {"damage": 1.0, "xpBonus": 0.2}, "+100% урона и +20% XP"),
    ("headphones", "Игровые наушники", "🎧", "armor", "common", 200, {"defense": 0.25}, "-25% потери HP за ошибку"),
    ("chair", "Геймерское кресло", "🪑", "armor", "rare", 800, {"defense": 0.5}, "-50% потери HP за ошибку"),
    ("dual_monitor", "Два монитора", "🖥️", "armor", "epic", 1500, {"defense": 0.7, "xpBonus": 0.1}, "-70% урона и +10% XP"),
    ("coffee", "Кофе", "☕", "consumable", "common", 20, {"boost": "damage", "seconds": 1800}, "+50% урона на 30 минут"),
    ("pizza", "Пицца", "🍕", "consumable", "common", 50, {"heal": 50}, "Восстановить 50 HP"),
    ("energy", "Энергетик", "🥤", "consumable", "rare", 80, {"boost": "damage", "seconds": 900, "heal": -10}, "+100% урона на 15 минут, -10 HP"),
    ("cheatsheet", "Шпаргалка", "📄", "consumable", "rare", 100, {"freeHint": 1}, "Одна подсказка бесплатно"),
    ("mana_potion", "Зелье маны", "🧪", "consumable", "epic", 150, {"mana": 30}, "Восстановить 30 MP"),
    ("egg_common", "Обычное яйцо", "🥚", "pet", "common", 200, {"hatch": "common"}, "Случайный обычный питомец"),
    ("egg_rare", "Редкое яйцо", "🪺", "pet", "rare", 500, {"hatch": "rare"}, "Случайный редкий питомец"),
    ("egg_legend", "Легендарное яйцо", "🌟", "pet", "legendary", 1500, {"hatch": "legendary"}, "Легендарный питомец"),
    ("pet_snake", "Питончик", "🐍", "pet", "common", 350, {"pet": True, "xpBonus": 0.05}, "+5% XP, пока в отряде"),
    ("pet_owl", "Мудрая сова", "🦉", "pet", "rare", 700, {"pet": True, "xpBonus": 0.1}, "+10% XP, пока в отряде"),
    ("pet_dragon", "Дракоша кода", "🐉", "pet", "legendary", 2500, {"pet": True, "xpBonus": 0.2, "damage": 0.2}, "+20% XP и +20% урона"),
    ("avatar_mage_f", "Женский маг", "🧙‍♀️", "cosmetic", "rare", 300, {"avatar": "🧙‍♀️"}, "Новый аватар героя"),
    ("avatar_elf", "Эльф-программист", "🧝", "cosmetic", "epic", 500, {"avatar": "🧝"}, "Новый аватар героя"),
    ("avatar_ninja", "Ниндзя Python", "🥷", "cosmetic", "legendary", 1200, {"avatar": "🥷"}, "Новый аватар героя"),
    ("avatar_robot", "Робот-рефактор", "🤖", "cosmetic", "epic", 600, {"avatar": "🤖"}, "Новый аватар героя"),
    ("boost_xp", "Двойной XP", "🎯", "booster", "rare", 200, {"boost": "xp", "seconds": 3600}, "×2 XP на 1 час"),
    ("boost_gold", "Двойное золото", "💰", "booster", "rare", 250, {"boost": "gold", "seconds": 3600}, "×2 золота на 1 час"),
    ("boost_streak", "Защита streak", "🔥", "booster", "epic", 500, {"shield": True}, "Сохранит серию при одном пропуске"),
]

ACHIEVEMENTS = [
    # code, name, icon, description, metric, target, reward_xp
    ("first_quiz", "ПЕРВЫЙ СВИТОК", "🎯", "Реши первое испытание", "quizzes", 1, 20),
    ("first_monster", "ПЕРВАЯ КРОВЬ", "🗡️", "Победи первого монстра кода", "monsters", 1, 30),
    ("first_lesson", "ВЫПУСКНИК", "🎓", "Пройди урок до конца", "lessons", 1, 50),
    ("quiz_25", "ЗНАТОК СВИТКОВ", "📚", "Реши 25 испытаний", "quizzes", 25, 100),
    ("monster_10", "ОХОТНИК НА БАГИ", "🐛", "Победи 10 монстров", "monsters", 10, 150),
    ("tasks_100", "СОТНЯ", "💯", "100 решённых задач", "quizzes", 100, 300),
    ("streak_7", "НЕДЕЛЯ В ОГНЕ", "🔥", "7 дней подряд", "streak", 7, 200),
    ("streak_30", "МЕСЯЦ БЕЗ ПРОПУСКА", "🌋", "30 дней подряд", "streak", 30, 600),
    ("level_10", "МАГИСТР", "🎖️", "Достигни 10 уровня", "level", 10, 200),
    ("level_25", "МАСТЕР PYTHON", "👑", "Достигни 25 уровня", "level", 25, 500),
    ("runs_50", "ЗАКЛИНАТЕЛЬ КОДА", "⚗️", "Запусти код 50 раз", "runs", 50, 120),
    ("rich", "ЗОЛОТОЙ ГЕРОЙ", "💰", "Накопи 5000 золота", "gold", 5000, 250),
    ("raid_1000", "ДРАКОНОБОРЕЦ", "🐲", "Нанеси 1000 урона рейд-боссу", "raid", 1000, 300),
    ("lessons_10", "ЛЕГЕНДА ГИЛЬДИИ", "🌟", "Пройди 10 уроков", "lessons", 10, 400),
]

QUESTS = [
    # code, title, icon, description, metric, target, xp, gold, item, difficulty
    ("q_bugs", "Охота на баги", "🗡️", "Победи 5 монстров кода в любых уроках", "monsters", 5, 200, 50, "cheatsheet", "MEDIUM"),
    ("q_scrolls", "Собери свитки знаний", "📚", "Реши 15 испытаний из книги заклинаний", "quizzes", 15, 150, 40, "mana_potion", "EASY"),
    ("q_marathon", "Недельный марафон", "🏆", "Занимайся 7 дней подряд", "streak", 7, 500, 150, "boost_streak", "HARD"),
    ("q_dungeon", "Зачистка подземелий", "🏰", "Пройди 3 урока полностью", "lessons", 3, 250, 80, "pizza", "MEDIUM"),
    ("q_alchemist", "Алхимик кода", "⚗️", "Запусти код 20 раз", "runs", 20, 120, 30, "coffee", "EASY"),
    ("q_raider", "Рейдер гильдии", "🐲", "Нанеси 500 урона рейд-боссу", "raid", 500, 300, 100, "egg_common", "HARD"),
    ("q_level5", "Пятый круг", "🎖️", "Достигни 5 уровня героя", "level", 5, 180, 60, "headphones", "EASY"),
    ("q_master", "Путь мастера", "👑", "Реши 60 испытаний", "quizzes", 60, 600, 250, "egg_rare", "HARD"),
]

EXAMPLES = [
    ("Привет, герой!", 'print("Привет, Python Quest!")\nname = "Пифагор"\nprint(f"Добро пожаловать, {name}!")'),
    ("Таблица умножения", 'for i in range(1, 10):\n    print(" ".join(f"{i*j:3}" for j in range(1, 10)))'),
    ("Угадай число", 'import random\nsecret = random.randint(1, 10)\nprint("Загадано:", secret)\nfor attempt in range(1, 11):\n    if attempt == secret:\n        print(f"Угадал с {attempt} попытки!")\n        break'),
    ("Инвентарь героя", 'bag = ["меч", "зелье", "щит"]\nbag.append("факел")\nfor i, item in enumerate(bag, 1):\n    print(f"{i}. {item}")\nprint("Всего:", len(bag))'),
    ("Класс Hero", 'class Hero:\n    def __init__(self, name, hp=100):\n        self.name = name\n        self.hp = hp\n    def hit(self, dmg):\n        self.hp = max(0, self.hp - dmg)\n        return self.hp\n    def __str__(self):\n        return f"{self.name}: {self.hp} HP"\n\nh = Hero("Пифагор")\nh.hit(35)\nprint(h)'),
    ("Частоты символов", 'text = "питон и пифагор"\nfreq = {}\nfor ch in text:\n    if ch != " ":\n        freq[ch] = freq.get(ch, 0) + 1\nfor ch, n in sorted(freq.items(), key=lambda p: -p[1]):\n    print(ch, "→", "*" * n)'),
    ("Фибоначчи", 'def fib(n):\n    a, b = 0, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n\nprint([fib(i) for i in range(12)])'),
    ("Ввод данных (input)", 'name = input("Как тебя зовут? ")\nlevel = int(input("Твой уровень: "))\nprint(f"{name}, уровень {level} — вперёд за опытом!")'),
    ("Сортировка пузырьком", 'def bubble(xs):\n    a = xs[:]\n    for i in range(len(a)):\n        for j in range(len(a) - 1 - i):\n            if a[j] > a[j+1]:\n                a[j], a[j+1] = a[j+1], a[j]\n    return a\n\nprint(bubble([5, 2, 9, 1, 7]))'),
    ("Пиксельный арт", 'w, h = 21, 11\nfor y in range(h):\n    row = ""\n    for x in range(w):\n        row += "█" if (x - 10) ** 2 / 90 + (y - 5) ** 2 / 25 < 1 else "·"\n    print(row)'),
]

AVATARS = ["🧙", "🧙‍♀️", "🧝", "🥷", "🤖", "🐍", "🐉", "🦉", "🦊", "🐣", "👑", "🧛", "🧟", "🦸", "🧑‍💻", "👾"]
