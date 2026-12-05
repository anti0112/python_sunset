"""Мини-DSL для описания уроков: теория, примеры кода, задания и практика."""


def H(chapter, title, icon="🎯"):
    return {"type": "heading", "data": {"chapter": chapter, "title": title, "icon": icon}}


def T(content):
    return {"type": "text", "data": {"content": content}}


def C(title, code, note=""):
    return {"type": "code", "data": {"title": title, "code": code, "note": note}}


def _msgs(ok, err):
    return {"successMsg": ok, "errorMsg": err}


def choice(question, options, correct, ok="Верно!", err="Не то. Попробуй ещё раз."):
    return {"type": "quiz_choice", "data": {"question": question, "options": options, "correctIdx": correct, **_msgs(ok, err)}}


def multi(question, options, correct, ok="Все варианты верны!", err="Где-то ошибка — проверь набор."):
    return {"type": "quiz_multi", "data": {"question": question, "options": options, "correctIdxs": correct, **_msgs(ok, err)}}


def extra(category, items, extra_idx, ok="Точно, это лишнее!", err="Подумай, что не подходит к остальным."):
    return {"type": "quiz_extra", "data": {"category": category, "items": items, "extraIdx": extra_idx, **_msgs(ok, err)}}


def fill(question, template, answer, hint="", accept=None, ok="Верно!", err="Не подходит."):
    return {"type": "quiz_fill", "data": {"question": question, "codeTemplate": template, "answer": answer,
                                          "accept": accept or [], "hint": hint, **_msgs(ok, err)}}


def inp(question, answer, hint="", accept=None, ok="Верно!", err="Не совпало."):
    return {"type": "quiz_input", "data": {"question": question, "answer": answer, "accept": accept or [],
                                           "hint": hint, **_msgs(ok, err)}}


def equivalent(original, question, options, correct, ok="Верно!", err="Сравни поведение кода внимательнее."):
    return {"type": "quiz_equivalent", "data": {"originalCode": original, "question": question, "options": options,
                                                "correctIdx": correct, **_msgs(ok, err)}}


def compare(code1, code2, question, options, correct, ok="Верно!", err="Присмотрись к деталям."):
    return {"type": "quiz_compare", "data": {"code1": code1, "code2": code2, "question": question,
                                             "options": options, "correctIdx": correct, **_msgs(ok, err)}}


def whatif(original, modified, question, options, correct, ok="Верно!", err="Проследи, что изменилось."):
    return {"type": "quiz_whatif", "data": {"originalCode": original, "modifiedCode": modified, "question": question,
                                            "options": options, "correctIdx": correct, **_msgs(ok, err)}}


def fix(broken, question, options, correct, ok="Верно!", err="Ошибка в другом месте."):
    return {"type": "quiz_fix", "data": {"brokenCode": broken, "question": question, "options": options,
                                         "correctIdx": correct, **_msgs(ok, err)}}


def match(question, left, right, pairs, ok="Все пары верны!", err="Пары перепутаны."):
    return {"type": "quiz_match", "data": {"question": question, "left": left, "right": right,
                                           "correctPairs": pairs, **_msgs(ok, err)}}


def parsons(question, lines, order=None, ok="Порядок верный!", err="Строки стоят не на своих местах."):
    return {"type": "quiz_parsons", "data": {"question": question, "lines": lines,
                                             "correctOrder": order or list(range(len(lines))), **_msgs(ok, err)}}


def assemble(question, all_lines, correct, ok="Код собран верно!", err="Не тот набор строк или порядок."):
    return {"type": "quiz_assemble", "data": {"question": question, "allLines": all_lines,
                                              "correctLines": correct, **_msgs(ok, err)}}


def trace(question, code, headers, rows, ok="Трассировка верна!", err="Значения не совпали."):
    return {"type": "quiz_trace", "data": {"question": question, "code": code, "headers": headers,
                                           "rows": rows, **_msgs(ok, err)}}


