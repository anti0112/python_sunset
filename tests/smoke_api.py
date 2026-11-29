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


<<<<<<< HEAD
=======
def raw_blocks(lesson_id):
    import sqlite3, os
    dbp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "quest.db")
    con = sqlite3.connect(dbp)
    row = con.execute("SELECT blocks FROM lessons WHERE id=?", (lesson_id,)).fetchone()
    con.close()
    return json.loads(row[0]) if row else []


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
    return None


>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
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

    quiz = next(b for b in blocks if b["type"] == "quiz_choice")
<<<<<<< HEAD
    correct_idx = next(i for i, o in enumerate(quiz["data"]["options"]) if "2 + 2" in o) if "print('2 + 2')" in quiz["data"]["question"] else 1
    s, d = call("POST", f"/api/lessons/{lid}/check", {"blockId": quiz["id"], "answer": correct_idx})
    check("верный ответ даёт XP", s == 200 and d["correct"] and d["rewards"]["xp"] > 0, d)
    s, d = call("POST", f"/api/lessons/{lid}/check", {"blockId": quiz["id"], "answer": (correct_idx + 1) % 4})
    check("неверный ответ снимает HP", s == 200 and not d["correct"] and d["rewards"].get("hp", 0) < 0, d)

    monster = next(b for b in blocks if b["type"] == "monster")
    s, d = call("POST", f"/api/lessons/{lid}/run", {"blockId": monster["id"], "code": 'print("мусор")'})
    check("неверный код не побеждает монстра", s == 200 and not d["defeated"], d)
    s, d = call("POST", f"/api/lessons/{lid}/run",
                {"blockId": monster["id"], "code": 'print("Привет, Python!")\nprint("Я герой!")'})
    check("верный код побеждает монстра", s == 200 and d["defeated"] and d["rewards"]["xp"] > 0, d)
    check("урон по рейд-боссу начислен", d["result"].get("raidDamage", 0) > 0, d["result"].get("raidDamage"))
=======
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
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4

    s, d = call("POST", "/api/run", {"code": "import os\nos.system('ls')"})
    check("опасный код заблокирован", not d["result"]["ok"] and "запрещ" in d["result"]["error"].lower(), d["result"])
    s, d = call("POST", "/api/run", {"code": "while True:\n    pass"})
    check("бесконечный цикл прерван", d["result"].get("timeout") is True, d["result"])
    s, d = call("POST", "/api/run", {"code": "print(sum(range(101)))"})
    check("песочница считает", d["result"]["stdout"].strip() == "5050", d["result"])
    s, d = call("POST", "/api/run", {"code": 'name = input()\nprint("Привет,", name)', "stdin": "Маг"})
    check("input() работает", "Привет, Маг" in d["result"]["stdout"], d["result"])

<<<<<<< HEAD
    # закрываем оставшиеся испытания и завершаем урок
    import sqlite3, os
    dbp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "quest.db")
    con = sqlite3.connect(dbp)
    raw = con.execute("SELECT blocks FROM lessons WHERE id=?", (lid,)).fetchone()[0]
    con.close()
    answers = {"quiz_choice": 1, "quiz_fill": "print", "quiz_hotspot": [2], "quiz_fix": 0, "quiz_input": "2"}
    for b in json.loads(raw):
        if b["type"] == "quiz_choice":
            ans = b["data"]["correctIdx"]
        elif b["type"] in ("quiz_fill", "quiz_input"):
            ans = b["data"]["answer"]
        elif b["type"] == "quiz_hotspot":
            ans = [i for i, p in enumerate(b["data"]["parts"]) if p["target"]]
        elif b["type"] == "quiz_fix":
            ans = b["data"]["correctIdx"]
        else:
=======
    # закрываем оставшиеся задания и завершаем урок
    answers = {"quiz_choice": 1, "quiz_fill": "print", "quiz_hotspot": [2], "quiz_fix": 0, "quiz_input": "2"}
    for b in raw:
        ans = answer_for(b)
        if ans is None:
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
            continue
        call("POST", f"/api/lessons/{lid}/check", {"blockId": b["id"], "answer": ans})
    s, d = call("POST", f"/api/lessons/{lid}/complete")
    check("урок завершается", s == 200 and d["progress"]["completed"], d)
    check("достижения выдаются", len(d.get("unlocked", [])) > 0, d.get("unlocked"))

    s, d = call("POST", f"/api/lessons/{lid}/hint", {"blockId": quiz["id"]})
<<<<<<< HEAD
    check("подсказка стоит маны", s == 200 and "hint" in d, d)
=======
    check("подсказка стоит энергии", s == 200 and "hint" in d, d)
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4

    s, d = call("GET", "/api/dashboard")
    check("дашборд", s == 200 and d["continue"] and len(d["dailies"]) == 5, d)
    check("стрик считается", d["user"]["streak"] >= 1, d["user"]["streak"])

    s, d = call("GET", "/api/shop")
    check("магазин", s == 200 and len(d["products"]) >= 20, d)
    s, d = call("POST", "/api/shop/buy", {"productId": "pizza"})
    check("покупка списывает золото", s == 200, d)
    s, d = call("POST", "/api/inventory/use", {"productId": "pizza"})
<<<<<<< HEAD
    check("предмет используется", s == 200 and "HP" in d["message"], d)
=======
    check("предмет используется", s == 200 and "Здоровье" in d["message"], d)
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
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

<<<<<<< HEAD
=======
    # убираем тестового пользователя, чтобы не засорять рейтинг
    try:
        import sqlite3, os
        dbp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "quest.db")
        con = sqlite3.connect(dbp)
        row = con.execute("SELECT id FROM users WHERE nick=?", (nick,)).fetchone()
        if row:
            uid = row[0]
            for table in ("progress", "attempts", "activity", "user_achievements",
                          "user_quests", "dailies", "inventory", "raid_hits"):
                con.execute(f"DELETE FROM {table} WHERE user_id=?", (uid,))
            con.execute("DELETE FROM users WHERE id=?", (uid,))
            con.commit()
        con.close()
    except Exception:
        pass

>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
    print()
    if FAILS:
        print(f"ПРОВАЛЕНО: {len(FAILS)} → {FAILS}")
        sys.exit(1)
    print("✓ Все проверки API пройдены")


if __name__ == "__main__":
    main()
