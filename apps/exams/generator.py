"""Генератор задач ЕГЭ по информатике с независимой проверкой решаемости.

Каждый тип задания умеет:
  * generate(rng) — построить случайную задачу и эталонный ответ;
  * solve(params) — независимо решить задачу по её параметрам.

generate_verified() крутит генератор до тех пор, пока задача не пройдёт
набор проверок: независимый решатель получает тот же ответ, ответ не пустой
и не вырожденный, условие не противоречивое. Только после этого задача
считается решаемой и отдаётся клиенту.
"""
import html
import ipaddress
import math
import random
from collections import deque
from functools import lru_cache

from . import bank as exam_bank


class Retry(Exception):
    """Внутренний сигнал: случайная задача вырождена, нужна новая."""


# ------------------------------------------------------------------ helpers
def _e(value):
    return html.escape(str(value), quote=False)


def norm_answer(value):
    s = str(value if value is not None else "").strip().lower().replace("ё", "е")
    s = s.replace("\\n", " ").replace("\r", " ").replace("\n", " ")
    s = s.replace(",", ".")
    return " ".join(s.split())


def answers_match(expected, given):
    e, g = norm_answer(expected), norm_answer(given)
    if e == g:
        return True
    try:
        return abs(float(e) - float(g)) < 1e-9
    except Exception:
        return False


def _to_base(n, base):
    digits = "0123456789ABCDEF"
    if n == 0:
        return "0"
    out = []
    while n:
        out.append(digits[n % base])
        n //= base
    return "".join(reversed(out))


def _digit_value(ch):
    return "0123456789ABCDEF".index(ch)


def _grid_html(rows, blocked):
    body = []
    for r, row in enumerate(rows):
        cells = []
        for c in range(row):
            cells.append("X" if (r, c) in blocked else "·")
        body.append("".join(cells))
    return "<br>".join(_e(x) for x in body)


def _truth_table(expr, variables):
    rows = []
    n = len(variables)
    for mask in range(1 << n):
        env = {variables[i]: bool(mask & (1 << (n - 1 - i))) for i in range(n)}
        rows.append((env, _eval_expr(expr, env)))
    return rows


# ------------------------------------------------------------------ № 1 графы
def gen_graph_paths(rng):
    nodes = list("ABCDEFGH")[: rng.randint(5, 8)]
    edges = set()
    for i, a in enumerate(nodes):
        for b in nodes[i + 1:]:
            if rng.random() < 0.34:
                edges.add((a, b))
    # гарантируем хотя бы один путь
    for a, b in zip(nodes, nodes[1:]):
        if rng.random() < 0.75:
            edges.add((a, b))
    edges = sorted(edges)
    params = {"nodes": nodes, "edges": [list(e) for e in edges]}
    answer = _count_paths(nodes, edges)
    if not 2 <= answer <= 60:
        raise Retry
    rows = "".join(f"<tr><td>{_e(a)}</td><td>{_e(b)}</td></tr>" for a, b in edges)
    prompt = (
        "На рисунке задана схема дорог между городами. "
        f"Сколько существует различных путей из города <b>{nodes[0]}</b> в город <b>{nodes[-1]}</b>? "
        "Передвигаться можно только по дорогам в направлении, указанном в таблице."
        f"<div class='tbl-wrap mt-2'><table class='tbl'><thead><tr><th>Откуда</th><th>Куда</th></tr></thead>"
        f"<tbody>{rows}</tbody></table></div>"
    )
    explanation = (
        f"Считаем количество путей динамически: из {nodes[0]} ровно 1 путь. "
        "Для каждого следующего города складываем пути из всех городов, из которых в него ведёт дорога. "
        f"Итог: <b>{answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": params, "answer_kind": "int"}


def _count_paths(nodes, edges):
    idx = {n: i for i, n in enumerate(nodes)}
    dp = {nodes[0]: 1}
    incoming = {n: [] for n in nodes}
    for a, b in edges:
        if idx.get(a, -1) < idx.get(b, -1):
            incoming[b].append(a)
    for n in nodes[1:]:
        dp[n] = sum(dp.get(a, 0) for a in incoming[n])
    return dp.get(nodes[-1], 0)


def solve_graph_paths(params):
    return _count_paths(params["nodes"], [tuple(e) for e in params["edges"]])


# ------------------------------------------------------------------ № 2 логика
def _gen_expr(rng, variables, depth):
    if depth <= 0 or rng.random() < 0.32:
        return ("var", rng.choice(variables))
    op = rng.choice(["and", "or", "not", "imp"])
    if op == "not":
        return ("not", _gen_expr(rng, variables, depth - 1))
    return (op, _gen_expr(rng, variables, depth - 1), _gen_expr(rng, variables, depth - 1))


def _render_expr(expr):
    op = expr[0]
    if op == "var":
        return expr[1]
    if op == "not":
        return "¬" + _render_expr(expr[1])
    symbol = {"and": " ∧ ", "or": " ∨ ", "imp": " → "}[op]
    return "(" + _render_expr(expr[1]) + symbol + _render_expr(expr[2]) + ")"


def _eval_expr(expr, env):
    op = expr[0]
    if op == "var":
        return bool(env.get(expr[1], False))
    if op == "not":
        return not _eval_expr(expr[1], env)
    a, b = _eval_expr(expr[1], env), _eval_expr(expr[2], env)
    if op == "and":
        return a and b
    if op == "or":
        return a or b
    return (not a) or b


