"""Смоук-тест API: регистрация, уроки, проверка ответов, бой, магазин, квесты, админка."""
import json
import sys
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
TOKEN = None
FAILS = []


def call(method, path, body=None, token=None):
    t = token or TOKEN
    req = urllib.request.Request(BASE + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json",
                                          **({"Authorization": "Bearer " + t} if t else {})})
    try:
        r = urllib.request.urlopen(req, timeout=60)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def check(name, cond, extra=""):
    print(("  ✓ " if cond else "  ✗ ") + name + ("" if cond else f"  {extra}"))
    if not cond:
        FAILS.append(name)


def raw_blocks(lesson_id):
    import sqlite3, os
    dbp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "quest.db")
    con = sqlite3.connect(dbp)
    row = con.execute("SELECT blocks FROM lessons WHERE id=?", (lesson_id,)).fetchone()
    con.close()
    return json.loads(row[0]) if row else []


def find_any_block(kind):
    import sqlite3, os
    dbp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "quest.db")
    con = sqlite3.connect(dbp)
    rows = con.execute("SELECT id, blocks FROM lessons ORDER BY id").fetchall()
    con.close()
    for lid, raw in rows:
        for b in json.loads(raw):
            if b.get("type") == kind:
                return lid, b
    return None, None


def answer_for(b):
    t, d = b["type"], b.get("data", {})
    if t in ("quiz_choice", "quiz_equivalent", "quiz_compare", "quiz_whatif", "quiz_fix"):
        return d.get("correctIdx")
    if t == "quiz_extra":
        return d.get("extraIdx")
    if t == "quiz_multi":
        return d.get("correctIdxs")
    if t in ("quiz_fill", "quiz_input"):
        return d.get("answer")
    if t == "quiz_match":
        return d.get("correctPairs")
    if t == "quiz_parsons":
        return d.get("correctOrder")
    if t == "quiz_assemble":
        return d.get("correctLines")
    if t == "quiz_trace":
        return [row[1:] for row in d.get("rows", [])]
    if t == "quiz_hotspot":
        return [i for i, p in enumerate(d.get("parts", [])) if p.get("target")]
    if t == "quiz_output":
        return d.get("correctOrder")
    if t == "quiz_expr":
        return d.get("solutionOrder")
    if t == "quiz_bugline":
        return d.get("answerLine")
    if t == "quiz_blitz":
        return [bool(item.get("answer")) for item in d.get("items", [])]
    return None