def hotspot(question, code, parts, ok="Верно!", err="Не та часть кода."):
    """parts: список (текст, является_целью)."""
    return {"type": "quiz_hotspot", "data": {"question": question, "code": code,
                                             "parts": [{"text": t, "target": bool(g)} for t, g in parts],
                                             **_msgs(ok, err)}}


def stdout(question, code, lines, correct_order, ok="Вывод собран верно!", err="Проверь порядок и значения строк."):
    """Собери вывод: lines — все строки-фишки (включая ловушки), correct_order — индексы верного вывода."""
    return {"type": "quiz_output", "data": {"question": question, "code": code, "lines": lines,
                                            "correctOrder": correct_order, **_msgs(ok, err)}}


def expr(question, tokens, target, solution_order, ok="Выражение верное!", err="Получилось не то число."):
    """Собери выражение: tokens — токены, target — цель, solution_order — один из верных порядков индексов."""
    return {"type": "quiz_expr", "data": {"question": question, "tokens": tokens, "target": target,
                                          "solutionOrder": solution_order, **_msgs(ok, err)}}


def bugline(question, code, answer_line, symptom="", ok="Верно, это та самая строка!", err="Ошибка в другой строке."):
    """Найди строку с багом: answer_line — номер строки с единицы."""
    return {"type": "quiz_bugline", "data": {"question": question, "code": code, "answerLine": answer_line,
                                             "symptom": symptom, **_msgs(ok, err)}}


def blitz(question, items, seconds=45, pass_score=None, ok="Блиц пройден!", err="Порог не набран — попробуй ещё раз."):
    """Блиц: список утверждений, на каждое нужно ответить «верно» или «неверно».

    items принимает словари {"text", "answer", "code"} или кортежи (text, answer[, code]).
    """
    normalized = []
    for item in items:
        if isinstance(item, dict):
            text = item.get("text", "")
            code = item.get("code", "")
            answer = bool(item.get("answer"))
        else:
            text = item[0]
            answer = bool(item[1])
            code = item[2] if len(item) > 2 else ""
        normalized.append({"text": text, "code": code, "answer": answer})
    total = len(normalized)
    threshold = pass_score if pass_score is not None else max(1, round(total * 0.7))
    return {"type": "quiz_blitz", "data": {"question": question, "items": normalized, "seconds": int(seconds),
                                           "passScore": int(threshold), **_msgs(ok, err)}}


def monster(name, icon, task, starter, hint, tests=None, expected_output=None, difficulty="EASY",
            hp=100, xp=60, gold=15, required=None, forbidden=None, stdin="", solution=""):
    return {"type": "monster", "data": {
        "name": name, "icon": icon, "difficulty": difficulty, "hp": hp, "task": task,
        "starterCode": starter, "hint": hint, "tests": tests or [], "expectedOutput": expected_output,
        "requiredPattern": required, "forbiddenPattern": forbidden, "stdin": stdin, "solution": solution,
        "reward": {"xp": xp, "gold": gold},
    }}


def practice(task, starter, hint, tests=None, expected_output=None, difficulty="EASY",
             xp=50, gold=10, required=None, forbidden=None, stdin="", solution=""):
    """Практическое задание с проверкой кода. Внутри используется тип monster,
    чтобы не менять серверную логику, но в интерфейсе это обычная практика."""
    return monster("Практика", "💻", task, starter, hint, tests=tests,
                   expected_output=expected_output, difficulty=difficulty, hp=100,
                   xp=xp, gold=gold, required=required, forbidden=forbidden,
                   stdin=stdin, solution=solution)


