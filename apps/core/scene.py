"""Визуальные задания: холст с фигурами и робот-лабиринт.

Код ученика не меняет состояние напрямую: он печатает служебные команды,
сервер их разбирает и проверяет сцену. Это исключает подмену результата
из браузера и позволяет показать на экране то, что действительно нарисовал
или прошёл код.
"""
import json
import math
import re

from . import runner

DRAW_PREFIX = "@@PQDRAW"
MOVE_PREFIX = "@@PQMOVE"
MAX_SHAPES = 120
MAX_COMMANDS = 300
MAX_FRAMES = 420

CANVAS_W = 320
CANVAS_H = 200

COLORS = {
    "ink": "#241f3a", "coral": "#ef6a4c", "yellow": "#ffc93c", "mint": "#4fb286",
    "blue": "#3f7bd8", "red": "#d64545", "white": "#ffffff", "sky": "#bfe3f2",
    "brown": "#9a6b45", "green": "#2f9e5f", "orange": "#f08a3c", "pink": "#f4a6b8",
    "gray": "#8a8298", "sand": "#f3e3c9",
}

CANVAS_PRELUDE = """# --- Холст: рисуй фигуры ---
import json as _json

def _emit(op, **kw):
    kw["op"] = op
    print("@@PQDRAW " + _json.dumps(kw, ensure_ascii=False))

def rect(x, y, w, h, color="coral"):
    _emit("rect", x=x, y=y, w=w, h=h, color=color)

def circle(x, y, r, color="coral"):
    _emit("circle", x=x, y=y, r=r, color=color)

def line(x1, y1, x2, y2, color="ink", width=3):
    _emit("line", x1=x1, y1=y1, x2=x2, y2=y2, color=color, width=width)

def text(x, y, text, color="ink", size=16):
    _emit("text", x=x, y=y, text=text, color=color, size=size)

def emoji(x, y, symbol, size=28):
    _emit("emoji", x=x, y=y, symbol=symbol, size=size)

# --- твой код ниже ---
"""

MAZE_PRELUDE = """# --- Робот: управляй движением ---
def move(steps=1):
    print("@@PQMOVE MOVE", steps)

def turn_left():
    print("@@PQMOVE LEFT")

def turn_right():
    print("@@PQMOVE RIGHT")

# --- твой код ниже ---
"""

DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1)]  # right, down, left, up


# ---------------------------------------------------------------- общее
def clean_output(stdout, prefix):
    lines = [line for line in (stdout or "").splitlines() if not line.strip().startswith(prefix)]
    return "\n".join(lines).strip()


def shift_error(error, prelude):
    offset = prelude.count("\n")

    def shift(match):
        line = int(match.group(1))
        return f"строка {max(1, line - offset)}"

    return re.sub(r"строка (\d+)", shift, error or "")


def pattern_error(config, code):
    required = config.get("requiredPattern")
    if required:
        try:
            if not re.search(required, code, re.S | re.I):
                return "Задание требует определённой конструкции — прочитай условие ещё раз."
        except re.error:
            pass
    forbidden = config.get("forbiddenPattern")
    if forbidden:
        try:
            if re.search(forbidden, code, re.S | re.I):
                return "В решении использован запрещённый приём."
        except re.error:
            pass
    return ""


