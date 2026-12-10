"""Магазин, инвентарь, награды, квесты, рейд и рейтинг."""
import random
import time
from datetime import date, timedelta

from django.utils import timezone

from accounts.services import (
    check_achievements,
    counters,
    equipped_bonuses,
    grant,
    level_info,
)
from gamification.models import (
    Achievement,
    Daily,
    Inventory,
    Product,
    Quest,
    Raid,
    RaidHit,
    UserAchievement,
    UserQuest,
)
from gamification import progression

DAILY_POOL = [
    {"code": "d_quiz", "title": "Реши {t} заданий", "metric": "quizzes", "target": 5, "xp": 60, "gold": 25},
    {"code": "d_monster", "title": "Выполни {t} практики", "metric": "monsters", "target": 2, "xp": 80, "gold": 40},
    {"code": "d_xp", "title": "Заработай {t} XP за день", "metric": "xp", "target": 150, "xp": 50, "gold": 20},
    {"code": "d_lesson", "title": "Пройди {t} урок до конца", "metric": "lessons", "target": 1, "xp": 100, "gold": 50},
    {"code": "d_run", "title": "Запусти код {t} раза в редакторе", "metric": "runs", "target": 3, "xp": 40, "gold": 15},
]
DAILY_CHEST_REWARD = {"xp": 150, "gold": 100, "gems": 2}


def _today():
    return timezone.localdate().isoformat()


# ---------------------------------------------------------------- магазин
def shop_items(user):
    owned = {row.product_id: row.qty for row in Inventory.objects.filter(user=user)}
    equipped = user.equipped or {}
    lessons_done = counters(user).get("lessons", 0)
    items = []
    for product in Product.objects.all():
        effect = product.effect or {}
        need = int(effect.get("unlockLessons", 0) or 0)
        unique = product.category in ("weapon", "armor", "cosmetic") or (
            product.category == "pet" and not effect.get("hatch")
        )
        qty = owned.get(product.id, 0)
        items.append({
            "product": product, "effect": effect, "owned": qty,
            "equipped": product.id in equipped.values(),
            "unique": unique, "unlock_lessons": need,
            "locked": lessons_done < need, "unlock_left": max(0, need - lessons_done),
            "affordable": user.gold >= product.price,
            "can_buy": lessons_done >= need and user.gold >= product.price
            and not (unique and qty > 0),
        })
    locked = [i for i in items if i["locked"]]
    next_unlock = min(locked, key=lambda i: (i["unlock_left"], i["product"].price)) if locked else None
    return {"items": items, "next_unlock": next_unlock, "lessons_done": lessons_done}


def buy_product(user, product_id):
    product = Product.objects.filter(pk=product_id).first()
    if product is None:
        raise ValueError("Товар не найден")
    effect = product.effect or {}
    need = int(effect.get("unlockLessons", 0) or 0)
    lessons_done = counters(user).get("lessons", 0)
    if lessons_done < need:
        raise ValueError(f"Откроется после {need} пройденных уроков (сейчас {lessons_done})")
    unique = product.category in ("weapon", "armor", "cosmetic") or (
        product.category == "pet" and not effect.get("hatch")
    )
    row = Inventory.objects.filter(user=user, product=product).first()
    if unique and row and row.qty > 0:
        raise ValueError("Этот предмет уже есть в коллекции")
    if user.gold < product.price:
        raise ValueError(f"Не хватает золота: нужно {product.price}, у тебя {user.gold}")
    grant(user, gold=-product.price)
    if row:
        row.qty += 1
        row.save(update_fields=["qty"])
    else:
        Inventory.objects.create(
            user=user, product=product, qty=1,
            acquired_at=timezone.now().isoformat(timespec="seconds"),
        )
    unlocked = check_achievements(user)
    return {"product": product, "unlocked": unlocked}


# ---------------------------------------------------------------- инвентарь
def inventory_items(user):
    equipped = user.equipped or {}
    pet_xp = user.pet_xp or {}
    pet_progress = {pid: progression.pet_info(pid, pet_xp.get(pid, 0)) for pid in progression.PETS}
    rows = Inventory.objects.filter(user=user, qty__gt=0).select_related("product").order_by(
        "product__category", "product__order_idx"
    )
    items = []
    for row in rows:
        items.append({
            "row": row, "product": row.product, "effect": row.product.effect or {},
            "equipped": row.product_id in equipped.values(),
            "pet_info": pet_progress.get(row.product_id),
        })
    return {
        "items": items, "equipped": equipped, "pet_progress": pet_progress,
        "bonuses": equipped_bonuses(user),
    }


