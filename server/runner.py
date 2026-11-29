<<<<<<< HEAD
"""Запуск Python-кода ученика: изолированный процесс, лимиты, автотесты монстров.
=======
"""Запуск Python-кода ученика: изолированный процесс, лимиты, автотесты практик.
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4

Никаких внешних зависимостей — только стандартная библиотека Python.
"""
import ast
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time

ALLOWED_MODULES = {
    "math", "random", "statistics", "string", "itertools", "functools", "collections",
    "datetime", "json", "re", "textwrap", "decimal", "fractions", "heapq", "bisect",
    "operator", "copy", "typing", "dataclasses", "enum", "unicodedata", "calendar",
    "array", "cmath", "numbers", "time", "abc", "pprint", "hashlib", "base64", "csv",
}
BANNED_NAMES = {
    "open", "eval", "exec", "compile", "__import__", "globals", "locals", "vars",
    "breakpoint", "exit", "quit", "help", "getattr", "setattr", "delattr", "input_",
}
BANNED_ATTRS = {
    "__globals__", "__subclasses__", "__bases__", "__mro__", "__class__", "__dict__",
    "__code__", "__reduce__", "__builtins__", "__import__", "__loader__", "__spec__",
    "__getattribute__", "__closure__", "system", "popen", "spawn", "fork",
}
MAX_OUTPUT = 20000

WRAPPER = r'''
import io, json, sys, contextlib, traceback, re as _re
NS = {"__name__": "__main__", "__builtins__": __builtins__}
SRC = json.loads(sys.stdin.read())
buf = io.StringIO()
result = {"stdout": "", "stderr": "", "tests": [], "ok": True}
stdin_data = SRC.get("stdin") or ""
class _In:
    def __init__(self, data): self.lines = data.split("\n"); self.i = 0
    def readline(self, *a):
        if self.i >= len(self.lines): raise EOFError("input(): данных больше нет")
        v = self.lines[self.i]; self.i += 1; return v + "\n"
    def read(self, *a): return "\n".join(self.lines[self.i:])
    def __iter__(self): return iter(self.lines)
real_stdin = sys.stdin
sys.stdin = _In(stdin_data)

def _rerun(stdin=None, **overrides):
    """Повторно запускает код ученика с другими значениями переменных (для автотестов)."""
    src = SRC["code"]
    for k in overrides:
        src = _re.sub(r"(?m)^" + _re.escape(k) + r"\s*=[^=].*$", "", src, count=1)
    ns = {"__name__": "__main__"}
    ns.update(overrides)
    b = io.StringIO()
    old = sys.stdin
    if stdin is not None:
        sys.stdin = _In(stdin)
    try:
        with contextlib.redirect_stdout(b), contextlib.redirect_stderr(b):
            exec(compile(src, "hero.py", "exec"), ns)
    finally:
        sys.stdin = old
    return b.getvalue()

NS["_rerun"] = _rerun
NS["__source__"] = SRC["code"]
try:
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        exec(compile(SRC["code"], "hero.py", "exec"), NS)
except BaseException:
    et, ev, tb = sys.exc_info()
    frames = [f for f in traceback.extract_tb(tb) if f.filename == "hero.py"]
    loc = f" (строка {frames[-1].lineno})" if frames else ""
    result["ok"] = False
    result["error"] = f"{et.__name__}: {ev}{loc}"
    result["stderr"] = "".join(traceback.format_exception_only(et, ev)).strip()
result["stdout"] = buf.getvalue()
for t in SRC.get("tests", []):
    tbuf = io.StringIO()
    ok, msg = True, ""
    try:
        with contextlib.redirect_stdout(tbuf), contextlib.redirect_stderr(tbuf):
            exec(compile(t["code"], "test.py", "exec"), NS)
    except AssertionError as e:
        ok, msg = False, str(e) or "Проверка не прошла"
    except BaseException as e:
        ok, msg = False, f"{type(e).__name__}: {e}"
    result["tests"].append({"name": t.get("name", "Проверка"), "ok": ok, "message": msg, "out": tbuf.getvalue()[:2000]})
sys.stdin = real_stdin
sys.stdout.write("\n<<<PQ_RESULT>>>" + json.dumps(result))
'''


class CodeBlocked(Exception):
    pass


def static_check(code):
    """Быстрая проверка AST: запрещённые импорты и обращения."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return {"syntaxError": f"{e.msg} (строка {e.lineno})"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                root = a.name.split(".")[0]
                if root not in ALLOWED_MODULES:
                    raise CodeBlocked(f"Модуль «{a.name}» запрещён в песочнице. Доступны: math, random, datetime, itertools и др.")
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root not in ALLOWED_MODULES:
                raise CodeBlocked(f"Модуль «{node.module}» запрещён в песочнице.")
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            raise CodeBlocked(f"Функция «{node.id}» запрещена в песочнице.")
        elif isinstance(node, ast.Attribute) and node.attr in BANNED_ATTRS:
            raise CodeBlocked(f"Обращение «{node.attr}» запрещено в песочнице.")
    return {}


def _limits():
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (6, 7))
        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 20, 1 << 20))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    except Exception:
        pass
    os.setsid()


def normalize_out(s):
    return "\n".join(line.rstrip() for line in (s or "").strip().splitlines())


def run(code, stdin="", tests=None, expected_output=None, required_pattern=None,
        forbidden_pattern=None, timeout=8):
    """Выполняет код и возвращает результат + отчёт по проверкам."""
    t0 = time.time()
    tests = list(tests or [])
    code = code or ""
    if not code.strip():
<<<<<<< HEAD
        return {"ok": False, "stdout": "", "error": "Редактор пуст — напиши заклинание!", "tests": [], "durationMs": 0}
