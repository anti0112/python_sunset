"""Каталог магазина, достижения, задания и примеры для песочницы."""

PRODUCTS = [
    # id, name, icon, category, rarity, price, effect, description
    # --- Сет «Кодер»: Python с нуля, 0–2 урока ---
    ("keyboard_basic", "Клавиатура новичка", "⌨️", "weapon", "common", 120,
     {"xpBonus": 0.05, "set": "coder", "unlockLessons": 0}, "Сет «Кодер» · +5% XP за каждое задание"),
    ("headphones", "Наушники кодера", "🎧", "armor", "common", 180,
     {"defense": 0.25, "goldBonus": 0.05, "set": "coder", "unlockLessons": 1}, "Сет «Кодер» · −25% штрафа и +5% золота"),
    ("pet_snake", "Питончик", "🐍", "pet", "common", 220,
     {"pet": True, "set": "coder", "unlockLessons": 2}, "Сет «Кодер» · растёт вместе с тобой и даёт XP"),

    # --- Сет «Аналитик»: Структуры данных, 4–6 уроков ---
    ("laptop", "Ноутбук аналитика", "💻", "weapon", "rare", 420,
     {"xpBonus": 0.08, "goldBonus": 0.10, "set": "analyst", "unlockLessons": 4}, "Сет «Аналитик» · +8% XP и +10% золота"),
    ("pycharm_pro", "IDE аналитика", "🧰", "weapon", "rare", 500,
     {"xpBonus": 0.12, "set": "analyst", "unlockLessons": 4}, "Сет «Аналитик» · +12% XP за задания"),
    ("glasses", "Очки аналитика", "🕶️", "armor", "rare", 480,
     {"defense": 0.35, "goldBonus": 0.10, "set": "analyst", "unlockLessons": 5}, "Сет «Аналитик» · −35% штрафа и +10% золота"),
    ("pet_owl", "Сова", "🦉", "pet", "rare", 620,
     {"pet": True, "set": "analyst", "unlockLessons": 6}, "Сет «Аналитик» · приносит золото за задачи"),

    # --- Сет «Архитектор»: Функции и ООП, 8–12 уроков ---
    ("mech_keyboard", "Механическая клавиатура", "🌈", "weapon", "epic", 1100,
     {"xpBonus": 0.15, "set": "architect", "unlockLessons": 8}, "Сет «Архитектор» · +15% XP за задания"),
    ("chair", "Кресло архитектора", "🪑", "armor", "epic", 1200,
     {"defense": 0.5, "goldBonus": 0.15, "set": "architect", "unlockLessons": 10}, "Сет «Архитектор» · −50% штрафа и +15% золота"),
    ("pet_fox", "Лисёнок", "🦊", "pet", "epic", 1600,
     {"pet": True, "set": "architect", "unlockLessons": 12}, "Сет «Архитектор» · находит гемы в задачах"),

    # --- Сет «Алгоритмист»: Алгоритмы, 14–18 уроков ---
    ("vim_master", "Vim Master", "⚡", "weapon", "legendary", 2400,
     {"xpBonus": 0.25, "damage": 0.15, "set": "algo", "unlockLessons": 14}, "Сет «Алгоритмист» · +25% XP и +15% урона"),
    ("dual_monitor", "Второй монитор", "🖥️", "armor", "legendary", 2600,
     {"defense": 0.6, "goldBonus": 0.20, "set": "algo", "unlockLessons": 16}, "Сет «Алгоритмист» · −60% штрафа и +20% золота"),
    ("pet_dragon", "Дракончик", "🐉", "pet", "legendary", 3200,
     {"pet": True, "set": "algo", "unlockLessons": 18}, "Сет «Алгоритмист» · бьёт рейд-босса вместе с тобой"),

    # --- Расходники ---
    ("coffee", "Кофе", "☕", "consumable", "common", 40, {"boost": "xp", "seconds": 1800}, "×2 XP на 30 минут"),
    ("pizza", "Пицца", "🍕", "consumable", "common", 60, {"heal": 50}, "Восстановить 50 единиц здоровья"),
    ("energy", "Энергетик", "🥤", "consumable", "rare", 90, {"boost": "xp", "seconds": 900, "heal": -10}, "×2 XP на 15 минут, −10 здоровья"),
    ("cheatsheet", "Шпаргалка", "📄", "consumable", "rare", 100, {"freeHint": 1}, "Одна подсказка бесплатно"),
    ("mana_potion", "Энергетический напиток", "🧪", "consumable", "epic", 120, {"mana": 30}, "Восстановить 30 единиц энергии"),

    # --- Бустеры ---
    ("boost_xp", "Двойной XP", "🎯", "booster", "rare", 250, {"boost": "xp", "seconds": 3600}, "×2 XP на 1 час"),
    ("boost_gold", "Двойное золото", "💰", "booster", "rare", 300, {"boost": "gold", "seconds": 3600}, "×2 золота на 1 час"),
    ("boost_streak", "Защита серии", "🔥", "booster", "epic", 400, {"shield": True}, "Сохранит серию при одном пропуске"),

    # --- Наборы питомцев ---
    ("egg_common", "Набор «Кодер»", "🥚", "pet", "common", 250,
     {"hatch": "common", "unlockLessons": 2}, "Питончик для старта пути"),
    ("egg_rare", "Набор «Аналитик»", "🪺", "pet", "rare", 650,
     {"hatch": "rare", "unlockLessons": 6}, "Сова, которая приносит золото"),
    ("egg_legend", "Набор «Легенда»", "🌟", "pet", "legendary", 1600,
     {"hatch": "legendary", "unlockLessons": 12}, "Лисёнок или Дракончик — кому повезёт"),

    # --- Косметика ---
    ("avatar_mage_f", "Аватар: исследователь", "👩‍💻", "cosmetic", "rare", 300, {"avatar": "👩‍💻"}, "Новый аватар профиля"),
    ("avatar_elf", "Аватар: разработчик", "🧑‍💻", "cosmetic", "epic", 500, {"avatar": "🧑‍💻"}, "Новый аватар профиля"),
    ("avatar_ninja", "Аватар: ниндзя", "🥷", "cosmetic", "legendary", 1200, {"avatar": "🥷"}, "Новый аватар профиля"),
    ("avatar_robot", "Аватар: робот", "🤖", "cosmetic", "epic", 600, {"avatar": "🤖"}, "Новый аватар профиля"),
]

