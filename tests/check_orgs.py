"""Проверка организаций репетиторов: роли, команда, классы и изоляция.

Запуск: python tests/check_orgs.py
Использует временную базу, основная data/quest.db не меняется.
"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))
sys.path.insert(0, os.path.join(ROOT, "content"))

TMP = tempfile.mkdtemp(prefix="pq_orgs_")
os.environ["PQ_DB"] = os.path.join(TMP, "test.db")

import auth          # noqa: E402
import classrooms    # noqa: E402
import db            # noqa: E402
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

    owner = user(auth.create_user("org_owner", "test1234"))
    teacher = user(auth.create_user("org_teacher", "test1234"))
    outsider = user(auth.create_user("org_outsider", "test1234"))
    guest = user(auth.create_user("org_guest", "", is_guest=1))

    # --- личный кабинет
    personal = orgs.ensure_personal(owner)
    check("личная организация создана", bool(personal), personal)
    again = orgs.ensure_personal(owner)
    check("личная организация не дублируется", again["id"] == personal["id"])
    listed = orgs.list_for(owner["id"])["orgs"]
    check("личная организация в списке", any(o["id"] == personal["id"] and o["isPersonal"] for o in listed))
    check("личная организация — роль владельца", listed[0]["role"] == "owner")

    # --- создание организации
    res, err = orgs.create(owner, "Шк", "pilot")
    check("короткое название отклонено", res is None and "3" in err, err)
    res, err = orgs.create(guest, "Школа", "pilot")
    check("гостю нельзя создать организацию", res is None, err)
    res, err = orgs.create(owner, "Школа Python", "pilot")
    check("организация создана", bool(res) and not err, err)
    org_id = res["organization"]["id"]
    check("создатель — владелец", res["role"] == "owner" and res["isOwner"])
    check("в организации один участник", len(res["members"]) == 1)
    check("в списке две организации", len(orgs.list_for(owner["id"])["orgs"]) == 2)

    # --- доступ и изоляция
    res, err = orgs.get(outsider["id"], org_id)
    check("чужой не видит организацию", res is None and "доступ" in err, err)
    res, err = orgs.get(teacher["id"], org_id)
    check("неучастник не видит организацию", res is None, err)

    # --- команда
    res, err = orgs.add_member(outsider["id"], org_id, "org_teacher", "teacher")
    check("не владелец не добавляет участников", res is None and "владелец" in err, err)
    res, err = orgs.add_member(owner["id"], org_id, "no_such_user", "teacher")
    check("несуществующий ник отклонён", res is None and "не найден" in err, err)
    res, err = orgs.add_member(owner["id"], org_id, "org_teacher", "teacher")
    check("преподаватель добавлен", bool(res) and not err, err)
    check("в команде двое", len(res["members"]) == 2)
    check("роль преподавателя", any(m["id"] == teacher["id"] and m["role"] == "teacher"
                                     for m in res["members"]))
    note = db.one("""SELECT * FROM notifications WHERE user_id=? AND title='Приглашение в организацию'
                     ORDER BY id DESC LIMIT 1""", (teacher["id"],))
    check("преподаватель получил уведомление", bool(note))
    res, err = orgs.add_member(owner["id"], org_id, "org_teacher", "teacher")
    check("повторное добавление отклонено", res is None and "уже" in err, err)
    res, err = orgs.add_member(owner["id"], org_id, "org_outsider", "assistant")
    check("помощник добавлен", bool(res) and not err, err)

    res, err = orgs.update_member(owner["id"], org_id, teacher["id"], "assistant")
    check("роль изменена", bool(res) and not err, err)
    check("теперь помощник", any(m["id"] == teacher["id"] and m["role"] == "assistant"
                                  for m in res["members"]))
    res, err = orgs.update_member(outsider["id"], org_id, teacher["id"], "teacher")
    check("менять роль может только владелец", res is None, err)
    res, err = orgs.update_member(owner["id"], org_id, owner["id"], "teacher")
    check("роль владельца не меняется", res is None and "владельца" in err, err)
    orgs.update_member(owner["id"], org_id, teacher["id"], "teacher")

    # --- классы внутри организации
    res, err = classrooms.create(outsider, "Чужой класс", "python", "", org_id)
    check("чужой не создаёт класс в организации", res is None, err)
    res, err = classrooms.create(teacher, "11А · информатика", "ege", "Подготовка", org_id)
    check("преподаватель создал класс", bool(res) and not err, err)
    class_id = res["classroom"]["id"]
    check("класс привязан к организации", res["classroom"]["org"]["id"] == org_id)
    check("создатель класса — владелец класса", res["isOwner"])

    owner_list = classrooms.list_for(owner["id"])["owned"]
    check("владелец видит класс команды", any(c["id"] == class_id for c in owner_list))
    check("у класса команды роль teacher для владельца организации",
          next(c for c in owner_list if c["id"] == class_id)["role"] == "teacher")
    teacher_list = classrooms.list_for(teacher["id"])["owned"]
    check("преподаватель видит свой класс", any(c["id"] == class_id and c["isOwner"] for c in teacher_list))
    check("нет дубля в 'где я учусь'", all(c["id"] != class_id for c in classrooms.list_for(teacher["id"])["joined"]))

    detail, err = classrooms.get(owner["id"], class_id)
    check("владелец организации открывает класс", bool(detail) and not err, err)
    check("управление классом доступно", detail["canManage"] and detail["role"] == "teacher")
    check("удалять класс может владелец организации", detail["canDelete"])
    detail, err = classrooms.get(outsider["id"], class_id)
    check("посторонний не открывает класс", detail is None and "доступ" in err, err)

    res, err = classrooms.add_assignment(owner["id"], class_id,
                                         {"kind": "exam", "ref": "1", "target": 2})
    check("менеджер организации назначает задание", bool(res) and not err, err)
    assignment_id = res["id"] if res else 0

    # --- помощник не управляет классом
    detail, err = classrooms.get(outsider["id"], class_id)
    check("помощник без класса не видит класс", detail is None, err)

    # --- передача класса
    res, err = orgs.transfer_class(teacher["id"], org_id, class_id, owner["id"])
    check("передавать класс может только владелец организации", res is None and "владелец" in err, err)
    res, err = orgs.transfer_class(owner["id"], org_id, class_id, outsider["id"])
    check("передать класс можно только менеджеру", res is None and "преподавател" in err, err)
    res, err = orgs.transfer_class(owner["id"], org_id, class_id, owner["id"])
    check("класс передан владельцу", bool(res) and not err, err)
    check("у класса новый учитель", any(c["id"] == class_id and c["owner"]["id"] == owner["id"]
                                        for c in res["classes"]))
    detail, err = classrooms.get(owner["id"], class_id)
    check("новый учитель стал владельцем класса", detail["isOwner"])

    # --- удаление участника
    res, err = orgs.remove_member(teacher["id"], org_id, outsider["id"])
    check("убирать участников может только владелец", res is None, err)
    res, err = orgs.remove_member(owner["id"], org_id, owner["id"])
    check("владельца убрать нельзя", res is None and "владельца" in err, err)
    res, err = orgs.remove_member(owner["id"], org_id, teacher["id"])
    check("преподаватель без классов удалён", bool(res) and not err, err)
    check("в команде снова двое", len(res["members"]) == 2)
    detail, err = orgs.get(teacher["id"], org_id)
    check("удалённый потерял доступ", detail is None, err)

    # --- архивирование и удаление
    res, err = orgs.archive(owner["id"], personal["id"])
    check("личный кабинет нельзя архивировать", res is None and "Личный" in err, err)
    res, err = orgs.archive(owner["id"], org_id)
    check("организация архивирована", bool(res) and not err, err)
    res, err = classrooms.create(owner, "Архивный класс", "python", "", org_id)
    check("в архивной организации нельзя создать класс", res is None and "архив" in err.lower(), err)
    check("архивная организация скрыта", all(o["id"] != org_id for o in orgs.list_for(owner["id"])["orgs"]))
    check("архивная организация видна в архиве",
          any(o["id"] == org_id for o in orgs.list_for(owner["id"])["archived"]))
    res, err = orgs.restore(owner["id"], org_id)
    check("организация восстановлена", bool(res) and not err, err)
    check("после восстановления снова в списке",
          any(o["id"] == org_id for o in orgs.list_for(owner["id"])["orgs"]))

    res, err = orgs.delete(owner["id"], org_id)
    check("нельзя удалить организацию с классом", res is None and "класс" in err.lower(), err)
    classrooms.delete(owner["id"], class_id)
    res, err = orgs.delete(owner["id"], org_id)
    check("нельзя удалить организацию с участником", res is None and "участник" in err.lower(), err)
    orgs.remove_member(owner["id"], org_id, outsider["id"])
    res, err = orgs.delete(owner["id"], org_id)
    check("пустая организация удалена", bool(res) and not err, err)
    res, err = orgs.get(owner["id"], org_id)
    check("удалённая организация недоступна", res is None, err)

    # --- миграция старых классов
    cur = db.ex("""INSERT INTO classrooms(org_id, owner_id, name, subject, description, code, archived, created_at)
                   VALUES(NULL,?,?,?,?,?,0,?)""",
                (outsider["id"], "Старый класс", "python", "", "OLD001", db.now()))
    legacy_id = cur.lastrowid
    orgs.backfill()
    legacy = db.one("SELECT * FROM classrooms WHERE id=?", (legacy_id,))
    check("старый класс получил организацию", bool(legacy["org_id"]))
    legacy_org = db.one("SELECT * FROM organizations WHERE id=?", (legacy["org_id"],))
    check("старый класс в личном кабинете владельца",
          legacy_org["is_personal"] == 1 and legacy_org["owner_id"] == outsider["id"])

    # --- лимиты и служебное
    check("опции ролей без владельца", all(r["key"] != "owner" for r in orgs.options()["roles"]))
    check("статистика считает организации", orgs.stats()["organizations"] >= 2)

    print()
    if FAILS:
        print(f"✗ Провалено проверок: {len(FAILS)}")
        for f in FAILS:
            print("  -", f)
        sys.exit(1)
    print("✓ Организации репетиторов работают: роли, команда, классы и изоляция")


if __name__ == "__main__":
    main()