def gen_truth_table(rng):
    variables = list("xyz") if rng.random() < 0.55 else list("xyzw")
    expr = _gen_expr(rng, variables, rng.randint(2, 3))
    rows = _truth_table(expr, variables)
    answer = sum(1 for _, v in rows if v)
    if answer <= 0 or answer >= (1 << len(variables)):
        raise Retry
    head = "".join(f"<th>{v}</th>" for v in variables) + "<th>F</th>"
    body = "".join(
        "<tr>" + "".join(f"<td>{int(env[v])}</td>" for v in variables) +
        f"<td><b>{int(val)}</b></td></tr>"
        for env, val in rows
    )
    prompt = (
        "Логическая функция F задаётся выражением "
        f"<code>F = {_e(_render_expr(expr))}</code>. "
        "Определите, в скольких строках таблицы истинности значение F равно 1."
    )
    explanation = (
        "Подставим все наборы переменных и посчитаем единицы."
        f"<div class='tbl-wrap mt-2'><table class='tbl'><thead><tr>{head}</tr></thead>"
        f"<tbody>{body}</tbody></table></div>"
        f"Получаем <b>{answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"expr": expr, "variables": variables}, "answer_kind": "int"}


def solve_truth_table(params):
    return sum(1 for _, v in _truth_table(params["expr"], params["variables"]) if v)


# ------------------------------------------------------------------ № 4 Хаффман
def _huffman_cost(freqs):
    import heapq
    heap = [(w, i, s) for i, (s, w) in enumerate(freqs.items())]
    heapq.heapify(heap)
    cost = 0
    counter = len(heap)
    while len(heap) > 1:
        w1, _, _ = heapq.heappop(heap)
        w2, _, _ = heapq.heappop(heap)
        cost += w1 + w2
        heapq.heappush(heap, (w1 + w2, counter, None))
        counter += 1
    return cost


def _huffman_codes(freqs):
    import heapq
    heap = [(w, i, (s,)) for i, (s, w) in enumerate(freqs.items())]
    heapq.heapify(heap)
    counter = len(heap)
    tree = {s: (s, w) for s, w in freqs.items()}
    parent = {}
    while len(heap) > 1:
        w1, _, a = heapq.heappop(heap)
        w2, _, b = heapq.heappop(heap)
        node = ("node", counter)
        parent[a] = (node, "0")
        parent[b] = (node, "1")
        heapq.heappush(heap, (w1 + w2, counter, node))
        counter += 1
    root = heap[0][2]
    codes = {}

    def walk(node, code):
        if node in parent:
            nxt, bit = parent[node]
            walk(nxt, bit + code)
        else:
            codes[node] = code or "0"

    walk(root, "")
    return codes


def gen_huffman(rng):
    letters = list("АБВГДЕ")[: rng.randint(4, 6)]
    freqs = {ch: rng.randint(2, 20) for ch in letters}
    if len(set(freqs.values())) < 2:
        raise Retry
    answer = _huffman_cost(freqs)
    if answer <= 0:
        raise Retry
    codes = _huffman_codes(freqs)
    freq_html = ", ".join(f"{_e(ch)} — {w}" for ch, w in freqs.items())
    code_html = "".join(
        f"<tr><td>{_e(ch)}</td><td>{w}</td><td><code>{codes.get(ch, '')}</code></td>"
        f"<td>{len(codes.get(ch, '')) * w}</td></tr>"
        for ch, w in freqs.items()
    )
    prompt = (
        "Для кодирования текста используется оптимальный двоичный префиксный код (код Хаффмана). "
        f"Частоты символов в тексте: {freq_html}. "
        "Определите длину закодированного текста в битах."
    )
    explanation = (
        "Строим дерево Хаффмана: каждый раз объединяем два узла с наименьшими весами. "
        "Сумма всех объединённых весов и есть длина кода."
        f"<div class='tbl-wrap mt-2'><table class='tbl'><thead><tr><th>Символ</th><th>Частота</th>"
        f"<th>Код</th><th>Вклад</th></tr></thead><tbody>{code_html}</tbody></table></div>"
        f"Итого: <b>{answer}</b> бит."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"freqs": freqs}, "answer_kind": "int"}


def solve_huffman(params):
    return _huffman_cost(params["freqs"])


# ------------------------------------------------------------------ № 5 системы счисления
def gen_base_digit_sum(rng):
    n = rng.randint(150, 12000)
    base = rng.choice([2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16])
    representation = _to_base(n, base)
    answer = sum(_digit_value(ch) for ch in representation)
    if answer < 3 or len(representation) < 3:
        raise Retry
    prompt = (
        f"Запишите десятичное число <b>{n}</b> в системе счисления с основанием <b>{base}</b>. "
        "Найдите сумму цифр получившейся записи. В ответе укажите целое число."
    )
    explanation = (
        f"Переводим число {n} в {base}-ичную систему последовательным делением на {base}: "
        f"получаем <code>{representation}</code>. "
        f"Сумма цифр: {answer}."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"n": n, "base": base}, "answer_kind": "int"}


def solve_base_digit_sum(params):
    return sum(_digit_value(ch) for ch in _to_base(params["n"], params["base"]))