def _add_item(user, product_id, qty=1):
    product = Product.objects.get(pk=product_id)
    row = Inventory.objects.filter(user=user, product=product).first()
    if row:
        row.qty += qty
        row.save(update_fields=["qty"])
    else:
        Inventory.objects.create(
            user=user, product=product, qty=qty,
            acquired_at=timezone.now().isoformat(timespec="seconds"),
        )
    return product


def _consume(row):
    row.qty -= 1
    if row.qty <= 0:
        row.delete()
    else:
        row.save(update_fields=["qty"])


def use_item(user, product_id):
    row = Inventory.objects.filter(user=user, product_id=product_id, qty__gt=0).select_related("product").first()
    if row is None:
        raise ValueError("Этого предмета нет в инвентаре")
    product = row.product
    effect = product.effect or {}
    category = product.category
    equipped = dict(user.equipped or {})
    message = ""

    if category in ("weapon", "armor"):
        if equipped.get(category) == product.id:
            equipped.pop(category, None)
            message = f"{product.name} снят"
        else:
            equipped[category] = product.id
            message = f"{product.name} экипирован"
        user.equipped = equipped
        user.save(update_fields=["equipped"])
    elif category == "pet":
        if effect.get("hatch"):
            pool = {
                "common": ["pet_snake"], "rare": ["pet_owl"],
                "legendary": ["pet_fox", "pet_dragon"],
            }[effect["hatch"]]
            got = random.choice(pool)
            _consume(row)
            pet_xp = dict(user.pet_xp or {})
            if Inventory.objects.filter(user=user, product_id=got, qty__gt=0).exists():
                pet_xp[got] = int(pet_xp.get(got, 0) or 0) + 10
                user.pet_xp = pet_xp
                user.save(update_fields=["pet_xp"])
                pet = Product.objects.get(pk=got)
                message = f"{pet.name} уже в коллекции — +10 XP питомцу"
            else:
                pet = _add_item(user, got)
                message = f"Из яйца вылупился {pet.name} {pet.icon}!"
        else:
            if equipped.get("pet") == product.id:
                equipped.pop("pet", None)
                message = f"{product.name} отправлен отдыхать"
            else:
                equipped["pet"] = product.id
                message = f"{product.name} теперь в отряде"
            user.equipped = equipped
            user.save(update_fields=["equipped"])
    elif category == "cosmetic":
        if effect.get("avatar"):
            user.avatar = effect["avatar"]
            user.save(update_fields=["avatar"])
            message = f"Аватар изменён на {effect['avatar']}"
    elif category == "consumable":
        parts = []
        if effect.get("heal"):
            grant(user, hp=int(effect["heal"]))
            parts.append(f"Здоровье {'+' if effect['heal'] > 0 else ''}{effect['heal']}")
        if effect.get("mana"):
            grant(user, mp=int(effect["mana"]))
            parts.append(f"Энергия +{effect['mana']}")
        if effect.get("boost"):
            boosters = dict(user.boosters or {})
            boosters[effect["boost"]] = time.time() + int(effect.get("seconds", 1800))
            user.boosters = boosters
            user.save(update_fields=["boosters"])
            parts.append(f"Бустер «{effect['boost']}» активирован")
        if effect.get("freeHint"):
            parts.append("Шпаргалка готова: следующая подсказка бесплатна")
        else:
            _consume(row)
        message = " · ".join(parts)
    elif category == "booster":
        if effect.get("shield"):
            equipped["shield"] = True
            user.equipped = equipped
            user.save(update_fields=["equipped"])
            message = "Щит серии активирован"
        else:
            boosters = dict(user.boosters or {})
            boosters[effect.get("boost", "xp")] = time.time() + int(effect.get("seconds", 3600))
            user.boosters = boosters
            user.save(update_fields=["boosters"])
            message = (
                f"Бустер ×2 {effect.get('boost')} "
                f"на {int(effect.get('seconds', 3600) // 60)} мин"
            )
        _consume(row)
    return {"message": message or "Предмет использован", "bonuses": equipped_bonuses(user)}


