"""Ветка развития героя: сеты снаряжения и питомцы.

Здесь только чистые расчёты — никаких обращений к базе. Это позволяет
использовать один и тот же код и при выдаче наград, и при отрисовке витрины.
"""

# Архетипы снаряжения. Каждый сет привязан к курсу и открывается по мере
# прохождения уроков, поэтому магазин читается как продолжение обучения.
SETS = {
    "coder": {
        "name": "Кодер",
        "icon": "⌨️",
        "course": "Python с нуля",
        "bonus2": {"xpBonus": 0.10},
        "bonus3": {"xpBonus": 0.10, "goldBonus": 0.10},
        "text2": "+10% XP за задания",
        "text3": "+20% XP и +10% золота (всего)",
    },
    "analyst": {
        "name": "Аналитик",
        "icon": "📊",
        "course": "Структуры данных",
        "bonus2": {"goldBonus": 0.20},
        "bonus3": {"goldBonus": 0.15, "xpBonus": 0.10},
        "text2": "+20% золота",
        "text3": "+35% золота и +10% XP (всего)",
    },
    "architect": {
        "name": "Архитектор",
        "icon": "🏗️",
        "course": "Функции и ООП",
        "bonus2": {"gemPerLesson": 1},
        "bonus3": {"gemPerLesson": 1, "xpBonus": 0.15},
        "text2": "+1 гем за пройденный урок",
        "text3": "+2 гема за урок и +15% XP (всего)",
    },
    "algo": {
        "name": "Алгоритмист",
        "icon": "⚡",
        "course": "Алгоритмы",
        "bonus2": {"damage": 0.25},
        "bonus3": {"damage": 0.25, "xpBonus": 0.20},
        "text2": "+25% урона в рейде",
        "text3": "+50% урона и +20% XP (всего)",
    },
}

PET_LEVELS = [0, 12, 30]

PETS = {
    "pet_snake": {
        "name": "Питончик", "icon": "🐍", "set": "coder", "perk": "xpBonus",
        "values": [0.04, 0.08, 0.12],
        "texts": ["+4% XP за задания", "+8% XP за задания", "+12% XP за задания"],
    },
    "pet_owl": {
        "name": "Сова", "icon": "🦉", "set": "analyst", "perk": "goldBonus",
        "values": [0.08, 0.14, 0.20],
        "texts": ["+8% золота", "+14% золота", "+20% золота"],
    },
    "pet_fox": {
        "name": "Лисёнок", "icon": "🦊", "set": "architect", "perk": "gemEvery",
        "values": [12, 8, 5],
        "texts": ["+1 гем каждые 12 задач", "+1 гем каждые 8 задач", "+1 гем каждые 5 задач"],
    },
    "pet_dragon": {
        "name": "Дракончик", "icon": "🐉", "set": "algo", "perk": "damage",
        "values": [0.10, 0.20, 0.30],
        "texts": ["+10% урона в рейде", "+20% урона в рейде", "+30% урона в рейде"],
    },
}


def pet_level(xp):
    level = 1
    for i, threshold in enumerate(PET_LEVELS):
        if xp >= threshold:
            level = i + 1
    return min(level, len(PET_LEVELS))


def pet_info(pid, xp):
    """Уровень, прогресс и текущая способность питомца."""
    spec = PETS.get(pid)
    if not spec:
        return None
    xp = max(0, int(xp or 0))
    level = pet_level(xp)
    idx = level - 1
    nxt = PET_LEVELS[level] if level < len(PET_LEVELS) else None
    prev = PET_LEVELS[idx]
    span = (nxt - prev) if nxt is not None else 1
    pct = 100 if nxt is None else max(0, min(100, round((xp - prev) / span * 100)))
    return {
        "id": pid, "name": spec["name"], "icon": spec["icon"], "set": spec["set"],
        "level": level, "xp": xp, "nextAt": nxt, "pct": pct,
        "perk": spec["perk"], "value": spec["values"][idx], "text": spec["texts"][idx],
        "texts": spec["texts"],
    }


def _add(bonuses, effect):
    for key in ("xpBonus", "goldBonus", "damage", "defense", "gemPerLesson"):
        if effect.get(key):
            bonuses[key] += float(effect[key])


def compute(equipped, products, pet_xp=None):
    """Полный расчёт билда: эффекты предметов, сеты, питомец, сила героя."""
    equipped = equipped or {}
    products = products or {}
    pet_xp = pet_xp or {}
    bonuses = {"xpBonus": 0.0, "goldBonus": 0.0, "damage": 0.0, "defense": 0.0,
               "gemPerLesson": 0.0, "gemEvery": 0.0}

    counts = {}
    for slot in ("weapon", "armor", "pet"):
        pid = equipped.get(slot)
        if not pid or pid not in products:
            continue
        _add(bonuses, products[pid])
        sid = products[pid].get("set")
        if sid:
            counts[sid] = counts.get(sid, 0) + 1

    sets_out = []
    for sid, spec in SETS.items():
        count = counts.get(sid, 0)
        tier = 3 if count >= 3 else 2 if count >= 2 else 0
        if tier >= 2:
            _add(bonuses, spec["bonus2"])
        if tier >= 3:
            _add(bonuses, spec["bonus3"])
        sets_out.append({
            "id": sid, "name": spec["name"], "icon": spec["icon"], "course": spec["course"],
            "count": min(count, 3), "tier": tier,
            "bonus2": spec["text2"], "bonus3": spec["text3"],
        })

    pet = None
    pet_id = equipped.get("pet")
    if pet_id in PETS:
        pet = pet_info(pet_id, pet_xp.get(pet_id, 0))
        if pet:
            if pet["perk"] == "gemEvery":
                bonuses["gemEvery"] = pet["value"]
            else:
                bonuses[pet["perk"]] += float(pet["value"])

    power = round((bonuses["xpBonus"] + bonuses["goldBonus"] + bonuses["damage"]
                   + bonuses["defense"]) * 100)
    power += sum(v * 4 for v in counts.values())
    if pet:
        power += pet["level"] * 3

    return {
        "xpBonus": bonuses["xpBonus"], "goldBonus": bonuses["goldBonus"],
        "damage": bonuses["damage"], "defense": bonuses["defense"],
        "gemPerLesson": int(bonuses["gemPerLesson"]), "gemEvery": int(bonuses["gemEvery"]),
        "sets": sets_out, "pet": pet, "power": power,
    }