def main():
    global TOKEN
    s, d = call("GET", "/api/health")
    check("health", s == 200 and d["lessons"] > 0, d)

    nick = "Тест_%d" % (abs(hash(BASE)) % 9999)
    s, d = call("POST", "/api/auth/register", {"nick": nick, "password": "test1234", "avatar": "🐍"})
    if s != 200:
        s, d = call("POST", "/api/auth/login", {"nick": nick, "password": "test1234"})
    check("регистрация/вход", s == 200 and "token" in d, d)
    TOKEN = d["token"]

    s, d = call("GET", "/api/courses")
    check("список курсов", s == 200 and len(d["courses"]) >= 4, d)
    first_course = d["courses"][0]
    s, d = call("GET", f"/api/courses/{first_course['id']}")
    check("уроки курса", s == 200 and len(d["lessons"]) >= 5, d)
    lid = d["lessons"][0]["id"]

    s, d = call("GET", f"/api/lessons/{lid}")
    check("урок загружен", s == 200 and d["lesson"]["blocks"], d)
    blocks = d["lesson"]["blocks"]
    secret_leak = [b["id"] for b in blocks if any(k in b["data"] for k in
                   ("correctIdx", "answer", "tests", "solution", "expectedOutput", "correctOrder"))]
    check("ответы не утекают в браузер", not secret_leak, secret_leak)
    new_blocks = [b for b in blocks if b["type"] in ("quiz_output", "quiz_expr", "quiz_bugline")]
    check("новые типы заданий безопасны",
          all(k not in b["data"] for b in new_blocks for k in ("correctOrder", "solutionOrder", "answerLine")),
          [b["data"] for b in new_blocks])

    blitz_lid, blitz_raw = find_any_block("quiz_blitz")
    if blitz_raw:
        s, lb = call("GET", f"/api/lessons/{blitz_lid}")
        blitz_pub = next(b for b in lb["lesson"]["blocks"] if b["id"] == blitz_raw["id"])
        items_pub = blitz_pub["data"].get("items", [])
        check("блиц не раскрывает ответы", s == 200 and items_pub and
              all("answer" not in it for it in items_pub), items_pub)
        items_raw = blitz_raw["data"]["items"]
        probe = items_raw[0]
        s, d = call("POST", f"/api/lessons/{blitz_lid}/blitz",
                    {"blockId": blitz_raw["id"], "index": 0, "value": probe["answer"]})
        check("блиц проверяет утверждение на сервере", s == 200 and d.get("correct") is True, d)
        s, d = call("POST", f"/api/lessons/{blitz_lid}/blitz",
                    {"blockId": blitz_raw["id"], "index": 0, "value": not probe["answer"]})
        check("блиц замечает неверное утверждение", s == 200 and d.get("correct") is False, d)
        s, me = call("GET", "/api/me")
        hp_before = me["user"]["hp"]
        s, d = call("POST", f"/api/lessons/{blitz_lid}/check",
                    {"blockId": blitz_raw["id"], "answer": [it["answer"] for it in items_raw]})
        check("верный блиц даёт XP", s == 200 and d["correct"] and d["rewards"]["xp"] > 0, d)
        s, d = call("POST", f"/api/lessons/{blitz_lid}/check",
                    {"blockId": blitz_raw["id"], "answer": [not it["answer"] for it in items_raw]})
        check("ошибки в блице не отнимают HP",
              s == 200 and not d["correct"] and d["user"]["hp"] == hp_before, d)

    quiz = next(b for b in blocks if b["type"] == "quiz_choice")
    raw = raw_blocks(lid)
    quiz_raw = next(b for b in raw if b["id"] == quiz["id"])
    correct_idx = quiz_raw["data"]["correctIdx"]
    s, d = call("POST", f"/api/lessons/{lid}/check", {"blockId": quiz["id"], "answer": correct_idx})
    check("верный ответ даёт XP", s == 200 and d["correct"] and d["rewards"]["xp"] > 0, d)
    s, d = call("POST", f"/api/lessons/{lid}/check", {"blockId": quiz["id"], "answer": (correct_idx + 1) % len(quiz["data"]["options"])})
    check("неверный ответ не засчитывается", s == 200 and not d["correct"], d)

    monster = next(b for b in blocks if b["type"] == "monster")
    monster_raw = next(b for b in raw if b["id"] == monster["id"])
    s, d = call("POST", f"/api/lessons/{lid}/run", {"blockId": monster["id"], "code": 'print("мусор")'})
    check("неверный код не проходит практику", s == 200 and not d["defeated"], d)
    s, d = call("POST", f"/api/lessons/{lid}/run",
                {"blockId": monster["id"], "code": monster_raw["data"].get("solution") or ""})
    check("верный код проходит практику", s == 200 and d["defeated"] and d["rewards"]["xp"] > 0, d)

    # визуальные сцены: холст и робот-лабиринт
    for kind, label in (("canvas", "холст"), ("maze", "лабиринт")):
        sl, sb = find_any_block(kind)
        if not sb:
            continue
        s, pub = call("GET", f"/api/lessons/{sl}")
        pub_b = next(b for b in pub["lesson"]["blocks"] if b["id"] == sb["id"])
        check(f"{label}: эталон не утекает в браузер", s == 200 and "target" not in pub_b["data"], pub_b.get("data"))
        s, d = call("POST", f"/api/lessons/{sl}/run",
                    {"blockId": sb["id"], "code": sb["data"].get("starterCode") or ""})
        check(f"{label}: стартовый код не проходит", s == 200 and not d["defeated"], d)
        s, d = call("POST", f"/api/lessons/{sl}/run", {"blockId": sb["id"], "code": sb["data"]["solution"]})
        check(f"{label}: верный код проходит", s == 200 and d["defeated"] and d["result"].get("success"),
              d.get("result") if s == 200 else d)
        if s == 200:
            if kind == "canvas":
                check("холст возвращает сцену", isinstance(d["result"].get("scene"), list), d["result"])
                check("холст не раскрывает эталон", "target" not in d["result"], d["result"].keys())
            else:
                check("лабиринт возвращает кадры маршрута", isinstance(d["result"].get("frames"), list)
                      and len(d["result"]["frames"]) > 1, d["result"])

    s, d = call("POST", "/api/run", {"code": "import os\nos.system('ls')"})
    check("опасный код заблокирован", not d["result"]["ok"] and "запрещ" in d["result"]["error"].lower(), d["result"])
    s, d = call("POST", "/api/run", {"code": "while True:\n    pass"})
    check("бесконечный цикл прерван", d["result"].get("timeout") is True, d["result"])
    s, d = call("POST", "/api/run", {"code": "print(sum(range(101)))"})
    check("песочница считает", d["result"]["stdout"].strip() == "5050", d["result"])
    s, d = call("POST", "/api/run", {"code": 'name = input()\nprint("Привет,", name)', "stdin": "Маг"})
    check("input() работает", "Привет, Маг" in d["result"]["stdout"], d["result"])

    # закрываем оставшиеся задания и завершаем урок
    answers = {"quiz_choice": 1, "quiz_fill": "print", "quiz_hotspot": [2], "quiz_fix": 0, "quiz_input": "2"}
    for b in raw:
        ans = answer_for(b)
        if ans is None:
            continue
        call("POST", f"/api/lessons/{lid}/check", {"blockId": b["id"], "answer": ans})
    s, d = call("POST", f"/api/lessons/{lid}/complete")
    check("урок завершается", s == 200 and d["progress"]["completed"], d)
    check("достижения выдаются", len(d.get("unlocked", [])) > 0, d.get("unlocked"))

    s, d = call("POST", f"/api/lessons/{lid}/hint", {"blockId": quiz["id"]})
    check("подсказка стоит энергии", s == 200 and "hint" in d, d)

    s, d = call("GET", "/api/dashboard")
    check("дашборд", s == 200 and d["continue"] and len(d["dailies"]) == 5, d)
    check("стрик считается", d["user"]["streak"] >= 1, d["user"]["streak"])

    s, d = call("GET", "/api/shop")
    check("магазин", s == 200 and len(d["products"]) >= 20, d)
    check("сеты снаряжения", s == 200 and len(d["sets"]) == 4 and d["sets"][0]["bonus2"], d.get("sets"))
    check("предметы открываются по урокам", any(p["locked"] for p in d["products"]), d["products"][:2])
    s, d = call("POST", "/api/shop/buy", {"productId": "pizza"})
    check("покупка списывает золото", s == 200, d)
    s, d = call("POST", "/api/inventory/use", {"productId": "pizza"})
    check("предмет используется", s == 200 and "Здоровье" in d["message"], d)
    s, d = call("GET", "/api/inventory")
    check("инвентарь с прогрессией", s == 200 and len(d["sets"]) == 4 and "petProgress" in d, d)
    s, d = call("POST", "/api/shop/buy", {"productId": "vim_master"})
    check("нельзя купить без золота", s == 400, d)

    s, d = call("GET", "/api/quests")
    check("квесты", s == 200 and len(d["campaign"]) >= 6 and len(d["dailies"]) == 5, d)
    done = [q for q in d["dailies"] if q["done"] and not q["claimed"]]
    if done:
        s, d = call("POST", "/api/quests/claim", {"code": done[0]["code"], "kind": "daily"})
        check("награда за задание дня", s == 200 and d["rewards"]["xp"] > 0, d)

    s, d = call("GET", "/api/leaderboard")
    check("рейтинг", s == 200 and d["leaders"], d)
    s, d = call("GET", "/api/admin/stats")
    check("админка закрыта для игрока", s == 403, d)

    s, d = call("POST", "/api/auth/login", {"nick": "admin", "password": "admin123"})
    check("вход админа", s == 200, d)
    admin_token = d["token"]
    s, d = call("GET", "/api/admin/stats", token=admin_token)
    check("админская статистика", s == 200 and d["stats"]["lessons"] >= 18, d)
    s, d = call("POST", "/api/admin/courses", {"title": "Тестовый курс", "icon": "🧪", "difficulty": "EASY"}, token=admin_token)
    check("создание курса", s == 200 and d.get("id"), d)
    cid = d["id"]
    s, d = call("POST", "/api/admin/lessons", {"title": "Тестовый урок", "courseId": cid,
                                              "blocks": [{"id": "b1", "type": "text", "data": {"content": "привет"}}]}, token=admin_token)
    check("создание урока", s == 200 and d.get("id"), d)
    new_lid = d["id"]
    s, d = call("PATCH", f"/api/admin/lessons/{new_lid}", {"title": "Переименованный урок"}, token=admin_token)
    check("редактирование урока", s == 200, d)
    s, d = call("POST", f"/api/admin/lessons/{new_lid}/duplicate", token=admin_token)
    check("дублирование урока", s == 200, d)
    s, d = call("DELETE", f"/api/admin/courses/{cid}", token=admin_token)
    check("удаление курса с уроками", s == 200 and d["deletedLessons"] >= 2, d)

    s, d = call("GET", "/api/classrooms/options")
    check("классы: опции", s == 200 and d["courses"] and d["exam"], d)

    # --- организации: личное пространство и команда
    s, d = call("GET", "/api/orgs")
    check("организации: личный кабинет", s == 200 and any(o["isPersonal"] for o in d["orgs"]), d)
    s, d = call("POST", "/api/orgs", {"name": "Смоук-школа", "plan": "pilot"})
    check("организация создана", s == 200 and d["organization"]["id"], d)
    org_id = d["organization"]["id"]
    s, d = call("GET", f"/api/orgs/{org_id}")
    check("детали организации", s == 200 and d["isOwner"], d)
    s, d = call("PATCH", f"/api/orgs/{org_id}", {"name": "Смоук-школа 2", "plan": "pro"})
    check("настройки организации", s == 200 and d["organization"]["plan"]["key"] == "pro", d)
    s, d = call("POST", f"/api/orgs/{org_id}/members", {"nick": "demo", "role": "teacher"})
    check("преподаватель добавлен", s == 200 and any(m["nick"] == "demo" for m in d["members"]), d)
    demo_id = next((m["id"] for m in d.get("members", []) if m["nick"] == "demo"), 0)
    s, d = call("POST", f"/api/orgs/{org_id}/members/{demo_id}/remove")
    check("преподаватель убран", s == 200 and all(m["nick"] != "demo" for m in d["members"]), d)

    s, d = call("POST", "/api/classrooms", {"name": "Смоук-класс", "subject": "python", "orgId": org_id})
    check("класс создан", s == 200 and d["classroom"]["code"], d)
    class_id = d["classroom"]["id"]
    class_code = d["classroom"]["code"]
    check("класс привязан к организации", d["classroom"]["org"]["id"] == org_id, d)
    s, d = call("GET", "/api/classrooms")
    check("класс в списке учителя", s == 200 and any(c["id"] == class_id for c in d["owned"]), d)
    s, d = call("POST", "/api/classrooms/join", {"code": class_code.lower()})
    check("вступление по коду", s == 200 and d["role"] == "owner", d)
    s, d = call("POST", f"/api/classrooms/{class_id}/assignments",
                {"kind": "course", "ref": str(first_course["id"])})
    check("назначение курса", s == 200 and d.get("id"), d)
    assignment_id = d["id"]
    s, d = call("GET", f"/api/classrooms/{class_id}")
    check("детали класса", s == 200 and d["role"] == "owner" and len(d["assignments"]) == 1, d)
    s, d = call("DELETE", f"/api/classrooms/{class_id}/assignments/{assignment_id}")
    check("удаление задания", s == 200, d)
    s, d = call("POST", f"/api/classrooms/{class_id}/rotate-code")
    check("смена кода", s == 200 and d["code"] != class_code, d)
    s, d = call("DELETE", f"/api/classrooms/{class_id}")
    check("удаление класса", s == 200, d)
    s, d = call("DELETE", f"/api/orgs/{org_id}")
    check("удаление организации", s == 200, d)

    # убираем тестового пользователя, чтобы не засорять рейтинг
    try:
        import sqlite3, os
        dbp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "quest.db")
        con = sqlite3.connect(dbp)
        row = con.execute("SELECT id FROM users WHERE nick=?", (nick,)).fetchone()
        if row:
            uid = row[0]
            for cid in [r[0] for r in con.execute("SELECT id FROM classrooms WHERE owner_id=?", (uid,))]:
                con.execute("DELETE FROM classroom_members WHERE classroom_id=?", (cid,))
                con.execute("DELETE FROM classroom_assignments WHERE classroom_id=?", (cid,))
                con.execute("DELETE FROM classrooms WHERE id=?", (cid,))
            con.execute("DELETE FROM org_members WHERE user_id=?", (uid,))
            con.execute("DELETE FROM organizations WHERE owner_id=?", (uid,))
            con.execute("""DELETE FROM notifications
                           WHERE user_id=(SELECT id FROM users WHERE nick='demo')
                             AND body LIKE '%Смоук-школа%'""")
            for table in ("progress", "attempts", "activity", "user_achievements",
                          "user_quests", "dailies", "inventory", "raid_hits",
                          "exam_attempts", "review_items", "user_skills", "ai_requests",
                          "project_submissions", "track_enrollments", "notifications",
                          "comments", "comment_votes", "reports", "snippets",
                          "classroom_members"):
                con.execute(f"DELETE FROM {table} WHERE user_id=?", (uid,))
            con.execute("UPDATE classroom_assignments SET created_by=NULL WHERE created_by=?", (uid,))
            con.execute("DELETE FROM users WHERE id=?", (uid,))
            con.commit()
        con.close()
    except Exception:
        pass

    print()
    if FAILS:
        print(f"ПРОВАЛЕНО: {len(FAILS)} → {FAILS}")
        sys.exit(1)
    print("✓ Все проверки API пройдены")


if __name__ == "__main__":
    main()
