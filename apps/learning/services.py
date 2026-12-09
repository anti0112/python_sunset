"""Проверка заданий, прогресс урока и награды."""
import ast
import json
import math
import re

from django.db import transaction
from django.utils import timezone

from accounts.services import (
    bump,
    check_achievements,
    equipped_bonuses,
    grant,
    level_info,
    touch_activity,
)
from gamification.models import UserSkill
from learning.models import Attempt, Progress

XP_BY_TYPE = {
    "quiz_choice": 10, "quiz_extra": 10, "quiz_equivalent": 12, "quiz_compare": 12,
    "quiz_whatif": 12, "quiz_fix": 14, "quiz_multi": 15, "quiz_fill": 12, "quiz_input": 12,
    "quiz_match": 20, "quiz_parsons": 20, "quiz_assemble": 22, "quiz_trace": 25,
    "quiz_hotspot": 15, "quiz_output": 26, "quiz_expr": 28, "quiz_bugline": 22,
    "quiz_blitz": 30,
}
GOLD_BY_TYPE = {k: 5 for k in XP_BY_TYPE}
GOLD_BY_TYPE.update({
    "quiz_match": 8, "quiz_parsons": 8, "quiz_assemble": 9, "quiz_trace": 10,
    "quiz_output": 10, "quiz_expr": 10, "quiz_bugline": 8, "quiz_blitz": 10,
})

SECRET_KEYS = {
    "correctIdx", "correctIdxs", "extraIdx", "answer", "accept", "correctPairs",
    "correctOrder", "correctLines", "solutionOrder", "answerLine", "solution",
    "expectedOutput", "requiredPattern", "forbiddenPattern", "tests", "hint",
    "successMsg", "errorMsg",
}

_BINOPS = {
    ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b,
    ast.FloorDiv: lambda a, b: a // b, ast.Mod: lambda a, b: a % b,
    ast.Pow: lambda a, b: a ** b,
}


