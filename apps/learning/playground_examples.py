"""Примеры кода для песочницы."""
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