def gen_base_find(rng):
    n = rng.randint(200, 15000)
    base = rng.randint(3, 16)
    k = len(_to_base(n, base))
    candidates = [b for b in range(2, 17) if len(_to_base(n, b)) == k]
    if not candidates:
        raise Retry
    answer = min(candidates)
    if not 2 <= k <= 8:
        raise Retry
    prompt = (
        f"Десятичное число <b>{n}</b> записали в системе счисления с основанием p, "
        f"и получилось ровно <b>{k}</b> цифр. "
        "Найдите наименьшее возможное основание p (2 ≤ p ≤ 16)."
    )
    explanation = (
        "Проверяем основания по возрастанию: " +
        ", ".join(f"p={b}: {len(_to_base(n, b))} цифр" for b in candidates[:6]) +
        f". Наименьшее подходящее основание — <b>{answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"n": n, "k": k}, "answer_kind": "int"}


def solve_base_find(params):
    return min(b for b in range(2, 17) if len(_to_base(params["n"], b)) == params["k"])


# ------------------------------------------------------------------ № 6 исполнитель
def _min_ops(start, target):
    q = deque([(start, 0)])
    seen = {start}
    while q:
        x, d = q.popleft()
        if x == target:
            return d
        for y in (x + 1, x * 2):
            if y <= target and y not in seen:
                seen.add(y)
                q.append((y, d + 1))
    return None


def _path_ops(start, target):
    q = deque([(start, [])])
    seen = {start}
    while q:
        x, path = q.popleft()
        if x == target:
            return path
        for cmd, y in (("+1", x + 1), ("×2", x * 2)):
            if y <= target and y not in seen:
                seen.add(y)
                q.append((y, path + [cmd]))
    return []


def gen_executor(rng):
    a = rng.randint(1, 10)
    b = rng.randint(30, 320)
    answer = _min_ops(a, b)
    if answer is None or not 4 <= answer <= 14:
        raise Retry
    path = _path_ops(a, b)
    prompt = (
        "У исполнителя две команды: <b>1</b> — прибавить 1, <b>2</b> — умножить на 2. "
        f"За какое наименьшее количество команд можно получить из числа <b>{a}</b> число <b>{b}</b>?"
    )
    explanation = (
        f"Кратчайшая программа: {a} → " + " → ".join(path) + f" → {b}. "
        f"Количество команд: <b>{answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"a": a, "b": b}, "answer_kind": "int"}


def solve_executor(params):
    return _min_ops(params["a"], params["b"])


# ------------------------------------------------------------------ № 8 комбинаторика
def _count_words(alphabet, length, rules):
    total = 0
    def rec(prefix):
        nonlocal total
        if len(prefix) == length:
            if rules.get("must_contain") and rules["must_contain"] not in prefix:
                return
            total += 1
            return
        for ch in alphabet:
            if rules.get("no_repeat") and prefix and prefix[-1] == ch:
                continue
            if rules.get("forbid") and ch == rules["forbid"]:
                continue
            if not prefix and rules.get("start") and ch != rules["start"]:
                continue
            rec(prefix + ch)
    rec("")
    return total


def gen_combinatorics(rng):
    alphabet = list("АБВГ")[: rng.randint(3, 4)]
    length = rng.randint(4, 6)
    rules = {}
    if rng.random() < 0.55:
        rules["no_repeat"] = True
    if rng.random() < 0.55:
        rules["must_contain"] = rng.choice(alphabet)
    if rng.random() < 0.45:
        rules["start"] = rng.choice(alphabet)
    if rng.random() < 0.35:
        rules["forbid"] = rng.choice(alphabet)
    if rules.get("start") and rules.get("forbid") == rules["start"]:
        raise Retry
    if rules.get("must_contain") and rules.get("forbid") == rules["must_contain"]:
        raise Retry
    answer = _count_words(alphabet, length, rules)
    total = len(alphabet) ** length
    if not 1 <= answer < total:
        raise Retry
    parts = [f"длина слова — {length}", f"алфавит: {', '.join(alphabet)}"]
    if rules.get("no_repeat"):
        parts.append("соседние буквы не должны совпадать")
    if rules.get("must_contain"):
        parts.append(f"слово обязательно содержит букву {rules['must_contain']}")
    if rules.get("start"):
        parts.append(f"слово начинается с буквы {rules['start']}")
    if rules.get("forbid"):
        parts.append(f"буква {rules['forbid']} не встречается")
    prompt = (
        "Сколько различных кодовых слов можно составить, если " + "; ".join(parts) + "? "
        "Слова считаются различными, если различаются хотя бы одной буквой."
    )
    explanation = (
        "Перебираем все допустимые слова и считаем их. "
        f"Подходящих слов: <b>{answer}</b> из {total} возможных."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"alphabet": alphabet, "length": length, "rules": rules}, "answer_kind": "int"}


def solve_combinatorics(params):
    return _count_words(params["alphabet"], params["length"], params["rules"])


# ------------------------------------------------------------------ № 11 рекурсия
def _rec11(n, base_val, c, d):
    if n < 2:
        return base_val
    if n % 2 == 0:
        return _rec11(n // 2, base_val, c, d) + c
    return _rec11(n - 1, base_val, c, d) - d


def gen_recursion11(rng):
    base_val = rng.randint(1, 3)
    c = rng.randint(1, 5)
    d = rng.randint(1, 4)
    k = rng.randint(8, 24)
    answer = _rec11(k, base_val, c, d)
    if not 0 <= answer <= 2_000_000:
        raise Retry
    code = (
        "def F(n):\n"
        f"    if n < 2:\n        return {base_val}\n"
        "    if n % 2 == 0:\n"
        f"        return F(n // 2) + {c}\n"
        f"    return F(n - 1) - {d}\n\n"
        f"print(F({k}))"
    )
    prompt = (
        "Ниже записана рекурсивная функция F. Чему равно значение <b>F("
        f"{k})</b>?"
        f"<pre class='codeblock mt-2'><code>{_e(code)}</code></pre>"
    )
    seq = ", ".join(f"F({i})={_rec11(i, base_val, c, d)}" for i in range(min(k + 1, 12)))
    explanation = (
        f"Вычисляем последовательно: {seq} … "
        f"Итоговое значение <b>F({k}) = {answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"k": k, "base": base_val, "c": c, "d": d}, "answer_kind": "int"}


def solve_recursion11(params):
    return _rec11(params["k"], params["base"], params["c"], params["d"])


# ------------------------------------------------------------------ № 12 строки
def _apply_rules(s, rules, delete):
    steps = [s]
    for rule in rules:
        s = s.replace(rule["from"], rule["to"])
        steps.append(s)
    if delete:
        s = "".join(ch for ch in s if ch != delete)
        steps.append(s)
    return s, steps


def gen_string_algo(rng):
    s = "".join(rng.choice("abc") for _ in range(rng.randint(12, 20)))
    p1 = rng.choice(["aa", "ab", "ba", "bb", "cc"])
    q1 = rng.choice(["c", "a", "b"])
    rules = [{"from": p1, "to": q1}]
    if rng.random() < 0.5:
        p2 = rng.choice(["ac", "ca", "bc", "cb"])
        q2 = rng.choice(["a", "b", "c"])
        if p2 != p1:
            rules.append({"from": p2, "to": q2})
    delete = rng.choice(["c", "a", "b"])
    result, steps = _apply_rules(s, rules, delete)
    if not 3 <= len(result) <= 18 or result == s:
        raise Retry
    rule_text = "; ".join(
        f"каждое вхождение <code>{_e(r['from'])}</code> заменить на <code>{_e(r['to'])}</code>"
        for r in rules
    )
    prompt = (
        f"Дана строка <code>{_e(s)}</code>. К ней последовательно применяют правила: "
        f"{rule_text}; затем удаляют все символы <code>{_e(delete)}</code>. "
        "Какая строка получится?"
    )
    explanation = (
        "Применяем правила по порядку: " +
        " → ".join(f"<code>{_e(x)}</code>" for x in steps) +
        f". Ответ: <b>{_e(result)}</b>."
    )
    return {"prompt": prompt, "answer": result, "explanation": explanation,
            "params": {"s": s, "rules": rules, "delete": delete}, "answer_kind": "str"}


def solve_string_algo(params):
    return _apply_rules(params["s"], params["rules"], params["delete"])[0]


# ------------------------------------------------------------------ № 13 IP
def gen_ip(rng):
    ip = ipaddress.IPv4Address(rng.randint(0x0A000000, 0xDF000000))
    prefix = rng.randint(8, 30)
    net = ipaddress.IPv4Network(f"{ip}/{prefix}", strict=False)
    if net.network_address == ip:
        raise Retry
    answer = str(net.network_address)
    prompt = (
        f"Для узла с IP-адресом <b>{ip}</b> и маской <b>{net.netmask}</b> "
        "определите адрес сети. В ответе запишите четыре числа через точку."
    )
    explanation = (
        f"Маска /{prefix} оставляет {prefix} старших бит адреса сети. "
        f"Побитовое И IP и маски даёт <b>{answer}</b>."
    )
    return {"prompt": prompt, "answer": answer, "explanation": explanation,
            "params": {"ip": str(ip), "prefix": prefix}, "answer_kind": "str"}


def solve_ip(params):
    return str(ipaddress.IPv4Network(f"{params['ip']}/{params['prefix']}", strict=False).network_address)


# ------------------------------------------------------------------ № 14 степени двойки
def gen_powers(rng):
    a = rng.randint(20, 70)
    b = rng.randint(5, a - 5)
    c = rng.randint(2, b - 1)
    value = 2 ** a + 2 ** b - 2 ** c
    if value <= 0:
        raise Retry
    answer = bin(value).count("1")
    if answer < 3:
        raise Retry
    prompt = (
        f"Сколько единиц в двоичной записи числа "
        f"<b>2<sup>{a}</sup> + 2<sup>{b}</sup> − 2<sup>{c}</sup></b>?"
    )
    explanation = (
        f"Значение выражения равно {value}. "
        f"В его двоичной записи {len(bin(value)) - 2} бит, из них единиц — <b>{answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"a": a, "b": b, "c": c}, "answer_kind": "int"}


def solve_powers(params):
    value = 2 ** params["a"] + 2 ** params["b"] - 2 ** params["c"]
    return bin(value).count("1")


# ------------------------------------------------------------------ № 15 логика с A
def _expr15_holds(a, n):
    for x in range(n + 1):
        for y in range(n + 1):
            if (x * y > a) and not (x > y):
                return False
    return True


def gen_logic_a(rng):
    n = rng.randint(4, 8)
    answer = next((a for a in range(0, n * n + 1) if _expr15_holds(a, n)), None)
    if answer is None or answer == 0:
        raise Retry
    prompt = (
        "Для какого наименьшего целого неотрицательного числа A выражение "
        f"<code>(x·y &gt; A) → (x &gt; y)</code> истинно при всех "
        f"x, y ∈ [0; {n}]?"
    )
    explanation = (
        f"Перебираем A. При A = {answer - 1} находится пара x, y, где x·y &gt; A, но x ≤ y. "
        f"При A = {answer} таких пар уже нет. Ответ: <b>{answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"n": n}, "answer_kind": "int"}


def solve_logic_a(params):
    n = params["n"]
    return next(a for a in range(0, n * n + 1) if _expr15_holds(a, n))


# ------------------------------------------------------------------ № 16 рекурсия
def _rec16(n, base_val, m, c):
    if n < 2:
        return base_val
    if n % m == 0:
        return _rec16(n - 1, base_val, m, c) + _rec16(n - 2, base_val, m, c)
    return _rec16(n - 1, base_val, m, c) + c


def gen_recursion16(rng):
    base_val = rng.randint(1, 2)
    m = rng.choice([2, 3])
    c = rng.randint(1, 4)
    k = rng.randint(8, 22)
    answer = _rec16(k, base_val, m, c)
    if not 0 <= answer <= 50_000_000:
        raise Retry
    code = (
        "def F(n):\n"
        f"    if n < 2:\n        return {base_val}\n"
        f"    if n % {m} == 0:\n"
        "        return F(n - 1) + F(n - 2)\n"
        f"    return F(n - 1) + {c}\n\n"
        f"print(F({k}))"
    )
    prompt = (
        f"Ниже записана рекурсивная функция F. Чему равно значение F({k})?"
        f"<pre class='codeblock mt-2'><code>{_e(code)}</code></pre>"
    )
    explanation = (
        "Раскрываем рекурсию от меньших значений к большим. "
        f"Значение <b>F({k}) = {answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"k": k, "base": base_val, "m": m, "c": c}, "answer_kind": "int"}


def solve_recursion16(params):
    return _rec16(params["k"], params["base"], params["m"], params["c"])


# ------------------------------------------------------------------ № 17 массивы
def _count_pairs17(arr, threshold):
    count = 0
    for i in range(len(arr)):
        for j in range(i + 1, len(arr)):
            if arr[i] + arr[j] > threshold and arr[i] % 2 == 0 and arr[j] % 2 == 0:
                count += 1
    return count


def gen_array17(rng):
    arr = [rng.randint(-20, 30) for _ in range(rng.randint(10, 16))]
    threshold = rng.randint(-10, 30)
    answer = _count_pairs17(arr, threshold)
    if not 1 <= answer <= len(arr) * (len(arr) - 1) // 2:
        raise Retry
    prompt = (
        "Дан массив целых чисел: "
        f"<code>{', '.join(map(str, arr))}</code>. "
        "Найдите количество пар элементов (i &lt; j), у которых оба элемента чётные, "
        f"а их сумма больше {threshold}."
    )
    explanation = (
        "Перебираем все пары с i &lt; j, проверяем чётность и сумму. "
        f"Подходящих пар: <b>{answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"arr": arr, "threshold": threshold}, "answer_kind": "int"}


def solve_array17(params):
    return _count_pairs17(params["arr"], params["threshold"])


# ------------------------------------------------------------------ № 19 игра
def _winning(n, target, moves):
    @lru_cache(maxsize=None)
    def win(x):
        if x >= target:
            return False
        return any(not win(x + m) for m in moves)
    return win(n)


def gen_game19(rng):
    target = rng.randint(18, 50)
    moves = rng.choice([[1, 2], [1, 3], [1, 2, 3]])
    n = rng.randint(1, target - 1)
    winner = 1 if _winning(n, target, moves) else 2
    prompt = (
        "Петя и Ваня играют в игру. В куче лежит "
        f"<b>{n}</b> камней. За один ход разрешено добавить "
        f"<b>{', '.join(map(str, moves))}</b> камня. Выигрывает тот, кто первым "
        f"сделает количество камней не меньше <b>{target}</b>. Петя ходит первым, "
        "оба играют оптимально. Кто выигрывает? В ответе укажите 1, если Петя, и 2, если Ваня."
    )
    explanation = (
        "Считаем позиции выигрышными и проигрышными с конца: позиция проигрышная, "
        "если все ходы ведут в выигрышные позиции. "
        f"Начальная позиция {n} — {'выигрышная для Пети' if winner == 1 else 'проигрышная для Пети'}. "
        f"Ответ: <b>{winner}</b>."
    )
    return {"prompt": prompt, "answer": str(winner), "explanation": explanation,
            "params": {"n": n, "target": target, "moves": moves}, "answer_kind": "int"}


def solve_game19(params):
    return 1 if _winning(params["n"], params["target"], params["moves"]) else 2


# ------------------------------------------------------------------ № 23 динамика
def _count_grid_paths(rows, cols, blocked):
    blocked = {tuple(b) for b in blocked}
    dp = [[0] * cols for _ in range(rows)]
    if (0, 0) not in blocked:
        dp[0][0] = 1
    for r in range(rows):
        for c in range(cols):
            if (r, c) in blocked:
                dp[r][c] = 0
                continue
            if r == 0 and c == 0:
                continue
            dp[r][c] = (dp[r - 1][c] if r else 0) + (dp[r][c - 1] if c else 0)
    return dp[rows - 1][cols - 1]


def gen_grid23(rng):
    rows = rng.randint(4, 6)
    cols = rng.randint(4, 7)
    cells = [(r, c) for r in range(rows) for c in range(cols) if (r, c) not in ((0, 0), (rows - 1, cols - 1))]
    blocked = rng.sample(cells, rng.randint(1, 3))
    answer = _count_grid_paths(rows, cols, blocked)
    if not 1 <= answer <= 5000:
        raise Retry
    grid = [[0] * cols for _ in range(rows)]
    prompt = (
        f"Робот стоит в левой верхней клетке поля {rows}×{cols} и должен попасть "
        "в правую нижнюю клетку. Он может двигаться только вправо и вниз. "
        "Клетки с символом X непроходимы. Сколько существует различных маршрутов?"
        f"<pre class='codeblock mt-2'><code>{_grid_html([cols] * rows, set(blocked))}</code></pre>"
    )
    explanation = (
        "Считаем количество путей до каждой клетки: оно равно сумме путей сверху и слева. "
        f"Для конечной клетки получаем <b>{answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"rows": rows, "cols": cols, "blocked": [list(b) for b in blocked]},
            "answer_kind": "int"}


def solve_grid23(params):
    return _count_grid_paths(params["rows"], params["cols"], [tuple(b) for b in params["blocked"]])


# ------------------------------------------------------------------ № 24 поиск подстроки
def _count_occurrences(s, p):
    count, pos = 0, 0
    while True:
        i = s.find(p, pos)
        if i < 0:
            return count
        count += 1
        pos = i + len(p)


def gen_substring24(rng):
    s = "".join(rng.choice("abc") for _ in range(rng.randint(15, 28)))
    p = "".join(rng.choice("ab") for _ in range(rng.randint(2, 3)))
    answer = _count_occurrences(s, p)
    if not 2 <= answer <= 8:
        raise Retry
    prompt = (
        f"Дана строка <code>{_e(s)}</code>. Сколько раз в ней встречается "
        f"подстрока <code>{_e(p)}</code>? Вхождения не должны пересекаться."
    )
    explanation = (
        "Идём по строке слева направо и после каждого найденного вхождения "
        f"продолжаем поиск с его конца. Всего вхождений: <b>{answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"s": s, "p": p}, "answer_kind": "int"}


def solve_substring24(params):
    return _count_occurrences(params["s"], params["p"])


# ------------------------------------------------------------------ № 25 делители
def _divisor_count(n):
    count = 0
    i = 1
    while i * i <= n:
        if n % i == 0:
            count += 1 if i * i == n else 2
        i += 1
    return count


def gen_divisors25(rng):
    left = rng.randint(100, 3000)
    right = left + rng.randint(200, 1200)
    k = rng.choice([2, 3, 4, 5, 6, 8, 9, 10, 12])
    found = [n for n in range(left, right + 1) if _divisor_count(n) == k]
    answer = len(found)
    if not 1 <= answer <= 15:
        raise Retry
    prompt = (
        f"Найдите количество натуральных чисел на отрезке [{left}; {right}], "
        f"у которых ровно <b>{k}</b> натуральных делителей."
    )
    explanation = (
        "Перебираем числа отрезка и считаем делители. Подходящие числа: "
        + (", ".join(map(str, found[:12])) + ("…" if len(found) > 12 else "")) +
        f". Их количество: <b>{answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"left": left, "right": right, "k": k}, "answer_kind": "int"}


def solve_divisors25(params):
    return sum(1 for n in range(params["left"], params["right"] + 1)
               if _divisor_count(n) == params["k"])


# ------------------------------------------------------------------ № 26 медиана
def gen_median26(rng):
    arr = [rng.randint(1, 100) for _ in range(rng.choice([9, 11, 13]))]
    k = rng.choice([2, 3, 4, 5])
    left = sorted(x for x in arr if x % k != 0)
    if not left or len(left) % 2 == 0:
        raise Retry
    answer = left[len(left) // 2]
    prompt = (
        "Дан массив чисел: "
        f"<code>{', '.join(map(str, arr))}</code>. "
        f"Из массива удалили все числа, кратные {k}. Найдите медиану оставшихся чисел."
    )
    explanation = (
        f"После удаления остаётся {len(left)} чисел: {', '.join(map(str, left))}. "
        f"Медиана — <b>{answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"arr": arr, "k": k}, "answer_kind": "int"}


def solve_median26(params):
    left = sorted(x for x in params["arr"] if x % params["k"] != 0)
    return left[len(left) // 2]


# ------------------------------------------------------------------ № 27 пары
def _max_pair27(arr, distance):
    best = None
    for i in range(len(arr)):
        for j in range(i + distance, len(arr)):
            s = arr[i] + arr[j]
            if best is None or s > best:
                best = s
    return best


def gen_pairs27(rng):
    arr = [rng.randint(1, 60) for _ in range(rng.randint(8, 14))]
    distance = rng.randint(2, 4)
    answer = _max_pair27(arr, distance)
    if answer is None:
        raise Retry
    prompt = (
        "Дан массив чисел: "
        f"<code>{', '.join(map(str, arr))}</code>. "
        f"Найдите максимальную сумму двух элементов, индексы которых отличаются "
        f"не менее чем на {distance}."
    )
    explanation = (
        "Перебираем все допустимые пары и запоминаем максимальную сумму. "
        f"Ответ: <b>{answer}</b>."
    )
    return {"prompt": prompt, "answer": str(answer), "explanation": explanation,
            "params": {"arr": arr, "distance": distance}, "answer_kind": "int"}


def solve_pairs27(params):
    return _max_pair27(params["arr"], params["distance"])


# ------------------------------------------------------------------ registry
TYPES = [
    {"id": "ege1_paths", "ege": 1, "title": "Графы и пути", "topic": "Графы",
     "difficulty": "easy", "description": "Подсчёт количества путей в графе",
     "generate": gen_graph_paths, "solve": solve_graph_paths},
    {"id": "ege2_truth", "ege": 2, "title": "Таблицы истинности", "topic": "Логика",
     "difficulty": "easy", "description": "Сколько строк таблицы истинности дают 1",
     "generate": gen_truth_table, "solve": solve_truth_table},
    {"id": "ege4_huffman", "ege": 4, "title": "Код Хаффмана", "topic": "Кодирование",
     "difficulty": "medium", "description": "Длина оптимального префиксного кода",
     "generate": gen_huffman, "solve": solve_huffman},
    {"id": "ege5_digits", "ege": 5, "title": "Сумма цифр в системе счисления", "topic": "Системы счисления",
     "difficulty": "easy", "description": "Перевод числа и сумма его цифр",
     "generate": gen_base_digit_sum, "solve": solve_base_digit_sum},
    {"id": "ege5_base", "ege": 5, "title": "Поиск основания системы счисления", "topic": "Системы счисления",
     "difficulty": "medium", "description": "Наименьшее основание с заданным числом цифр",
     "generate": gen_base_find, "solve": solve_base_find},
    {"id": "ege6_executor", "ege": 6, "title": "Исполнитель", "topic": "Алгоритмы",
     "difficulty": "easy", "description": "Кратчайшая программа из двух команд",
     "generate": gen_executor, "solve": solve_executor},
    {"id": "ege8_words", "ege": 8, "title": "Комбинаторика", "topic": "Комбинаторика",
     "difficulty": "medium", "description": "Количество кодовых слов с ограничениями",
     "generate": gen_combinatorics, "solve": solve_combinatorics},
    {"id": "ege11_recursion", "ege": 11, "title": "Рекурсивная функция", "topic": "Алгоритмы",
     "difficulty": "medium", "description": "Значение рекурсивной функции",
     "generate": gen_recursion11, "solve": solve_recursion11},
    {"id": "ege12_string", "ege": 12, "title": "Обработка строк", "topic": "Строки",
     "difficulty": "easy", "description": "Последовательные замены в строке",
     "generate": gen_string_algo, "solve": solve_string_algo},
    {"id": "ege13_ip", "ege": 13, "title": "IP-адресация", "topic": "Сети",
     "difficulty": "easy", "description": "Адрес сети по IP и маске",
     "generate": gen_ip, "solve": solve_ip},
    {"id": "ege14_powers", "ege": 14, "title": "Степени двойки", "topic": "Системы счисления",
     "difficulty": "medium", "description": "Количество единиц в двоичной записи",
     "generate": gen_powers, "solve": solve_powers},
    {"id": "ege15_logic", "ege": 15, "title": "Логика с числом A", "topic": "Логика",
     "difficulty": "hard", "description": "Наименьшее A, при котором выражение истинно",
     "generate": gen_logic_a, "solve": solve_logic_a},
    {"id": "ege16_recursion", "ege": 16, "title": "Двойная рекурсия", "topic": "Алгоритмы",
     "difficulty": "medium", "description": "Значение функции с двумя рекурсивными вызовами",
     "generate": gen_recursion16, "solve": solve_recursion16},
    {"id": "ege17_array", "ege": 17, "title": "Обработка массива", "topic": "Массивы",
     "difficulty": "easy", "description": "Количество пар с условием",
     "generate": gen_array17, "solve": solve_array17},
    {"id": "ege19_game", "ege": 19, "title": "Игровые позиции", "topic": "Игры",
     "difficulty": "medium", "description": "Кто выигрывает при оптимальной игре",
     "generate": gen_game19, "solve": solve_game19},
    {"id": "ege23_dp", "ege": 23, "title": "Динамическое программирование", "topic": "Динамика",
     "difficulty": "medium", "description": "Количество маршрутов в сетке с препятствиями",
     "generate": gen_grid23, "solve": solve_grid23},
    {"id": "ege24_search", "ege": 24, "title": "Поиск подстроки", "topic": "Строки",
     "difficulty": "easy", "description": "Непересекающиеся вхождения",
     "generate": gen_substring24, "solve": solve_substring24},
    {"id": "ege25_divisors", "ege": 25, "title": "Делители", "topic": "Числа",
     "difficulty": "medium", "description": "Числа с заданным количеством делителей",
     "generate": gen_divisors25, "solve": solve_divisors25},
    {"id": "ege26_median", "ege": 26, "title": "Медиана", "topic": "Массивы",
     "difficulty": "easy", "description": "Медиана после фильтрации массива",
     "generate": gen_median26, "solve": solve_median26},
    {"id": "ege27_pairs", "ege": 27, "title": "Пары в массиве", "topic": "Массивы",
     "difficulty": "medium", "description": "Максимальная сумма пары с ограничением",
     "generate": gen_pairs27, "solve": solve_pairs27},
]

BY_ID = {t["id"]: t for t in TYPES}


def types_payload():
    return [{
        "id": t["id"], "ege": t["ege"], "title": t["title"], "topic": t["topic"],
        "difficulty": t["difficulty"], "description": t["description"],
    } for t in TYPES]


def numbers_payload():
    """Единый список номеров: реальный банк + генератор."""
    real = {int(row["ege"]): row for row in exam_bank.counts_payload()["numbers"]}
    out = []
    for n in range(1, 28):
        gen = TYPES_BY_EGE.get(n)
        r = real.get(n)
        if not gen and not r:
            continue
        out.append({
            "ege": n,
            "title": gen[0]["title"] if gen else r["title"],
            "topic": gen[0]["topic"] if gen else r["topic"],
            "real": int(r["count"]) if r else 0,
            "generated": bool(gen),
            "typeId": gen[0]["id"] if gen else "",
        })
    return out


def random_type_id(rng=None):
    rng = rng or random
    return rng.choice(TYPES)["id"]


def generate_verified(type_id, rng=None, attempts=50):
    """Генерирует задачу и проверяет её независимым решателем.

    Возвращает dict с prompt, answer, explanation, params, checks, attempts.
    Бросает ValueError, если за отведённое число попыток решаемая задача не нашлась.
    """
    rng = rng or random
    t = BY_ID.get(type_id)
    if not t:
        raise ValueError(f"Неизвестный тип задания: {type_id}")
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            task = t["generate"](rng)
        except Retry as e:
            last_error = e
            continue
        except Exception as e:  # генератор не должен ронять сервер
            last_error = e
            continue
        checks = []
        try:
            solved = t["solve"](task["params"])
        except Exception as e:
            last_error = e
            continue
        checks.append(f"Попытка {attempt}: независимый решатель получил ответ {solved}")
        if not answers_match(task["answer"], solved):
            last_error = f"решатель дал {solved}, генератор ожидал {task['answer']}"
            continue
        checks.append("Ответ решателя совпал с эталоном")
        answer = str(task.get("answer", "")).strip()
        if not answer:
            last_error = "пустой ответ"
            continue
        if len(task.get("prompt", "")) < 40:
            last_error = "слишком короткое условие"
            continue
        if task.get("answer_kind") == "int":
            try:
                int(answer)
            except ValueError:
                last_error = "целочисленный ответ не является числом"
                continue
        checks.append("Условие и ответ прошли проверку на вырожденность")
        task["checks"] = checks
        task["attempts"] = attempt
        task["type"] = type_id
        task["ege"] = t["ege"]
        task["title"] = t["title"]
        task["topic"] = t["topic"]
        task["difficulty"] = t["difficulty"]
        task["source"] = "generated"
        task["source_url"] = ""
        return task
    raise ValueError(f"Не удалось сгенерировать решаемую задачу «{t['title']}»: {last_error}")


# ------------------------------------------------------------------ режимы тренировки
TYPES_BY_EGE = {}
for _t in TYPES:
    TYPES_BY_EGE.setdefault(_t["ege"], []).append(_t)

SOURCES = ("real", "generated", "mixed")


def available_numbers(source="mixed"):
    """Номера заданий, для которых есть реальный банк или генератор."""
    real = set(exam_bank.numbers())
    generated = set(TYPES_BY_EGE)
    if source == "real":
        return sorted(real)
    if source == "generated":
        return sorted(generated)
    return sorted(real | generated)


def _generated_task(number, rng):
    options = TYPES_BY_EGE.get(int(number))
    if not options:
        return None
    t = rng.choice(options)
    try:
        return generate_verified(t["id"], rng)
    except ValueError:
        return None


def task_for_number(number, source="mixed", rng=None, exclude=None):
    """Одно задание выбранного номера из реального банка или генератора."""
    rng = rng or random
    task = None
    if source in ("real", "mixed"):
        items = exam_bank.sample(number, 1, rng, exclude=exclude)
        if items:
            task = exam_bank.to_exam_task(items[0])
    if task is None and source in ("generated", "mixed"):
        task = _generated_task(number, rng)
    return task


def build_tasks(mode="single", number=None, count=1, source="mixed", rng=None, numbers=None):
    """Собирает набор заданий для режимов: одно, серия, вариант.

    * single  — одно задание (случайное или выбранного номера);
    * drill   — count заданий одного номера;
    * variant — count заданий разных номеров;
    * numbers — явный список номеров (например, адаптивная подборка).
    """
    rng = rng or random
    mode = mode if mode in ("single", "drill", "variant") else "single"
    source = source if source in SOURCES else "mixed"
    try:
        count = int(count or 1)
    except (TypeError, ValueError):
        count = 1
    count = max(1, min(count, 27))

    if mode == "single":
        count = 1

    if mode in ("single", "drill"):
        if number is None:
            pool = available_numbers(source)
            if not pool:
                raise ValueError("Нет доступных заданий")
            number = rng.choice(pool)
        try:
            number = int(number)
        except (TypeError, ValueError):
            raise ValueError("Некорректный номер задания")
        if number not in available_numbers(source):
            raise ValueError(f"Для задания №{number} нет доступных заданий")
        tasks = []
        if source in ("real", "mixed"):
            tasks.extend(exam_bank.to_exam_task(x) for x in exam_bank.sample(number, count, rng))
        if len(tasks) < count and source in ("generated", "mixed"):
            for _ in range(count - len(tasks)):
                task = _generated_task(number, rng)
                if task is not None:
                    tasks.append(task)
        if not tasks:
            raise ValueError("Не удалось собрать задания — попробуйте другой номер")
        return tasks[:count]

    # variant
    pool = available_numbers(source)
    if not pool:
        raise ValueError("Нет доступных заданий")
    if numbers:
        picked = [int(n) for n in numbers if int(n) in pool]
        seen = set()
        picked = [n for n in picked if not (n in seen or seen.add(n))]
        if not picked:
            raise ValueError("Нет доступных заданий для выбранных номеров")
    else:
        picked = rng.sample(pool, min(count, len(pool)))
    count = min(count, len(picked))
    picked = picked[:count]
    tasks = []
    for n in picked:
        task = task_for_number(n, source, rng)
        if task is not None:
            tasks.append(task)
    if not tasks:
        raise ValueError("Не удалось собрать вариант — попробуйте ещё раз")
    return tasks