ACHIEVEMENTS = [
    # code, name, icon, description, metric, target, reward_xp
    ("first_quiz", "ПЕРВОЕ ЗАДАНИЕ", "🎯", "Реши первое задание", "quizzes", 1, 20),
    ("first_monster", "ПЕРВАЯ ПРАКТИКА", "💻", "Выполни первую практику", "monsters", 1, 30),
    ("first_lesson", "ПЕРВЫЙ УРОК", "🎓", "Пройди урок до конца", "lessons", 1, 50),
    ("quiz_25", "ДВАДЦАТЬ ПЯТЬ ЗАДАНИЙ", "📚", "Реши 25 заданий", "quizzes", 25, 100),
    ("monster_10", "ДЕСЯТЬ ПРАКТИК", "🛠️", "Выполни 10 практик", "monsters", 10, 150),
    ("tasks_100", "СОТНЯ", "💯", "100 решённых задач", "quizzes", 100, 300),
    ("streak_7", "НЕДЕЛЯ ПОДРЯД", "🔥", "7 дней подряд", "streak", 7, 200),
    ("streak_30", "МЕСЯЦ БЕЗ ПРОПУСКА", "🌋", "30 дней подряд", "streak", 30, 600),
    ("level_10", "ДЕСЯТЫЙ УРОВЕНЬ", "🎖️", "Достигни 10 уровня", "level", 10, 200),
    ("level_25", "МАСТЕР PYTHON", "👑", "Достигни 25 уровня", "level", 25, 500),
    ("runs_50", "АВТОР КОДА", "⚗️", "Запусти код 50 раз", "runs", 50, 120),
    ("rich", "НАКОПЛЕНИЕ", "💰", "Накопи 5000 золота", "gold", 5000, 250),
    ("raid_1000", "ТЫСЯЧА БАЛЛОВ", "🐲", "Набери 1000 баллов за практики", "raid", 1000, 300),
    ("lessons_10", "ДЕСЯТЬ УРОКОВ", "🌟", "Пройди 10 уроков", "lessons", 10, 400),
]