# ---------------------------------------------------------------- задания дня
def _daily_row(user):
    row, created = Daily.objects.get_or_create(
        user=user, day=_today(), defaults={"data": {"base": {}}}
    )
    if created or "base" not in (row.data or {}):
        base = {
            "quizzes": counters(user).get("quizzes", 0),
            "monsters": counters(user).get("monsters", 0),
            "runs": counters(user).get("runs", 0),
            "lessons": counters(user).get("lessons", 0),
            "xp": _today_xp(user),
        }
        row.data = {**(row.data or {}), "base": base}
        row.save(update_fields=["data"])
    return row


def _today_xp(user):
    from analytics.models import Activity

    act = Activity.objects.filter(user=user, day=_today()).first()
    return act.xp if act else 0


def daily_quests(user):
    row = _daily_row(user)
    data = row.data or {}
    base = data.get("base", {})
    claimed = data.get("claimed", [])
    c = counters(user)
    current = {
        "quizzes": c["quizzes"], "monsters": c["monsters"], "runs": c["runs"],
        "lessons": c["lessons"], "xp": _today_xp(user),
    }
    out = []
    for task in DAILY_POOL:
        metric = task["metric"]
        progress = max(0, min(task["target"], current.get(metric, 0) - base.get(metric, 0)))
        out.append({
            "code": task["code"], "title": task["title"].format(t=task["target"]),
            "metric": metric, "target": task["target"], "progress": progress,
            "done": progress >= task["target"], "claimed": task["code"] in claimed,
            "reward": {"xp": task["xp"], "gold": task["gold"]},
        })
    return out


def daily_chest(user):
    data = (_daily_row(user).data or {})
    quests = daily_quests(user)
    total = len(quests)
    claimed = sum(1 for q in quests if q["claimed"])
    return {
        "total": total, "claimed": claimed, "ready": total > 0 and claimed >= total,
        "claimed_today": bool(data.get("chest")), "reward": dict(DAILY_CHEST_REWARD),
    }


def claim_daily(user, code):
    task = next((x for x in DAILY_POOL if x["code"] == code), None)
    if task is None:
        raise ValueError("Нет такого задания")
    item = next((x for x in daily_quests(user) if x["code"] == code), None)
    if not item or not item["done"]:
        raise ValueError("Задание ещё не выполнено")
    if item["claimed"]:
        raise ValueError("Награда уже получена")
    row = _daily_row(user)
    data = dict(row.data or {})
    data.setdefault("claimed", []).append(code)
    row.data = data
    row.save(update_fields=["data"])
    return grant(user, xp=task["xp"], gold=task["gold"])


def claim_daily_chest(user):
    state = daily_chest(user)
    if state["claimed_today"]:
        raise ValueError("Сундук дня уже открыт")
    if not state["ready"]:
        left = max(0, state["total"] - state["claimed"])
        raise ValueError(f"Сначала забери награды за задания дня: осталось {left}")
    row = _daily_row(user)
    data = dict(row.data or {})
    data["chest"] = True
    row.data = data
    row.save(update_fields=["data"])
    return grant(user, **DAILY_CHEST_REWARD)


# ---------------------------------------------------------------- кампания
def campaign_quests(user):
    c = counters(user)
    from analytics.models import Activity

    total_xp = sum(Activity.objects.filter(user=user).values_list("xp", flat=True))
    hit = RaidHit.objects.filter(user=user).first()
    metrics = {
        "quizzes": c["quizzes"], "monsters": c["monsters"], "lessons": c["lessons"],
        "runs": c["runs"], "streak": user.streak, "level": level_info(user.xp)["level"],
        "xp": total_xp, "raid": hit.damage if hit else 0, "bugs": c["bugs"],
    }
    out = []
    for quest in Quest.objects.all().order_by("target"):
        progress = min(quest.target, metrics.get(quest.metric, 0))
        row, _ = UserQuest.objects.get_or_create(
            user=user, quest=quest, defaults={"progress": progress}
        )
        if row.progress != progress:
            row.progress = progress
            row.save(update_fields=["progress"])
        out.append({
            "quest": quest, "progress": progress, "done": progress >= quest.target,
            "claimed": row.claimed,
        })
    return out


