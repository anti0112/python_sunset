"""Проверка классов учителя: группы, задания и прогресс.

Запуск: python tests/check_classrooms.py
Использует временную базу, основная data/quest.db не меняется.
"""
import os
import sys
import tempfile
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))
sys.path.insert(0, os.path.join(ROOT, "content"))

TMP = tempfile.mkdtemp(prefix="pq_classes_")
os.environ["PQ_DB"] = os.path.join(TMP, "test.db")

import auth          # noqa: E402
import classrooms    # noqa: E402
import community     # noqa: E402
import db            # noqa: E402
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

    teacher = auth.create_user("teacher_cls", "test1234")
    student = auth.create_user("student_cls", "test1234")
    other = auth.create_user("other_cls", "test1234")
    guest = auth.create_user("guest_cls", "test1234", is_guest=1)

    check("гостю нельзя создать класс",
          classrooms.create(user(guest), "Гостевой класс")[1] is not None)
    res, err = classrooms.create(user(teacher), "  ")
    check("короткое название отклонено", err is not None, err)
    res, err = classrooms.create(user(teacher), "11А · информатика", "ege", "Подготовка к экзамену")
    check("класс создан", not err and res["role"] == "owner", err)
    cid = res["classroom"]["id"]
    code = res["classroom"]["code"]
    check("код приглашения сгенерирован", len(code) == 6 and code.isalnum(), code)

    own = classrooms.list_for(teacher)
    check("учитель видит свой класс", len(own["owned"]) == 1 and own["owned"][0]["id"] == cid, own)
    check("ученик пока без классов", not classrooms.list_for(student)["joined"])

    res, err = classrooms.join(user(student), "ZZZZZZ")
    check("неверный код отклонён", err is not None, err)
    res, err = classrooms.join(user(student), code)
    check("ученик вступил по коду", not err and res["role"] == "student", err)
    res, err = classrooms.join(user(student), code.lower())
    check("повторное вступление идемпотентно", not err and res["classroom"]["membersCount"] == 1, res)
    res, err = classrooms.join(user(teacher), code)
    check("учитель не становится учеником", not err and res["role"] == "owner", res)
    check("учитель получил уведомление",
          community.notifications(teacher)["unread"] >= 1, community.notifications(teacher))

    opt = classrooms.options()
    check("опции: курсы", bool(opt["courses"]), opt.get("courses"))
    check("опции: треки", bool(opt["tracks"]), opt.get("tracks"))
    check("опции: проекты", bool(opt["projects"]), opt.get("projects"))
    check("опции: номера ЕГЭ", any(x["ege"] == 5 for x in opt["exam"]), opt.get("exam"))

    course = db.one("SELECT * FROM courses WHERE published=1 ORDER BY id LIMIT 1")
    track = db.one("SELECT * FROM tracks WHERE published=1 ORDER BY id LIMIT 1")
    project = db.one("SELECT * FROM projects WHERE published=1 ORDER BY id LIMIT 1")

    _, err = classrooms.add_assignment(student, cid, {"kind": "course", "ref": str(course["id"])})
    check("ученик не может назначать задания", err is not None, err)
    _, err = classrooms.update(student, cid, {"name": "Взлом"})
    check("ученик не может переименовать класс", err is not None, err)
    _, err = classrooms.rotate_code(student, cid)
    check("ученик не может менять код", err is not None, err)
    _, err = classrooms.delete(student, cid)
    check("ученик не может удалить класс", err is not None, err)
    _, err = classrooms.remove_member(student, cid, other)
    check("ученик не может убирать других", err is not None, err)

    _, err = classrooms.add_assignment(teacher, cid, {"kind": "unknown", "ref": "1"})
    check("неизвестный тип отклонён", err is not None, err)
    _, err = classrooms.add_assignment(teacher, cid, {"kind": "exam", "ref": "99"})
    check("несуществующий номер отклонён", err is not None, err)
    _, err = classrooms.add_assignment(teacher, cid, {"kind": "course", "ref": str(course["id"]),
                                                     "dueAt": "2026-13-40"})
    check("кривая дата отклонена", err is not None, err)

    for kind, ref in (("course", str(course["id"])), ("track", track["slug"]),
                      ("project", project["slug"]), ("exam", "5")):
        _, err = classrooms.add_assignment(teacher, cid, {"kind": kind, "ref": ref,
                                                         "dueAt": (date.today() + timedelta(days=7)).isoformat(),
                                                         "target": 2 if kind == "exam" else 1})
        check(f"задание добавлено: {kind}", err is None, err)
    _, err = classrooms.add_assignment(teacher, cid, {"kind": "course", "ref": str(course["id"])})
    check("дубль задания отклонён", err is not None, err)

    view, err = classrooms.get(student, cid)
    check("ученик видит задания", not err and len(view["assignments"]) == 4, err or view)
    check("ученик не видит код приглашения", view["classroom"]["code"] == "", view["classroom"])

    # имитируем прогресс ученика
    lessons = db.q("SELECT id FROM lessons WHERE course_id=? AND published=1", (course["id"],))
    for row in lessons:
        db.ex("""INSERT INTO progress(user_id, lesson_id, completed, updated_at) VALUES(?,?,1,?)
                 ON CONFLICT(user_id, lesson_id) DO UPDATE SET completed=1""", (student, row["id"], db.now()))
    for _ in range(2):
        db.ex("""INSERT INTO exam_attempts(user_id, ege, task_key, source, session_id, answer,
                                           correct, seconds, hint_used, created_at)
                 VALUES(?,?,?,?,?,?,1,10,0,?)""",
              (student, 5, "class-test", "real", "class", "1", db.now()))
    pid = db.one("SELECT id FROM projects WHERE slug=?", (project["slug"],))["id"]
    db.ex("""INSERT INTO project_submissions(user_id, project_id, code, repo_url, status, score,
                                             feedback, checks, created_at, updated_at)
             VALUES(?,?,?,?,?,?,?,?,?,?)""",
          (student, pid, "print('ok')", "", "accepted", 100, "", "[]", db.now(), db.now()))

    owner_view, err = classrooms.get(teacher, cid)
    check("учитель видит ученика", not err and len(owner_view["members"]) == 1, err or owner_view)
    member = owner_view["members"][0]
    by_kind = {}
    for a in owner_view["assignments"]:
        pr = next((p for p in member["progress"] if p["assignmentId"] == a["id"]), None)
        by_kind[a["kind"]] = pr
    check("курс засчитан автоматически",
          by_kind["course"] and by_kind["course"]["status"] == "done", by_kind.get("course"))
    check("практика ЕГЭ засчитана по цели",
          by_kind["exam"] and by_kind["exam"]["status"] == "done", by_kind.get("exam"))
    check("проект засчитан по принятой работе",
          by_kind["project"] and by_kind["project"]["status"] == "done", by_kind.get("project"))
    check("общий прогресс ученика вырос", member["pct"] > 0 and member["done"] >= 3, member)
    check("средний прогресс класса посчитан", owner_view["stats"]["avgPct"] > 0, owner_view["stats"])

    view, err = classrooms.get(student, cid)
    check("ученик видит свой прогресс", not err and view["stats"]["myPct"] > 0, err or view)
    check("в классе есть таблица лидеров", len(view["leaderboard"]) == 1, view.get("leaderboard"))

    # просроченное задание
    _, err = classrooms.add_assignment(teacher, cid, {
        "kind": "exam", "ref": "6", "target": 1,
        "dueAt": (date.today() - timedelta(days=1)).isoformat()})
    check("задание с дедлайном в прошлом добавлено", err is None, err)
    view, err = classrooms.get(student, cid)
    late = next((a for a in view["assignments"] if a["kind"] == "exam" and a["ref"] == "6"), None)
    check("просроченное задание отмечено", late and late["progress"]["status"] == "overdue", late)

    # код и участники
    _, err = classrooms.update(teacher, cid, {"name": "11Б · информатика", "description": "Новая группа"})
    check("учитель переименовал класс", err is None, err)
    check("название обновилось",
          db.one("SELECT name FROM classrooms WHERE id=?", (cid,))["name"] == "11Б · информатика")

    old_code = db.one("SELECT code FROM classrooms WHERE id=?", (cid,))["code"]
    res, err = classrooms.rotate_code(teacher, cid)
    new_code = (res or {}).get("code")
    check("код сменён", not err and new_code and new_code != old_code, err)
    _, err = classrooms.join(user(other), old_code)
    check("старый код больше не работает", err is not None, err)
    _, err = classrooms.join(user(other), new_code)
    check("новый код работает", err is None, err)

    _, err = classrooms.remove_member(teacher, cid, other)
    check("учитель убрал ученика", err is None, err)
    _, err = classrooms.get(other, cid)
    check("убранный ученик потерял доступ", err is not None, err)

    _, err = classrooms.leave(student, cid)
    check("ученик вышел из класса", err is None, err)
    _, err = classrooms.get(student, cid)
    check("после выхода доступа нет", err is not None, err)
    _, err = classrooms.join(user(student), new_code)
    check("можно вернуться по коду", err is None, err)
    _, err = classrooms.leave(teacher, cid)
    check("учитель не может выйти из своего класса", err is not None, err)

    _, err = classrooms.update(teacher, cid, {"archived": True})
    check("класс архивирован", err is None, err)
    _, err = classrooms.join(user(other), new_code)
    check("в архивный класс нельзя вступить", err is not None, err)
    classrooms.update(teacher, cid, {"archived": False})

    second, err = classrooms.create(user(teacher), "Второй класс", "python")
    check("второй класс создан", not err, err)
    second_id = second["classroom"]["id"]
    admins = classrooms.admin_list()
    check("админ видит классы", any(c["id"] == second_id for c in admins), admins)
    _, err = classrooms.admin_delete(second_id)
    check("админ удалил класс", err is None, err)
    _, err = classrooms.get(teacher, second_id)
    check("удалённый класс недоступен", err is not None, err)

    _, err = classrooms.delete(teacher, cid)
    check("учитель удалил класс", err is None, err)
    check("участники вычищены",
          db.one("SELECT COUNT(*) c FROM classroom_members WHERE classroom_id=?", (cid,))["c"] == 0)
    check("задания вычищены",
          db.one("SELECT COUNT(*) c FROM classroom_assignments WHERE classroom_id=?", (cid,))["c"] == 0)

    print()
    if FAILS:
        print(f"ПРОВАЛЕНО: {len(FAILS)} → {FAILS}")
        sys.exit(1)
    print("✓ Классы учителя работают: код, задания, прогресс и права")


if __name__ == "__main__":
    main()