QUESTS = [
    # code, title, icon, description, metric, target, xp, gold, item, difficulty
    ("q_bugs", "Пять практик", "🛠️", "Выполни 5 практик в любых уроках", "monsters", 5, 200, 50, "cheatsheet", "MEDIUM"),
    ("q_scrolls", "Пятнадцать заданий", "📚", "Реши 15 заданий из курсов", "quizzes", 15, 150, 40, "mana_potion", "EASY"),
    ("q_marathon", "Недельный марафон", "🏆", "Занимайся 7 дней подряд", "streak", 7, 500, 150, "boost_streak", "HARD"),
    ("q_dungeon", "Три урока", "📖", "Пройди 3 урока полностью", "lessons", 3, 250, 80, "pizza", "MEDIUM"),
    ("q_alchemist", "Двадцать запусков", "⚗️", "Запусти код 20 раз", "runs", 20, 120, 30, "coffee", "EASY"),
    ("q_raider", "Пятьсот баллов", "🎯", "Набери 500 баллов за практики", "raid", 500, 300, 100, "egg_common", "HARD"),
    ("q_level5", "Пятый уровень", "🎖️", "Достигни 5 уровня", "level", 5, 180, 60, "headphones", "EASY"),
    ("q_master", "Шестьдесят заданий", "👑", "Реши 60 заданий", "quizzes", 60, 600, 250, "egg_rare", "HARD"),
]

EXAMPLES = [
    ("Привет, мир!", 'print("Привет, Python Quest!")\nname = "Пифагор"\nprint(f"Добро пожаловать, {name}!")'),
    ("Таблица умножения", 'for i in range(1, 10):\n    print(" ".join(f"{i*j:3}" for j in range(1, 10)))'),
    ("Угадай число", 'import random\nsecret = random.randint(1, 10)\nprint("Загадано:", secret)\nfor attempt in range(1, 11):\n    if attempt == secret:\n        print(f"Угадал с {attempt} попытки!")\n        break'),
    ("Список покупок", 'bag = ["хлеб", "яблоки", "молоко"]\nbag.append("сыр")\nfor i, item in enumerate(bag, 1):\n    print(f"{i}. {item}")\nprint("Всего:", len(bag))'),
    ("Класс Student", 'class Student:\n    def __init__(self, name, score=0):\n        self.name = name\n        self.score = score\n    def add(self, points):\n        self.score += points\n        return self.score\n    def __str__(self):\n        return f"{self.name}: {self.score} баллов"\n\ns = Student("Пифагор")\ns.add(35)\nprint(s)'),
    ("Частоты символов", 'text = "питон и пифагор"\nfreq = {}\nfor ch in text:\n    if ch != " ":\n        freq[ch] = freq.get(ch, 0) + 1\nfor ch, n in sorted(freq.items(), key=lambda p: -p[1]):\n    print(ch, "→", "*" * n)'),
    ("Фибоначчи", 'def fib(n):\n    a, b = 0, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n\nprint([fib(i) for i in range(12)])'),
    ("Ввод данных (input)", 'name = input("Как тебя зовут? ")\nlevel = int(input("Твой уровень: "))\nprint(f"{name}, уровень {level} — продолжаем учиться!")'),
    ("Сортировка пузырьком", 'def bubble(xs):\n    a = xs[:]\n    for i in range(len(a)):\n        for j in range(len(a) - 1 - i):\n            if a[j] > a[j+1]:\n                a[j], a[j+1] = a[j+1], a[j]\n    return a\n\nprint(bubble([5, 2, 9, 1, 7]))'),
    ("Пиксельный арт", 'w, h = 21, 11\nfor y in range(h):\n    row = ""\n    for x in range(w):\n        row += "█" if (x - 10) ** 2 / 90 + (y - 5) ** 2 / 25 < 1 else "·"\n    print(row)'),
]

AVATARS = ["🐍", "🤖", "🦊", "🦉", "🐣", "👑", "🧑‍💻", "👩‍💻", "👾", "🐼", "🐧", "🚀", "🎓", "🥷", "🐨", "🐯"]