def _eval_math(node):
    if isinstance(node, ast.Expression):
        return _eval_math(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        val = _eval_math(node.operand)
        return -val if isinstance(node.op, ast.USub) else val
    if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
        left, right = _eval_math(node.left), _eval_math(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("слишком большая степень")
        return _BINOPS[type(node.op)](left, right)
    raise ValueError("недопустимое выражение")


def eval_math(expression):
    value = _eval_math(ast.parse(expression, mode="eval"))
    if not math.isfinite(float(value)) or abs(float(value)) > 1e15:
        raise ValueError("слишком большое число")
    return value


def is_quiz(t):
    return str(t).startswith("quiz_")


def sanitize_block(block):
    """Убирает из блока всё, что может подсказать ответ."""
    t, d = block["type"], dict(block.get("data") or {})
    out = {"id": block.get("id"), "type": t, "data": {}}
    for k, v in d.items():
        if k in SECRET_KEYS:
            continue
        out["data"][k] = v
    if t == "quiz_trace":
        rows = d.get("rows") or []
        out["data"]["rows"] = [[(row[0] if row else "")] + [""] * (len(row) - 1) for row in rows]
        out["data"]["cols"] = len(d.get("headers") or [])
    if t == "quiz_hotspot":
        out["data"]["parts"] = [{"text": p.get("text", "")} for p in (d.get("parts") or [])]
    if t == "quiz_output":
        out["data"]["outputCount"] = len(d.get("correctOrder") or [])
    if t == "quiz_blitz":
        items = d.get("items") or []
        out["data"]["items"] = [{"text": it.get("text", ""), "code": it.get("code", "")} for it in items]
        out["data"]["seconds"] = int(d.get("seconds") or 45)
        out["data"]["passScore"] = int(d.get("passScore") or max(1, round(len(items) * 0.7)))
    if t == "monster":
        out["data"]["testsCount"] = len(d.get("tests") or []) + (1 if d.get("expectedOutput") else 0)
        out["data"]["hasHint"] = bool(d.get("hint"))
    elif t in ("canvas", "maze"):
        out["data"]["testsCount"] = 1
        out["data"]["hasHint"] = bool(d.get("hint"))
        if t == "canvas":
            out["data"].pop("target", None)
    elif is_quiz(t):
        out["data"]["hasHint"] = bool(d.get("hint"))
    if t in ("monster", "canvas", "maze"):
        reward = d.get("reward") or {}
        out["data"]["xp"] = reward.get("xp", 60)
        out["data"]["gold"] = reward.get("gold", 15)
    else:
        out["data"]["xp"] = XP_BY_TYPE.get(t, 0) if is_quiz(t) else 0
        out["data"]["gold"] = GOLD_BY_TYPE.get(t, 0) if is_quiz(t) else 0
    return out


def lesson_blocks(lesson):
    return list(lesson.blocks or [])


def find_block(blocks, block_id):
    for b in blocks:
        if str(b.get("id")) == str(block_id):
            return b
    return None


def required_blocks(blocks):
    return [b for b in blocks if is_quiz(b["type"]) or b["type"] in ("monster", "canvas", "maze")]


def norm(s):
    return re.sub(r"\s+", " ", str(s if s is not None else "").strip()).lower().replace("ё", "е")


def num_eq(a, b):
    try:
        return abs(float(str(a).replace(",", ".")) - float(str(b).replace(",", "."))) < 1e-9
    except Exception:
        return False


def cell_eq(a, b):
    return norm(a) == norm(b) or num_eq(a, b)


def check_answer(block, answer):
    """Возвращает (верно?, сообщение)."""
    t, d = block["type"], block.get("data") or {}
    ok_msg = d.get("successMsg") or "Верно!"
    err_msg = d.get("errorMsg") or "Неверно — попробуй ещё раз."

    if t in ("quiz_choice", "quiz_equivalent", "quiz_compare", "quiz_whatif", "quiz_fix"):
        try:
            good = int(answer) == int(d.get("correctIdx", -1))
        except Exception:
            good = False
        return good, ok_msg if good else err_msg

    if t == "quiz_extra":
        try:
            good = int(answer) == int(d.get("extraIdx", -1))
        except Exception:
            good = False
        return good, ok_msg if good else err_msg

    if t == "quiz_multi":
        correct = {int(i) for i in d.get("correctIdxs", [])}
        try:
            chosen = {int(i) for i in (answer or [])}
        except Exception:
            chosen = set()
        good = chosen == correct and bool(correct)
        return good, ok_msg if good else err_msg

    if t in ("quiz_fill", "quiz_input"):
        variants = [d.get("answer", "")] + list(d.get("accept") or [])
        good = any(norm(answer) == norm(v) or num_eq(answer, v) for v in variants if str(v).strip())
        return good, ok_msg if good else err_msg

    if t == "quiz_match":
        pairs = d.get("correctPairs") or []
        try:
            chosen = [int(x) for x in (answer or [])]
        except Exception:
            chosen = []
        good = len(chosen) == len(pairs) and all(a == b for a, b in zip(chosen, pairs))
        return good, ok_msg if good else err_msg

    if t == "quiz_parsons":
        order = [int(x) for x in (d.get("correctOrder") or [])]
        try:
            chosen = [int(x) for x in (answer or [])]
        except Exception:
            chosen = []
        good = chosen == order
        return good, ok_msg if good else err_msg

    if t in ("quiz_assemble", "quiz_output"):
        key = "correctLines" if t == "quiz_assemble" else "correctOrder"
        correct = [int(x) for x in (d.get(key) or [])]
        try:
            chosen = [int(x) for x in (answer or [])]
        except Exception:
            chosen = []
        good = chosen == correct
        return good, ok_msg if good else err_msg

    if t == "quiz_expr":
        tokens = d.get("tokens") or []
        try:
            chosen = [int(x) for x in (answer or [])]
        except Exception:
            chosen = []
        if sorted(chosen) != list(range(len(tokens))):
            return False, "Используй все токены ровно по одному разу."
        expression = " ".join(str(tokens[i]) for i in chosen)
        try:
            value = eval_math(expression)
        except Exception:
            return False, "Из этих токенов не получается корректное выражение — проверь скобки."
        target = d.get("target", 0)
        try:
            good = abs(float(value) - float(target)) < 1e-9
        except Exception:
            good = False
        return good, ok_msg if good else f"Получилось {value:g}, а нужно {float(target):g}."

    if t == "quiz_bugline":
        try:
            chosen = int(answer)
        except Exception:
            return False, err_msg
        good = chosen == int(d.get("answerLine", -1))
        return good, ok_msg if good else err_msg

    if t == "quiz_blitz":
        items = d.get("items") or []
        given = answer if isinstance(answer, list) else []
        if len(given) != len(items):
            return False, err_msg
        score = sum(
            1 for value, item in zip(given, items)
            if value is not None and bool(value) == bool(item.get("answer"))
        )
        total = len(items)
        need = int(d.get("passScore") or max(1, round(total * 0.7)))
        if score >= need:
            return True, f"{ok_msg} Верных: {score} из {total}."
        return False, f"Верных: {score} из {total}. Нужно минимум {need}."

    if t == "quiz_trace":
        rows = d.get("rows") or []
        given = answer or []
        if len(given) != len(rows):
            return False, err_msg
        for gr, br in zip(given, rows):
            if len(gr) + 1 != len(br):
                return False, err_msg
            for cell, expected in zip(gr, br[1:]):
                if not cell_eq(cell, expected):
                    return False, err_msg
        return True, ok_msg

    if t == "quiz_hotspot":
        targets = {i for i, p in enumerate(d.get("parts") or []) if p.get("target")}
        try:
            chosen = {int(i) for i in (answer or [])}
        except Exception:
            chosen = set()
        good = chosen == targets and bool(targets)
        return good, ok_msg if good else err_msg

    return False, "Этот тип блока не проверяется"


def progress_row(user, lesson):
    row, _ = Progress.objects.get_or_create(user=user, lesson=lesson)
    return row


def progress_dict(user, lesson):
    row = progress_row(user, lesson)
    blocks = lesson_blocks(lesson)
    req = required_blocks(blocks)
    solved = list(row.solved or [])
    defeated = list(row.defeated or [])
    done_ids = set(map(str, solved)) | set(map(str, defeated))
    done = sum(1 for b in req if str(b["id"]) in done_ids)
    total = len(req)
    return {
        "solved": solved, "defeated": defeated, "hints": list(row.hints or []),
        "drafts": row.drafts or {}, "completed": bool(row.completed),
        "done": done, "total": total, "pct": round(done / total * 100) if total else 0,
        "seconds": row.seconds,
    }


def mark_solved(user, lesson, block_id, monster=False):
    row = progress_row(user, lesson)
    key = "defeated" if monster else "solved"
    items = list(getattr(row, key) or [])
    if block_id not in items:
        items.append(str(block_id))
    setattr(row, key, items)
    row.updated_at = timezone.now().isoformat(timespec="seconds")
    row.save(update_fields=[key, "updated_at"])
    return items


def save_draft(user, lesson, block_id, code):
    row = progress_row(user, lesson)
    drafts = dict(row.drafts or {})
    drafts[str(block_id)] = str(code)[:20000]
    row.drafts = drafts
    row.updated_at = timezone.now().isoformat(timespec="seconds")
    row.save(update_fields=["drafts", "updated_at"])


def _touch_skill(user, skill, correct, seconds=0):
    row, _ = UserSkill.objects.get_or_create(user=user, skill=skill)
    row.attempts += 1
    row.correct += 1 if correct else 0
    row.seconds += int(seconds or 0)
    row.updated_at = timezone.now().isoformat(timespec="seconds")
    row.save(update_fields=["attempts", "correct", "seconds", "updated_at"])


def record_lesson_attempt(user, lesson, block, correct, seconds=0):
    _touch_skill(user, f"lesson:{lesson.id}", correct, seconds)
    _touch_skill(user, f"format:{block.get('type') or 'quiz'}", correct, seconds)


def _raid_damage(user, damage):
    from gamification.models import Raid, RaidHit

    raid = Raid.objects.filter(id=1).first()
    if not raid:
        return None
    hp = raid.hp - damage
    generation = raid.generation
    killed = False
    if hp <= 0:
        killed = True
        generation += 1
        hp_max = int(raid.hp_max * 1.35)
        from gamification.progression import boss_name

        raid.hp = hp_max
        raid.hp_max = hp_max
        raid.generation = generation
        raid.name = boss_name(generation)
        raid.updated_at = timezone.now().isoformat(timespec="seconds")
        raid.save()
        from django.db.models import F

        from accounts.models import User

        for uid in RaidHit.objects.filter(damage__gt=0).values_list("user_id", flat=True):
            User.objects.filter(id=uid).update(gems=F("gems") + 3)
        RaidHit.objects.all().delete()
    else:
        raid.hp = hp
        raid.updated_at = timezone.now().isoformat(timespec="seconds")
        raid.save(update_fields=["hp", "updated_at"])
    hit, _ = RaidHit.objects.get_or_create(user=user)
    hit.damage += damage
    hit.kills += 1 if killed else 0
    hit.save(update_fields=["damage", "kills"])
    return {"killed": killed, "generation": generation}


def check_quiz(user, lesson, block, answer, seconds=0):
    block_id = str(block["id"])
    row = progress_row(user, lesson)
    already = block_id in set(map(str, row.solved or []))
    correct, message = check_answer(block, answer)
    Attempt.objects.create(
        user=user, lesson=lesson, block_id=block_id, kind=block["type"],
        correct=correct, created_at=timezone.now().isoformat(timespec="seconds"),
    )
    record_lesson_attempt(user, lesson, block, correct, seconds)
    rewards, unlocked = {"xp": 0, "gold": 0}, []
    if correct and not already:
        mark_solved(user, lesson, block_id)
        rewards = grant(
            user, xp=XP_BY_TYPE.get(block["type"], 10),
            gold=GOLD_BY_TYPE.get(block["type"], 5), hp=2, mp=1, tasks=1,
        )
        bump(user, "quizzes", 1)
        _raid_damage(user, 2)
        unlocked = check_achievements(user)
    elif not correct and block["type"] != "quiz_blitz":
        bonuses = equipped_bonuses(user)
        loss = max(1, int(round(3 * (1 - min(0.9, bonuses["defense"])))))
        grant(user, hp=-loss)
        rewards = {"xp": 0, "gold": 0, "hp": -loss}
    return {
        "correct": correct, "already": already, "message": message,
        "rewards": rewards, "unlocked": unlocked,
        "progress": progress_dict(user, lesson),
    }


def check_blitz_item(lesson, block, index, value):
    items = (block.get("data") or {}).get("items") or []
    idx = int(index)
    if idx < 0 or idx >= len(items):
        raise ValueError("Неверный номер утверждения")
    return bool(value) == bool(items[idx].get("answer"))


def run_practice(user, lesson, block, code, stdin=""):
    from core import runner, scene

    bump(user, "runs", 1)
    kind = block["type"]
    d = block.get("data") or {}
    if kind == "canvas":
        result = scene.canvas_check(d, code)
    elif kind == "maze":
        result = scene.maze_check(d, code)
    else:
        result = runner.run_safe(
            code, stdin=stdin or d.get("stdin", ""), tests=d.get("tests"),
            expected_output=d.get("expectedOutput"),
            required_pattern=d.get("requiredPattern"),
            forbidden_pattern=d.get("forbiddenPattern"),
        )
    row = progress_row(user, lesson)
    already = str(block["id"]) in set(map(str, row.defeated or []))
    rewards, unlocked, defeated, raid = {"xp": 0, "gold": 0}, [], False, None
    if result.get("success") and not already:
        bonuses = equipped_bonuses(user)
        base_xp = (d.get("reward") or {}).get("xp", 60)
        gold = (d.get("reward") or {}).get("gold", 15)
        mark_solved(user, lesson, block["id"], monster=True)
        rewards = grant(user, xp=base_xp, gold=gold, hp=5, mp=2, tasks=1)
        if kind == "monster":
            bump(user, "monsters", 1)
            damage = int(round(base_xp * (1 + bonuses["damage"])))
            raid = _raid_damage(user, damage)
            result["raidDamage"] = damage
            result["raid"] = raid
        unlocked = check_achievements(user)
        defeated = True
    save_draft(user, lesson, block["id"], code)
    return {
        "result": result, "defeated": defeated, "already": already,
        "rewards": rewards, "unlocked": unlocked,
        "progress": progress_dict(user, lesson), "raid": raid,
    }


def use_hint(user, lesson, block):
    block_id = str(block["id"])
    hint = (block.get("data") or {}).get("hint") or "Подсказки к этому блоку нет — перечитай теорию выше."
    row = progress_row(user, lesson)
    used = list(row.hints or [])
    if block_id in used:
        return {"hint": hint, "cost": 0, "repeated": True}
    from gamification.models import Inventory

    ticket = Inventory.objects.filter(user=user, product_id="cheatsheet", qty__gt=0).first()
    if ticket:
        ticket.qty -= 1
        if ticket.qty <= 0:
            ticket.delete()
        else:
            ticket.save(update_fields=["qty"])
        cost = 0
        free_ticket = True
    else:
        if user.mp < 10:
            raise ValueError(
                "Недостаточно энергии. Она восстанавливается за правильные ответы и новую активность."
            )
        grant(user, mp=-10)
        cost = 10
        free_ticket = False
    used.append(block_id)
    row.hints = used
    row.save(update_fields=["hints"])
    bump(user, "hints", 1)
    return {"hint": hint, "cost": cost, "freeTicket": free_ticket}


def try_complete(user, lesson):
    pr = progress_dict(user, lesson)
    if pr["completed"]:
        return None, "Урок уже пройден"
    if pr["total"] and pr["done"] < pr["total"]:
        return None, f"Осталось испытаний: {pr['total'] - pr['done']}"
    row = progress_row(user, lesson)
    row.completed = True
    row.save(update_fields=["completed", "updated_at"])
    bump(user, "lessons", 1)
    if not pr["hints"]:
        bump(user, "perfect_lessons", 1)
    touch_activity(user, lessons=1)
    gear = equipped_bonuses(user)
    rewards = grant(user, xp=60, gold=25, gems=1 + gear["gemPerLesson"], hp=10, mp=10)
    unlocked = check_achievements(user)
    return {"rewards": rewards, "unlocked": unlocked, "perfect": not pr["hints"]}, None
