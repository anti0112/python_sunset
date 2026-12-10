"""Профиль героя, уровни и счётчики."""
import time

from django.conf import settings

from gamification.models import Inventory, UserAchievement
from gamification.progression import compute

COUNTER_KEYS = (
    "quizzes", "monsters", "lessons", "runs", "hints",
    "correct_streak", "best_streak", "bugs", "perfect_lessons",
)


def level_info(xp):
    """Уровень героя: каждый следующий требует чуть больше опыта."""
    level, need, acc = 1, 200, 0
    xp = int(xp or 0)
    while xp >= acc + need and level < 99:
        acc += need
        level += 1
        need = 200 + (level - 1) * 120
    return {
        "level": level,
        "xp": xp,
        "intoLevel": xp - acc,
        "needForNext": need,
        "toNext": max(0, acc + need - xp),
        "pct": round((xp - acc) / need * 100, 1),
        "nextLevelXp": acc + need,
    }


def counters(user):
    c = dict(user.counters or {})
    for key in COUNTER_KEYS:
        c.setdefault(key, 0)
    return c


def active_boosters(user):
    now = time.time()
    return {k: v for k, v in (user.boosters or {}).items() if v > now}


def public_user(user, extra=True):
    """Профиль героя для шаблонов и виджетов."""
    li = level_info(user.xp)
    data = {
        "id": user.id, "nick": user.nick, "avatar": user.avatar,
        "heroClass": user.hero_class, "isAdmin": user.is_admin,
        "isGuest": user.is_guest, "xp": user.xp, "gold": user.gold,
        "gems": user.gems, "hp": user.hp, "mp": user.mp,
        "hpMax": 100, "mpMax": 60, "streak": user.streak,
        "lastActive": user.last_active, "createdAt": user.created_at,
        "counters": counters(user), "equipped": user.equipped or {},
        "boosters": active_boosters(user), "petXp": user.pet_xp or {},
        **li,
    }
    if extra:
        data["achievements"] = list(
            UserAchievement.objects.filter(user=user).values_list("achievement_id", flat=True)
        )
        data["inventory"] = list(
            Inventory.objects.filter(user=user).values("product_id", "qty")
        )
    return data


def equipped_bonuses(user):
    from gamification.models import Product

    eq = user.equipped or {}
    ids = [pid for pid in set(eq.values()) if isinstance(pid, str)]
    products = {
        p.id: (p.effect or {}) for p in Product.objects.filter(id__in=ids)
    }
    bonuses = compute(eq, products, user.pet_xp or {})
    if "damage" in active_boosters(user):
        bonuses["damage"] += 0.5
    return bonuses


def boosters_multiplier(user, kind):
    now = time.time()
    boosters = user.boosters or {}
    if kind == "xp" and "xp" in boosters and boosters["xp"] > now:
        return 2.0
    if kind == "gold" and "gold" in boosters and boosters["gold"] > now:
        return 2.0
    return 1.0


def grant(user, xp=0, gold=0, gems=0, hp=0, mp=0, tasks=0):
    """Начисление наград с учётом бустеров, снаряжения и питомца."""
    gear = equipped_bonuses(user)
    pet_level_up = None

    from gamification import progression

    eq = user.equipped or {}
    pet_xp = dict(user.pet_xp or {})
    pet_id = eq.get("pet")
    if tasks > 0 and pet_id and pet_id in progression.PETS:
        before = int(pet_xp.get(pet_id, 0) or 0)
        after = before + tasks
        pet_xp[pet_id] = after
        info = progression.pet_info(pet_id, after)
        prev = progression.pet_info(pet_id, before)
        if info and prev and info["level"] > prev["level"]:
            pet_level_up = info
        if info and info["perk"] == "gemEvery":
            every = max(1, int(info["value"]))
            gems += after // every - before // every
        user.pet_xp = pet_xp
        user.save(update_fields=["pet_xp"])

    if xp > 0:
        xp = int(round(xp * boosters_multiplier(user, "xp") * (1 + gear["xpBonus"])))
    if gold > 0:
        gold = int(round(gold * boosters_multiplier(user, "gold") * (1 + gear["goldBonus"])))

    user.xp = max(0, user.xp + xp)
    user.gold = max(0, user.gold + gold)
    user.gems = max(0, user.gems + gems)
    user.hp = min(100, max(0, user.hp + hp))
    user.mp = min(60, max(0, user.mp + mp))
    user.save(update_fields=["xp", "gold", "gems", "hp", "mp"])

    if xp or tasks:
        touch_activity(user, xp=max(0, xp), tasks=tasks)
    return {
        "xp": xp, "gold": gold, "gems": gems, "hp": hp, "mp": mp,
        "petLevelUp": pet_level_up,
    }


def bump(user, key, amount=1):
    c = dict(user.counters or {})
    c[key] = c.get(key, 0) + amount
    user.counters = c
    user.save(update_fields=["counters"])
    return c[key]


def touch_activity(user, xp=0, tasks=0, minutes=0, lessons=0):
    from datetime import timedelta

    from django.utils import timezone

    from analytics.models import Activity

    today = timezone.localdate()
    day = today.isoformat()
    row, _ = Activity.objects.get_or_create(user=user, day=day)
    row.xp += max(0, xp)
    row.tasks += max(0, tasks)
    row.minutes += max(0, minutes)
    row.lessons += max(0, lessons)
    row.save(update_fields=["xp", "tasks", "minutes", "lessons"])

    if user.last_active != day:
        yesterday = (today - timedelta(days=1)).isoformat()
        user.streak = user.streak + 1 if user.last_active == yesterday else 1
        user.last_active = day
        user.mp = 60
        user.save(update_fields=["streak", "last_active", "mp"])


def check_achievements(user):
    """Проверяет достижения и возвращает список новых."""
    from django.utils import timezone

    from gamification.models import Achievement, RaidHit

    c = counters(user)
    level = level_info(user.xp)["level"]
    raid = RaidHit.objects.filter(user=user).first()
    metrics = {
        "quizzes": c["quizzes"], "monsters": c["monsters"], "lessons": c["lessons"],
        "runs": c["runs"], "streak": user.streak, "level": level,
        "gold": user.gold, "xp": user.xp, "raid": raid.damage if raid else 0,
        "perfect": c["perfect_lessons"],
    }
    have = set(UserAchievement.objects.filter(user=user).values_list("achievement_id", flat=True))
    unlocked = []
    for a in Achievement.objects.all():
        if a.code in have:
            continue
        if metrics.get(a.metric, 0) >= a.target:
            UserAchievement.objects.get_or_create(
                user=user, achievement=a,
                defaults={"unlocked_at": timezone.now().isoformat(timespec="seconds")},
            )
            grant(user, xp=a.reward_xp)
            unlocked.append({"code": a.code, "name": a.name, "icon": a.icon, "xp": a.reward_xp})
    return unlocked
