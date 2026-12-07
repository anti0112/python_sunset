"""Проверка аналитики, повторения, треков, проектов и сообщества.

Запуск: python tests/check_review.py
Использует временную базу, основная data/quest.db не меняется.
"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))
sys.path.insert(0, os.path.join(ROOT, "content"))

TMP = tempfile.mkdtemp(prefix="pq_review_")
os.environ["PQ_DB"] = os.path.join(TMP, "test.db")

import analytics   # noqa: E402
import auth        # noqa: E402
import community   # noqa: E402
import db          # noqa: E402
import projects    # noqa: E402
import seed        # noqa: E402
import tracks      # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

FAILS = []


def check(name, cond, extra=""):
    print(("  OK   " if cond else "  FAIL ") + name + ("" if cond else f"  {extra}"))
    if not cond:
        FAILS.append(name)


def make_task(ege=5, topic="Системы счисления"):
    return {
        "ege": ege, "topic": topic, "source": "generated", "task_id": "",
        "prompt": f"<p>Сколько единиц в двоичной записи числа {ege * 7}?</p>",
        "answer": "3", "explanation": "Переведи число и посчитай единицы.",
        "answer_kind": "int", "title": f"Задание №{ege}", "difficulty": "easy",
        "checks": ["Проверка"], "attempts": 1,
    }


def main():
    db.init()
    u = auth.create_user("reviewer", "test1234")
    uid = db.one("SELECT id FROM users WHERE nick='reviewer'")["id"]
    check("пользователь создан", bool(uid), uid)

    task = make_task()
    analytics.record_exam_attempt(uid, task, False, "2", 12)
    stats = analytics.review_stats(uid)
    check("ошибка попала в очередь", stats["total"] == 1 and stats["due"] == 1, stats)
    queue = analytics.review_items(uid, 10)
    check("очередь отдаёт задание", len(queue) == 1 and queue[0]["task"]["prompt"], queue)
    check("снимок задания сохранён", queue[0]["task"].get("answer") == "3", queue[0]["task"])
    errs = analytics.ege_errors(uid, 10)
    check("тетрадь ошибок показывает задание", len(errs) == 1 and errs[0]["ege"] == 5, errs)
    ov = analytics.overview(uid)
    check("точность считается", ov["attempts"] == 1 and ov["correct"] == 0, ov)
    check("слабый номер найден", any(w["ege"] == 5 for w in ov["weakNumbers"]), ov["weakNumbers"])

    weights = dict(analytics.adaptive_weights(uid, [5, 6, 7]))
    check("адаптив усиливает слабый номер", weights.get(5, 0) > weights.get(6, 0), weights)
    picked = analytics.pick_adaptive_numbers(uid, 3, [5, 6, 7])
    check("адаптив выбирает без повторов", len(picked) == 3 and len(set(picked)) == 3, picked)

    analytics.record_exam_attempt(uid, task, True, "3", 8)
    row = db.one("SELECT * FROM review_items WHERE user_id=? AND item_key=?", (uid, analytics.task_key(task)))
    check("верный ответ назначил повтор", int(row["reps"]) == 1 and int(row["interval_days"]) == 1, dict(row))
    check("сегодня повторять не нужно", analytics.review_stats(uid)["due"] == 0, analytics.review_stats(uid))

    analytics.record_exam_attempt(uid, task, True, "3", 6)
    row = db.one("SELECT * FROM review_items WHERE user_id=? AND item_key=?", (uid, analytics.task_key(task)))
    check("интервал растёт 1 → 3", int(row["interval_days"]) == 3, dict(row))

    analytics.record_exam_attempt(uid, task, False, "0", 9)
    row = db.one("SELECT * FROM review_items WHERE user_id=? AND item_key=?", (uid, analytics.task_key(task)))
    check("ошибка сбрасывает интервал", int(row["reps"]) == 0 and int(row["interval_days"]) == 1
          and int(row["lapses"]) == 2, dict(row))

    analytics.record_lesson_attempt(uid, 1, {"type": "quiz_choice"}, False, 5)
    sk = db.one("SELECT * FROM user_skills WHERE user_id=? AND skill='format:quiz_choice'", (uid,))
    check("навык урока записан", sk and int(sk["attempts"]) == 1, dict(sk) if sk else None)

    # --- треки и проекты из реального контента
    seed.run(force_content=True)
    trs = tracks.list_tracks(uid)
    check("треки загружены", len(trs) >= 3, len(trs))
    ege_track = next((t for t in trs if t["slug"] == "ege-info"), None)
    check("трек ЕГЭ собран", bool(ege_track) and ege_track["total"] >= 10, ege_track and ege_track["total"])
    pay, err = tracks.enroll(uid, "ege-info")
    check("запись на трек", not err and pay["enrolled"], err)
    pr = next((i for i in pay["items"] if i["kind"] == "practice" and i["ref"] == "5"), None)
    check("прогресс практики учитывает верный ответ", pr and pr["progress"]["done"] == 1,
          pr and pr["progress"])

    plist = projects.list_projects(uid)
    check("проекты загружены", len(plist) >= 3, len(plist))
    p = projects.get_project("cli-organizer", uid)
    check("проект открывается", bool(p) and p["starter"] and p["testsCount"] >= 5,
          p and p.get("testsCount"))
    res, err = projects.submit(uid, "cli-organizer", "def classify(f):\n    return 'other'\n")
    check("неудачная сдача показывает тесты", not err and res["status"] == "failed"
          and len(res["checks"]) >= 5, res if not err else err)
    good = (
        "CATEGORIES = {'images': {'.png','.jpg','.jpeg','.gif','.svg'},"
        "'docs': {'.txt','.pdf','.doc','.docx','.md'},'audio': {'.mp3','.wav','.ogg'},"
        "'video': {'.mp4','.mov','.avi'},'archives': {'.zip','.rar','.7z'}}\n"
        "def classify(filename):\n"
        "    if '.' not in filename: return 'other'\n"
        "    ext = '.' + filename.rsplit('.', 1)[1].lower()\n"
        "    for cat, exts in CATEGORIES.items():\n"
        "        if ext in exts: return cat\n"
        "    return 'other'\n"
        "def organize(files):\n"
        "    out = {}\n"
        "    for f in files:\n"
        "        out.setdefault(classify(f), []).append(f)\n"
        "    return {k: sorted(v) for k, v in out.items()}\n"
    )
    res, err = projects.submit(uid, "cli-organizer", good)
    check("удачная сдача принимает проект", not err and res["passed"] and res["status"] == "accepted",
          res if not err else err)
    check("проект попал в портфолио", any(x["slug"] == "cli-organizer" for x in projects.portfolio(uid)),
          projects.portfolio(uid))

    # --- сообщество
    c1, err = community.add_comment(uid, "lesson", "42", "Как работает этот цикл?")
    check("комментарий создан", not err and c1["id"], err)
    other = auth.create_user("helper", "test1234")
    ouid = db.one("SELECT id FROM users WHERE nick='helper'")["id"]
    c2, err = community.add_comment(ouid, "lesson", "42", "Проверь условие выхода.", c1["id"])
    check("ответ на комментарий", not err and c2["id"], err)
    vote, err = community.vote(ouid, c1["id"], 1)
    check("голос за комментарий", not err and vote["score"] == 1, vote)
    notes = community.notifications(uid)
    check("автор получил уведомление", notes["unread"] >= 1 and notes["notifications"], notes)
    tree = community.comments(uid, "lesson", "42")
    check("дерево комментариев", tree and tree[0]["replies"] and tree[0]["replies"][0]["body"],
          tree)
    rep, err = community.report(ouid, "comment", c1["id"], "спам")
    check("жалоба создана", not err and rep["ok"], err)
    report_row = db.one("SELECT * FROM reports ORDER BY id DESC LIMIT 1")
    mod, err = community.moderate(report_row["id"], "dismiss")
    check("жалоба отклонена модератором", not err and mod["ok"], err)
    check("статус жалобы обновлён",
          db.one("SELECT status FROM reports WHERE id=?", (report_row["id"],))["status"] == "dismissed")
    community.mark_read(uid)
    check("уведомления помечены прочитанными", community.notifications(uid)["unread"] == 0)

    print()
    if FAILS:
        print(f"Провалено: {len(FAILS)} — {FAILS}")
        return 1
    print("✓ Аналитика, повторение, треки, проекты и сообщество работают")
    return 0


if __name__ == "__main__":
    sys.exit(main())