def _num(value, default=0.0, lo=-2000.0, hi=2000.0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(number):
        return default
    return round(max(lo, min(hi, number)), 2)


def _color(value):
    if isinstance(value, str):
        key = value.strip().lower()
        if key in COLORS:
            return COLORS[key]
        if re.fullmatch(r"#[0-9a-f]{3}|#[0-9a-f]{6}", key):
            return key
    return COLORS["ink"]


def _text(value, limit=60):
    return str(value if value is not None else "")[:limit]


# ---------------------------------------------------------------- холст
def normalize_shape(raw):
    """Приводит фигуру к безопасному виду: только известные поля и числа."""
    if not isinstance(raw, dict):
        return None
    op = str(raw.get("op") or "").strip().lower()
    if op == "rect":
        return {"op": "rect", "x": _num(raw.get("x")), "y": _num(raw.get("y")),
                "w": max(0.0, _num(raw.get("w"))), "h": max(0.0, _num(raw.get("h"))),
                "color": _color(raw.get("color"))}
    if op == "circle":
        return {"op": "circle", "x": _num(raw.get("x")), "y": _num(raw.get("y")),
                "r": max(0.0, _num(raw.get("r"))), "color": _color(raw.get("color"))}
    if op == "line":
        return {"op": "line", "x1": _num(raw.get("x1")), "y1": _num(raw.get("y1")),
                "x2": _num(raw.get("x2")), "y2": _num(raw.get("y2")),
                "color": _color(raw.get("color")), "width": _num(raw.get("width"), 3.0, 1.0, 30.0)}
    if op == "text":
        text = _text(raw.get("text"))
        if not text:
            return None
        return {"op": "text", "x": _num(raw.get("x")), "y": _num(raw.get("y")),
                "text": text, "color": _color(raw.get("color")),
                "size": _num(raw.get("size"), 16.0, 8.0, 96.0)}
    if op == "emoji":
        symbol = _text(raw.get("symbol"), 4)
        if not symbol:
            return None
        return {"op": "emoji", "x": _num(raw.get("x")), "y": _num(raw.get("y")),
                "symbol": symbol, "size": _num(raw.get("size"), 28.0, 8.0, 96.0)}
    return None


def parse_shapes(stdout):
    shapes = []
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line.startswith(DRAW_PREFIX):
            continue
        try:
            raw = json.loads(line[len(DRAW_PREFIX):].strip())
        except Exception:
            continue
        shape = normalize_shape(raw)
        if shape:
            shapes.append(shape)
        if len(shapes) >= MAX_SHAPES:
            break
    return shapes


def target_shapes(config):
    shapes = []
    for raw in (config.get("target") or [])[:MAX_SHAPES]:
        shape = normalize_shape(raw)
        if shape:
            shapes.append(shape)
    return shapes


def _same(a, b, tol=2.0):
    if a["op"] != b["op"]:
        return False
    if a["op"] == "rect":
        return (all(abs(a[k] - b[k]) <= tol for k in ("x", "y", "w", "h"))
                and a["color"] == b["color"])
    if a["op"] == "circle":
        return (all(abs(a[k] - b[k]) <= tol for k in ("x", "y", "r"))
                and a["color"] == b["color"])
    if a["op"] == "line":
        return (all(abs(a[k] - b[k]) <= tol for k in ("x1", "y1", "x2", "y2", "width"))
                and a["color"] == b["color"])
    if a["op"] == "text":
        return (abs(a["x"] - b["x"]) <= tol and abs(a["y"] - b["y"]) <= tol
                and a["text"].strip() == b["text"].strip() and a["color"] == b["color"]
                and abs(a["size"] - b["size"]) <= tol)
    if a["op"] == "emoji":
        return (abs(a["x"] - b["x"]) <= tol and abs(a["y"] - b["y"]) <= tol
                and a["symbol"] == b["symbol"] and abs(a["size"] - b["size"]) <= tol)
    return False


def compare_scene(got, target):
    """Сравнивает сцены без учёта порядка фигур. Возвращает (ок, подсказка)."""
    remaining = list(target)
    extra = []
    for shape in got:
        hit = next((t for t in remaining if _same(shape, t)), None)
        if hit is None:
            extra.append(shape)
        else:
            remaining.remove(hit)
    if not remaining and not extra:
        return True, ""
    parts = []
    if remaining:
        parts.append(f"не хватает фигур: {len(remaining)}")
    if extra:
        parts.append(f"лишних фигур: {len(extra)}")
    return False, "Проверь количество, координаты и цвета. " + ", ".join(parts) + "."


def canvas_check(config, code):
    target = target_shapes(config)
    bad = pattern_error(config, code)
    if bad:
        return {"ok": False, "success": False, "stdout": "", "error": bad, "message": bad,
                "tests": [{"name": "Рисунок", "ok": False, "message": bad}],
                "scene": [], "durationMs": 0, "patternFail": True}
    res = runner.run_safe(CANVAS_PRELUDE + str(code)[:20000], timeout=6)
    scene = parse_shapes(res.get("stdout", ""))
    res["stdout"] = clean_output(res.get("stdout", ""), DRAW_PREFIX)
    res["scene"] = scene
    if not res.get("ok"):
        res["error"] = shift_error(res.get("error", ""), CANVAS_PRELUDE)
        res["success"] = False
        res["message"] = "Код остановился с ошибкой — на холсте осталось всё, что успело нарисоваться."
        res["tests"] = [{"name": "Рисунок", "ok": False, "message": res["error"]}]
        return res
    good, detail = compare_scene(scene, target)
    res["success"] = good
    if good:
        res["message"] = config.get("successMsg") or "Рисунок готов!"
    else:
        res["message"] = ((config.get("errorMsg") or "Рисунок пока не совпал.") + " " + detail).strip()
    res["tests"] = [{"name": "Рисунок", "ok": good, "message": "" if good else detail}]
    return res


# ---------------------------------------------------------------- лабиринт
def parse_grid(config):
    rows = [str(row) for row in (config.get("grid") or []) if isinstance(row, str)]
    if not rows:
        return None
    width = max(len(row) for row in rows)
    rows = [row.ljust(width, "#") for row in rows]
    walls, stars = set(), set()
    start, goal = (0, 0), None
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "#":
                walls.add((x, y))
            elif ch == "S":
                start = (x, y)
            elif ch == "G":
                goal = (x, y)
            elif ch == "*":
                stars.add((x, y))
    if goal is None:
        return None
    return {"rows": rows, "w": width, "h": len(rows), "start": start,
            "goal": goal, "stars": stars, "walls": walls}


def parse_commands(stdout):
    commands = []
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line.startswith(MOVE_PREFIX):
            continue
        parts = line[len(MOVE_PREFIX):].strip().split()
        if not parts:
            continue
        op = parts[0].upper()
        if op in ("MOVE", "LEFT", "RIGHT"):
            commands.append((op, parts[1] if len(parts) > 1 else "1"))
        if len(commands) >= MAX_COMMANDS:
            break
    return commands


def _frame(x, y, d, collected, step, hit=False):
    frame = {"x": x, "y": y, "d": d, "stars": sorted([f"{sx},{sy}" for sx, sy in collected]), "step": step}
    if hit:
        frame["hit"] = True
    return frame


def simulate(config, commands):
    grid = parse_grid(config)
    if not grid:
        return {"success": False, "frames": [], "message": "Лабиринт настроен неверно: нет флага.",
                "grid": config.get("grid") or [], "start": [0, 0], "goal": None}
    x, y = grid["start"]
    direction = 0
    collected = set()
    frames = [_frame(x, y, direction, collected, 0)]
    message = ""
    for op, arg in commands:
        if op == "LEFT":
            direction = (direction - 1) % 4
            frames.append(_frame(x, y, direction, collected, len(frames)))
        elif op == "RIGHT":
            direction = (direction + 1) % 4
            frames.append(_frame(x, y, direction, collected, len(frames)))
        else:
            try:
                steps = int(float(arg))
            except (TypeError, ValueError):
                steps = 1
            steps = max(0, min(50, steps))
            for _ in range(steps):
                nx, ny = x + DIRS[direction][0], y + DIRS[direction][1]
                if (nx, ny) in grid["walls"] or not (0 <= nx < grid["w"] and 0 <= ny < grid["h"]):
                    frames.append(_frame(x, y, direction, collected, len(frames), hit=True))
                    message = f"Робот врезался в стену на шаге {len(frames) - 1}."
                    return {"success": False, "collision": True, "frames": frames, "message": message,
                            "grid": grid["rows"], "start": list(grid["start"]), "goal": list(grid["goal"]),
                            "stars": [list(s) for s in sorted(grid["stars"])], "collected": [],
                            "position": [x, y]}
                x, y = nx, ny
                if (x, y) in grid["stars"]:
                    collected.add((x, y))
                frames.append(_frame(x, y, direction, collected, len(frames)))
                # Дошли до флага со всеми звёздами — останавливаемся, даже если в move() остались шаги.
                if (x, y) == grid["goal"] and collected == grid["stars"]:
                    break
                if len(frames) >= MAX_FRAMES:
                    return {"success": False, "frames": frames, "message": "Слишком длинный маршрут — робот устал.",
                            "grid": grid["rows"], "start": list(grid["start"]), "goal": list(grid["goal"]),
                            "stars": [list(s) for s in sorted(grid["stars"])], "collected": [list(s) for s in sorted(collected)],
                            "position": [x, y]}
        if (x, y) == grid["goal"] and collected == grid["stars"]:
            break
    success = (x, y) == grid["goal"] and collected == grid["stars"]
    if success:
        message = config.get("successMsg") or "Робот добрался до флага!"
    elif (x, y) == grid["goal"]:
        left = len(grid["stars"] - collected)
        message = f"Флаг найден, но осталось собрать звёзд: {left}."
    else:
        message = config.get("errorMsg") or "Робот не дошёл до флага — проверь маршрут."
    return {"success": success, "frames": frames, "message": message,
            "grid": grid["rows"], "start": list(grid["start"]), "goal": list(grid["goal"]),
            "stars": [list(s) for s in sorted(grid["stars"])],
            "collected": [list(s) for s in sorted(collected)], "position": [x, y]}


def maze_check(config, code):
    bad = pattern_error(config, code)
    if bad:
        return {"ok": False, "success": False, "stdout": "", "error": bad, "message": bad,
                "tests": [{"name": "Маршрут", "ok": False, "message": bad}],
                "frames": [], "grid": config.get("grid") or [], "durationMs": 0, "patternFail": True}
    res = runner.run_safe(MAZE_PRELUDE + str(code)[:20000], timeout=6)
    raw_stdout = res.get("stdout", "")
    commands = parse_commands(raw_stdout)
    res["stdout"] = clean_output(raw_stdout, MOVE_PREFIX)
    if not res.get("ok"):
        res["error"] = shift_error(res.get("error", ""), MAZE_PRELUDE)
        res["success"] = False
        res["message"] = "Код остановился с ошибкой — робот остался на месте."
        res["tests"] = [{"name": "Маршрут", "ok": False, "message": res["error"]}]
        return res
    sim = simulate(config, commands)
    res.update({k: sim[k] for k in ("success", "frames", "grid", "start", "goal", "message", "position") if k in sim})
    res.setdefault("stars", sim.get("stars", []))
    res.setdefault("collected", sim.get("collected", []))
    res["collision"] = bool(sim.get("collision"))
    res["tests"] = [{"name": "Маршрут", "ok": bool(sim["success"]),
                     "message": "" if sim["success"] else sim.get("message", "")}]
    return res