def canvas(task, starter, target, hint="", difficulty="EASY", xp=70, gold=15,
           required=None, forbidden=None, ok="Рисунок готов!", err="Рисунок пока не совпал.", solution=""):
    """Холст: код ученика рисует фигуры, сервер сравнивает сцену с эталоном.

    target — список фигур: {"op": "rect"/"circle"/"line"/"text"/"emoji", ...}.
    """
    return {"type": "canvas", "data": {
        "task": task, "starterCode": starter, "target": target or [], "hint": hint,
        "difficulty": difficulty, "requiredPattern": required, "forbiddenPattern": forbidden,
        "reward": {"xp": xp, "gold": gold}, "solution": solution, **_msgs(ok, err),
    }}


def maze(task, grid, starter, hint="", difficulty="EASY", xp=70, gold=15,
         required=None, forbidden=None, ok="Робот добрался до флага!", err="Робот не дошёл до флага — проверь маршрут.", solution=""):
    """Лабиринт: код двигает робота по сетке. S — старт, G — флаг, * — звезда, # — стена."""
    return {"type": "maze", "data": {
        "task": task, "grid": grid or [], "starterCode": starter, "hint": hint,
        "difficulty": difficulty, "requiredPattern": required, "forbiddenPattern": forbidden,
        "reward": {"xp": xp, "gold": gold}, "solution": solution, **_msgs(ok, err),
    }}


# ---------------------------------------------------------------- визуальная теория
# Небольшие HTML-конструкторы для страниц-шпаргалок. Все они возвращают строку,
# поэтому их можно склеивать и передавать в T(...) как обычный текст теории.
def lead(text):
    return f'<p class="th-lead">{text}</p>'


def h3(text, icon="◆"):
    return f'<h3 class="th-h3"><span class="th-h3-ico">{icon}</span>{text}</h3>'


def bullets(items):
    return '<ul class="th-list">' + "".join(f"<li>{item}</li>" for item in items) + "</ul>"


def note(text, kind="tip", title=""):
    icons = {"tip": "💡", "key": "🔑", "warn": "⚠️", "idea": "🧠", "code": "🧪"}
    icon = icons.get(kind, "💡")
    head = f"<b>{title}</b>" if title else ""
    return (f'<div class="th-note th-{kind}"><div class="th-note-ico">{icon}</div>'
            f'<div>{head}<p>{text}</p></div></div>')


def cards(items):
    return '<div class="th-cards">' + "".join(
        f'<div class="th-card"><div class="th-card-ico">{icon}</div>'
        f'<b>{title}</b><span>{text}</span></div>'
        for icon, title, text in items) + "</div>"


def flow(items):
    return '<div class="th-flow">' + "".join(
        f'<div class="th-flow-item"><b>{title}</b><span>{text}</span></div>'
        for title, text in items) + "</div>"


def table(headers, rows):
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return (f'<div class="th-table-wrap"><table class="th-table"><thead><tr>{head}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def compare_panels(left_title, left, right_title, right, left_kind="good", right_kind="bad"):
    return (f'<div class="th-compare">'
            f'<div class="th-compare-col {left_kind}"><div class="th-compare-head">{left_title}</div>'
            f'<div class="th-compare-body">{left}</div></div>'
            f'<div class="th-compare-col {right_kind}"><div class="th-compare-head">{right_title}</div>'
            f'<div class="th-compare-body">{right}</div></div></div>')


def figure(icon, title, text=""):
    return (f'<div class="th-figure"><div class="th-figure-ico">{icon}</div>'
            f'<div><b>{title}</b><span>{text}</span></div></div>')


def pills(items):
    return '<div class="th-pills">' + "".join(f'<span class="th-pill">{item}</span>' for item in items) + "</div>"


def divider():
    return '<hr class="th-divider">'



def test(name, code):
    return {"name": name, "code": code}


def lesson(title, icon, description, blocks, difficulty="EASY"):
    return {"title": title, "icon": icon, "description": description, "difficulty": difficulty, "blocks": blocks}


def course(title, icon, description, difficulty, required_level, lessons):
    return {"title": title, "icon": icon, "description": description, "difficulty": difficulty,
            "requiredLevel": required_level, "lessons": lessons}
