"""Игровая механика уроков: скрытие ответов, проверка решений, награды."""
import ast
import json
import math
import re

import db
import progression

XP_BY_TYPE = {
    "quiz_choice": 10, "quiz_extra": 10, "quiz_equivalent": 12, "quiz_compare": 12,
    "quiz_whatif": 12, "quiz_fix": 14, "quiz_multi": 15, "quiz_fill": 12, "quiz_input": 12,
    "quiz_match": 20, "quiz_parsons": 20, "quiz_assemble": 22, "quiz_trace": 25, "quiz_hotspot": 15,
    "quiz_output": 26, "quiz_expr": 28, "quiz_bugline": 22, "quiz_blitz": 30,
}
GOLD_BY_TYPE = {k: 5 for k in XP_BY_TYPE}
GOLD_BY_TYPE.update({"quiz_match": 8, "quiz_parsons": 8, "quiz_assemble": 9, "quiz_trace": 10,
                     "quiz_output": 10, "quiz_expr": 10, "quiz_bugline": 8, "quiz_blitz": 10})

SECRET_KEYS = {"correctIdx", "correctIdxs", "extraIdx", "answer", "accept", "correctPairs",
               "correctOrder", "correctLines", "solutionOrder", "answerLine", "solution",
               "expectedOutput", "requiredPattern", "forbiddenPattern", "tests", "hint",
               "successMsg", "errorMsg"}

_BINOPS = {
    ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b,
    ast.FloorDiv: lambda a, b: a // b, ast.Mod: lambda a, b: a % b,
    ast.Pow: lambda a, b: a ** b,
}


def _eval_math(node):
    """Безопасно считает арифметическое выражение из чисел и операторов."""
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
    return t.startswith("quiz_")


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
            out["data"].pop("target", None)  # эталонная сцена — ответ, его нельзя отдавать в браузер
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


def lesson_blocks(lesson_row):
    return db.jload(lesson_row["blocks"], [])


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
            return (int(answer) == int(d.get("correctIdx", -1))), (ok_msg if int(answer) == int(d.get("correctIdx", -1)) else err_msg)
        except Exception:
            return False, err_msg

    if t == "quiz_extra":
        try:
            good = int(answer) == int(d.get("extraIdx", -1))
        except Exception:
            good = False
        return good, ok_msg if good else err_msg

    if t == "quiz_multi":
        correct = set(int(i) for i in d.get("correctIdxs", []))
        try:
            chosen = set(int(i) for i in (answer or []))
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
        order = d.get("correctOrder") or []
        try:
            chosen = [int(x) for x in (answer or [])]
        except Exception:
            chosen = []
        good = chosen == [int(x) for x in order]
        return good, ok_msg if good else err_msg

    if t == "quiz_assemble":
        correct = [int(x) for x in (d.get("correctLines") or [])]
        try:
            chosen = [int(x) for x in (answer or [])]
        except Exception:
            chosen = []
        good = chosen == correct
        return good, ok_msg if good else err_msg

    if t == "quiz_output":
        correct = [int(x) for x in (d.get("correctOrder") or [])]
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
        score = 0
        for value, item in zip(given, items):
            if value is not None and bool(value) == bool(item.get("answer")):
                score += 1
        total = len(items)
        need = int(d.get("passScore") or max(1, round(total * 0.7)))
        good = score >= need
        if good:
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
            chosen = set(int(i) for i in (answer or []))
        except Exception:
            chosen = set()
        good = chosen == targets and bool(targets)
        return good, ok_msg if good else err_msg

    return False, "Этот тип блока не проверяется"


def progress_row(user_id, lesson_id):
    r = db.one("SELECT * FROM progress WHERE user_id=? AND lesson_id=?", (user_id, lesson_id))
    if not r:
        db.ex("INSERT INTO progress(user_id, lesson_id, updated_at) VALUES(?,?,?)", (user_id, lesson_id, db.now()))
        r = db.one("SELECT * FROM progress WHERE user_id=? AND lesson_id=?", (user_id, lesson_id))
    return r


def progress_dict(user_id, lesson_row):
    r = progress_row(user_id, lesson_row["id"])
    blocks = lesson_blocks(lesson_row)
    req = required_blocks(blocks)
    solved = db.jload(r["solved"], [])
    defeated = db.jload(r["defeated"], [])
    done_ids = set(solved) | set(defeated)
    done = sum(1 for b in req if b["id"] in done_ids)
    total = len(req)
    return {
        "solved": solved, "defeated": defeated, "hints": db.jload(r["hints"], []),
        "drafts": db.jload(r["drafts"], {}), "completed": bool(r["completed"]),
        "done": done, "total": total, "pct": round(done / total * 100) if total else 0,
        "seconds": r["seconds"],
    }


def mark_solved(user_id, lesson_id, block_id, monster=False):
    r = progress_row(user_id, lesson_id)
    key = "defeated" if monster else "solved"
    items = db.jload(r[key], [])
    if block_id not in items:
        items.append(block_id)
    db.ex(f"UPDATE progress SET {key}=?, updated_at=? WHERE user_id=? AND lesson_id=?",
          (json.dumps(items), db.now(), user_id, lesson_id))
    return items


def equipped_bonuses(user):
    eq, products = db.equipped_effects(user)
    bonuses = progression.compute(eq, products, db.jload(user["pet_xp"], {}))
    boosters = db.active_boosters(user)
    if "damage" in boosters:
        bonuses["damage"] += 0.5
    return bonuses


def try_complete(user_id, lesson_row):
    """Завершение урока: все испытания и монстры закрыты."""
    pr = progress_dict(user_id, lesson_row)
    if pr["completed"]:
        return None, "Урок уже пройден"
    if pr["total"] and pr["done"] < pr["total"]:
        return None, f"Осталось испытаний: {pr['total'] - pr['done']}"
    db.ex("UPDATE progress SET completed=1, updated_at=? WHERE user_id=? AND lesson_id=?",
          (db.now(), user_id, lesson_row["id"]))
    db.bump(user_id, "lessons", 1)
    if not pr["hints"]:
        db.bump(user_id, "perfect_lessons", 1)
    db.touch_activity(user_id, lessons=1)
    gear = equipped_bonuses(db.one("SELECT * FROM users WHERE id=?", (user_id,)))
    rewards = db.grant(user_id, xp=60, gold=25, gems=1 + gear["gemPerLesson"], hp=10, mp=10)
    unlocked = db.check_achievements(user_id)
    return {"rewards": rewards, "unlocked": unlocked, "perfect": not pr["hints"]}, None