def claim_quest(user, code):
    quest = Quest.objects.filter(pk=code).first()
    if quest is None:
        raise ValueError("Квест не найден")
    item = next((x for x in campaign_quests(user) if x["quest"].code == code), None)
    if item is None or not item["done"]:
        raise ValueError("Квест ещё не выполнен")
    if item["claimed"]:
        raise ValueError("Награда уже получена")
    row = UserQuest.objects.get(user=user, quest=quest)
    row.claimed = True
    row.save(update_fields=["claimed"])
    if quest.reward_item:
        _add_item(user, quest.reward_item)
    return grant(user, xp=quest.reward_xp, gold=quest.reward_gold)


# ---------------------------------------------------------------- планы и карты
def week_plan(user):
    from analytics.models import Activity

    days = [(date.today() - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    rows = {r.day: r for r in Activity.objects.filter(user=user, day__gte=days[0])}
    lessons = sum(rows.get(d).lessons if rows.get(d) else 0 for d in days)
    tasks = sum(rows.get(d).tasks if rows.get(d) else 0 for d in days)
    xp = sum(rows.get(d).xp if rows.get(d) else 0 for d in days)
    active = sum(1 for d in days if rows.get(d) and rows.get(d).xp > 0)
    plan = [
        {"title": "Пройти 3 урока", "progress": min(lessons, 3), "target": 3},
        {"title": "Решить 10 задач", "progress": min(tasks, 10), "target": 10},
        {"title": "Заработать 500 XP", "progress": min(xp, 500), "target": 500},
        {"title": "Учиться 5 дней", "progress": min(active, 5), "target": 5},
    ]
    for item in plan:
        item["done"] = item["progress"] >= item["target"]
        item["pct"] = round(item["progress"] / item["target"] * 100) if item["target"] else 0
    return plan


def streak_calendar(user):
    from analytics.models import Activity

    since = (date.today() - timedelta(days=27)).isoformat()
    rows = {r.day: r for r in Activity.objects.filter(user=user, day__gte=since)}
    names = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    out = []
    for i in range(6, -1, -1):
        d = date.today() - timedelta(days=i)
        key = d.isoformat()
        row = rows.get(key)
        out.append({
            "day": key, "label": names[d.weekday()], "xp": row.xp if row else 0,
            "active": bool(row and row.xp > 0), "today": i == 0,
        })
    return out


def heatmap(user, weeks=12):
    from analytics.models import Activity

    start = (date.today() - timedelta(days=weeks * 7 - 1)).isoformat()
    rows = {r.day: r for r in Activity.objects.filter(user=user, day__gte=start)}
    out = []
    for i in range(weeks * 7 - 1, -1, -1):
        d = date.today() - timedelta(days=i)
        row = rows.get(d.isoformat())
        out.append({
            "day": d.isoformat(), "xp": row.xp if row else 0,
            "tasks": row.tasks if row else 0, "minutes": row.minutes if row else 0,
        })
    return out


# ---------------------------------------------------------------- достижения, рейд, рейтинг
def achievements(user):
    have = {
        row.achievement_id: row.unlocked_at
        for row in UserAchievement.objects.filter(user=user)
    }
    return [
        {"achievement": a, "unlocked": a.code in have, "unlocked_at": have.get(a.code)}
        for a in Achievement.objects.all().order_by("target")
    ]


def raid_payload(user=None):
    raid = Raid.objects.filter(id=1).first()
    if raid is None:
        return None
    top = []
    for hit in RaidHit.objects.select_related("user").order_by("-damage")[:5]:
        top.append({
            "nick": hit.user.nick, "avatar": hit.user.avatar, "damage": hit.damage,
        })
    mine = RaidHit.objects.filter(user=user).first() if user else None
    return {
        "name": raid.name, "icon": raid.icon, "hp": raid.hp, "hp_max": raid.hp_max,
        "generation": raid.generation,
        "pct": round(raid.hp / raid.hp_max * 100, 1) if raid.hp_max else 0,
        "top": top, "my_damage": mine.damage if mine else 0,
    }


def leaderboard(user=None, limit=20):
    from accounts.models import User

    limit = max(1, min(int(limit or 20), 50))
    rows = list(User.objects.order_by("-xp", "id")[:limit])
    leaders = [{
        "rank": i + 1, "user": u, "level": level_info(u.xp)["level"],
        "me": bool(user and user.id == u.id),
    } for i, u in enumerate(rows)]
    mine = None
    if user and user.is_authenticated:
        rank = User.objects.filter(xp__gt=user.xp).count() + 1
        mine = {"rank": rank, "level": level_info(user.xp)["level"]}
    total = User.objects.count()
    return {"leaders": leaders, "me": mine, "total": total}
