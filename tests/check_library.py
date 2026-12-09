"""Проверка личной библиотеки материалов преподавателя.

Запуск: python tests/check_library.py
Использует временную базу, основная data/quest.db не меняется.
"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))
sys.path.insert(0, os.path.join(ROOT, "content"))

TMP = tempfile.mkdtemp(prefix="pq_library_")
os.environ["PQ_DB"] = os.path.join(TMP, "test.db")

import auth          # noqa: E402
import db            # noqa: E402
import library       # noqa: E402
import orgs          # noqa: E402
import seed          # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

FAILS = []


def check(name, cond, extra=""):
    print(("  OK   " if cond else "  FAIL ") + name + ("" if cond else f"  {extra}"))
    if not cond:
        FAILS.append(name)


def user(uid):
    return db.one("SELECT * FROM users WHERE id=?", (uid,))


def main():
    db.init()
    seed.run()

    owner = user(auth.create_user("lib_owner", "test1234"))
    teacher = user(auth.create_user("lib_teacher", "test1234"))
    outsider = user(auth.create_user("lib_outsider", "test1234"))
    guest = user(auth.create_user("lib_guest", "", is_guest=1))

    # --- создание
    res, err = library.create(guest, {"title": "Мой курс"})
    check("гостю нельзя создать курс", res is None and "зарегистр" in err, err)
    res, err = library.create(owner, {"title": "Ку"})
    check("короткое название отклонено", res is None and "3" in err, err)

    res, err = library.create(owner, {"title": "Мой курс Python", "description": "Личный",
                                      "visibility": "private", "icon": "🐍"})
    check("курс создан", bool(res) and not err, err)
    course_id = res["course"]["id"]
    check("курс привязан к организации", bool(res["course"]["org"]["id"]))
    check("автор курса", res["course"]["owner"]["id"] == owner["id"])
    check("видимость private", res["course"]["visibility"] == "private")

    personal = orgs.ensure_personal(owner)
    check("курс попал в личный кабинет", res["course"]["org"]["id"] == personal["id"])

    # --- список
    lib = library.list_library(owner["id"])
    check("курс в разделе 'мои'", any(c["id"] == course_id for c in lib["mine"]))
    check("доступные организации для создания", any(o["id"] == personal["id"] for o in lib["orgs"]))
    check("системные курсы в списке", len(lib["system"]) > 0)

    # --- доступ
    got, err = library.get(outsider["id"], course_id)
    check("чужой не видит приватный курс", got is None and "доступ" in err, err)
    got, err = library.get(owner["id"], course_id)
    check("автор открывает курс", bool(got) and not err, err)
    check("у курса нет уроков", got["lessons"] == [])

    # --- организация: добавляем преподавателя
    org, err = orgs.create(owner, "Школа Python", "pilot")
    check("организация создана", bool(org) and not err, err)
    org_id = org["organization"]["id"]
    res, err = orgs.add_member(owner["id"], org_id, "lib_teacher", "teacher")
    check("преподаватель добавлен", bool(res) and not err, err)

    res, err = library.create(owner, {"title": "Курс команды", "orgId": org_id, "visibility": "org"})
    check("курс команды создан", bool(res) and not err, err)
    team_course = res["course"]["id"]
    check("видимость org", res["course"]["visibility"] == "org")

    got, err = library.get(teacher["id"], team_course)
    check("преподаватель видит курс организации", bool(got) and not err, err)
    check("преподаватель может его редактировать", got["canManage"])
    got, err = library.get(teacher["id"], course_id)
    check("преподаватель не видит приватный курс коллеги", got is None, err)

    res, err = library.create(teacher, {"title": "Чужой курс", "orgId": org_id})
    check("преподаватель организации создаёт курс", bool(res) and not err, err)

    # --- редактирование
    res, err = library.update(outsider["id"], team_course, {"title": "Взлом"})
    check("чужой не редактирует курс", res is None and "автор" in err, err)
    res, err = library.update(owner["id"], team_course, {"title": "Курс команды 2", "difficulty": "HARD",
                                                          "visibility": "private"})
    check("курс обновлён", bool(res) and not err, err)
    check("название обновилось", res["course"]["title"] == "Курс команды 2")
    check("сложность обновилась", res["course"]["difficulty"] == "HARD")
    check("видимость обновилась", res["course"]["visibility"] == "private")

    # --- уроки
    res, err = library.add_lesson(outsider["id"], team_course, {"title": "Урок"})
    check("чужой не добавляет урок", res is None and "автор" in err, err)
    res, err = library.add_lesson(owner["id"], team_course, {"title": "Урок 1", "icon": "📖"})
    check("урок добавлен", bool(res) and not err, err)
    lesson_id = res["id"]

    res, err = library.update_lesson(owner["id"], lesson_id, {"blocks": [
        {"type": "heading", "data": {"title": "Старт", "chapter": "ШАГ 1", "icon": "🚀"}},
        {"type": "text", "data": {"content": "<p>Привет <script>alert(1)</script></p>"}},
        {"type": "code", "data": {"title": "Код", "code": "print('hi')"}},
        {"type": "quiz_choice", "data": {"question": "2+2?", "options": ["3", "4"], "correctIdx": 1}},
        {"type": "quiz_input", "data": {"question": "Город?", "answer": "Москва"}},
    ]})
    check("блоки сохранены", bool(res) and not err, err)

    got, err = library.get(owner["id"], team_course)
    blocks = got["lessons"][0]["blocks"]
    check("пять блоков сохранены", len(blocks) == 5, [b["type"] for b in blocks])
    check("heading сохранён", blocks[0]["type"] == "heading")
    text_block = next(b for b in blocks if b["type"] == "text")
    check("script вырезан из текста", "script" not in text_block["data"]["content"].lower())
    check("текст остался", "Привет" in text_block["data"]["content"])
    choice = next(b for b in blocks if b["type"] == "quiz_choice")
    check("quiz_choice корректный ответ", choice["data"]["correctIdx"] == 1)
    inp = next(b for b in blocks if b["type"] == "quiz_input")
    check("quiz_input принимает ответ", "Москва" in inp["data"]["accept"])

    res, err = library.update_lesson(owner["id"], lesson_id, {"blocks": "нет"})
    check("блоки не список отклонены", res is None and "списк" in err, err)

    # --- копирование системного курса
    system = db.one("SELECT * FROM courses WHERE org_id IS NULL AND published=1 ORDER BY id LIMIT 1")
    res, err = library.duplicate(owner, system["id"], {"orgId": personal["id"], "title": "Копия основ"})
    check("системный курс скопирован", bool(res) and not err, err)
    fork_id = res["course"]["id"]
    check("у копии есть источник", res["course"]["sourceId"] == system["id"])
    check("у копии есть уроки", len(res["lessons"]) > 0)
    check("копия в личной библиотеке", res["course"]["org"]["id"] == personal["id"])
    check("копия принадлежит автору", res["course"]["owner"]["id"] == owner["id"])

    res, err = library.duplicate(outsider, course_id, {})
    check("чужой не копирует приватный курс", res is None and "доступ" in err, err)

    # --- видимость и назначение
    got, err = library.get(teacher["id"], team_course)
    check("после смены на private преподаватель теряет доступ", got is None, err)
    library.update(owner["id"], team_course, {"visibility": "org"})
    assignable = {r["id"] for r in library.assignable_courses(teacher["id"])}
    check("приватный курс коллеги не назначается", course_id not in assignable)
    check("курс организации назначается", team_course in assignable)
    check("системный курс назначается", system["id"] in assignable)

    catalog = {r["id"] for r in library.catalog_courses()}
    check("приватный курс не в каталоге", course_id not in catalog)
    check("системные курсы в каталоге", system["id"] in catalog)

    # --- удаление
    res, err = library.delete_lesson(outsider["id"], lesson_id)
    check("чужой не удаляет урок", res is None and "автор" in err, err)
    res, err = library.delete(outsider["id"], team_course)
    check("чужой не удаляет курс", res is None and "автор" in err, err)
    res, err = library.delete(owner["id"], team_course)
    check("курс удалён", bool(res) and not err, err)
    check("уроки удалены", not db.one("SELECT id FROM lessons WHERE id=?", (lesson_id,)))
    got, err = library.get(owner["id"], team_course)
    check("удалённый курс недоступен", got is None, err)

    print()
    if FAILS:
        print("✗ Провалено:", len(FAILS))
        for f in FAILS:
            print("   -", f)
        return 1
    print("✓ Библиотека материалов работает: создание, видимость, импорт, блоки и права")
    return 0


if __name__ == "__main__":
    sys.exit(main())