=======
        return {"ok": False, "stdout": "", "error": "Редактор пуст — напишите код.", "tests": [], "durationMs": 0}
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4

    try:
        chk = static_check(code)
    except CodeBlocked as e:
        return {"ok": False, "stdout": "", "error": str(e), "tests": [], "blocked": True, "durationMs": 0}
    if chk.get("syntaxError"):
        return {"ok": False, "stdout": "", "error": "SyntaxError: " + chk["syntaxError"], "tests": [], "durationMs": 0}

    if required_pattern:
        try:
            if not re.search(required_pattern, code, re.S | re.I):
                return {"ok": False, "stdout": "", "error": "Задание требует определённой конструкции — прочитай условие ещё раз.",
                        "tests": [{"name": "Требуемая конструкция", "ok": False, "message": "В коде не найдено нужное выражение"}],
                        "durationMs": 0, "patternFail": True}
        except re.error:
            pass
    if forbidden_pattern:
        try:
            if re.search(forbidden_pattern, code, re.S | re.I):
                return {"ok": False, "stdout": "", "error": "В решении использован запрещённый приём.",
                        "tests": [{"name": "Ограничение задания", "ok": False, "message": "Так решать нельзя — попробуй иначе"}],
                        "durationMs": 0, "patternFail": True}
        except re.error:
            pass

    payload = json.dumps({"code": code, "stdin": stdin or "", "tests": tests})
<<<<<<< HEAD
    try:
        with tempfile.TemporaryDirectory(prefix="pq_") as tmp:
            proc = subprocess.Popen(
                [sys.executable, "-I", "-S", "-B", "-c", WRAPPER],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                cwd=tmp, env={"PATH": "/usr/bin:/bin", "HOME": tmp, "PYTHONIOENCODING": "utf-8"},
=======
    # На Windows нельзя запускать дочерний Python с урезанным окружением:
    # без SYSTEMROOT он падает на инициализации (не может получить случайные числа).
    child_env = os.environ.copy()
    child_env["PYTHONIOENCODING"] = "utf-8"
    child_env["PYTHONDONTWRITEBYTECODE"] = "1"
    child_env["PYTHONNOUSERSITE"] = "1"
    try:
        with tempfile.TemporaryDirectory(prefix="pq_") as tmp:
            if os.name != "nt":
                child_env["HOME"] = tmp
            proc = subprocess.Popen(
                [sys.executable, "-I", "-S", "-B", "-c", WRAPPER],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                cwd=tmp, env=child_env,
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
                preexec_fn=_limits if os.name == "posix" else None, text=True, encoding="utf-8",
            )
            try:
                out, err = proc.communicate(payload, timeout=timeout)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                except Exception:
                    proc.kill()
                proc.communicate()
<<<<<<< HEAD
                return {"ok": False, "stdout": "", "error": f"Заклинание читалось дольше {timeout} сек — похоже, бесконечный цикл.",
=======
                return {"ok": False, "stdout": "", "error": f"Код выполнялся дольше {timeout} сек — похоже, бесконечный цикл.",
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
                        "tests": [], "timeout": True, "durationMs": int((time.time() - t0) * 1000)}
    except CodeBlocked as e:
        return {"ok": False, "stdout": "", "error": str(e), "tests": [], "blocked": True, "durationMs": 0}
    except Exception as e:
        return {"ok": False, "stdout": "", "error": f"Песочница недоступна: {e}", "tests": [], "durationMs": 0}

    marker = "<<<PQ_RESULT>>>"
    if marker not in out and proc.returncode is not None and proc.returncode < 0:
        return {"ok": False, "stdout": out[:MAX_OUTPUT],
<<<<<<< HEAD
                "error": "Заклинание считалось слишком долго и было прервано — похоже, бесконечный цикл.",
=======
                "error": "Код выполнялся слишком долго и был прерван — похоже, бесконечный цикл.",
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
                "tests": [], "timeout": True, "durationMs": int((time.time() - t0) * 1000)}
    if marker not in out:
        msg = (err or "").strip().splitlines()
        friendly = msg[-1] if msg else "Процесс завершился без результата (возможно, превышена память)."
        return {"ok": False, "stdout": out[:MAX_OUTPUT], "error": friendly, "tests": [], "durationMs": int((time.time() - t0) * 1000)}

    raw = out.split(marker, 1)[1]
    try:
        res = json.loads(raw)
    except Exception:
        return {"ok": False, "stdout": out[:MAX_OUTPUT], "error": "Не удалось разобрать результат", "tests": [], "durationMs": 0}

    res["stdout"] = (res.get("stdout") or "")[:MAX_OUTPUT]
    res["durationMs"] = int((time.time() - t0) * 1000)

    if expected_output is not None and expected_output != "":
        same = normalize_out(res["stdout"]) == normalize_out(expected_output)
        res["tests"].append({
<<<<<<< HEAD
            "name": "Вывод программы совпадает с ожидаемым", "ok": same,
=======
            "name": "Вывод программы", "ok": same,
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
            "message": "" if same else f"Ожидалось:\n{expected_output.strip()}\n\nПолучено:\n{res['stdout'].strip() or '(пусто)'}",
        })
    res["testsPassed"] = all(t["ok"] for t in res["tests"]) if res["tests"] else None
    res["success"] = bool(res.get("ok")) and (res["testsPassed"] is not False)
    return res


def run_safe(code, stdin="", **kw):
    try:
        return run(code, stdin=stdin, **kw)
    except CodeBlocked as e:
        return {"ok": False, "stdout": "", "error": str(e), "tests": [], "blocked": True, "durationMs": 0}
