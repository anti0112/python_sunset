"""Карьерные треки: наполнение, прогресс и следующий шаг."""
import json
from datetime import date

import db
from tracks_content import TRACKS


def seed():
    """Идемпотентно наполняет треки из content/tracks.py."""
    for i, t in enumerate(TRACKS):
        db.ex("""INSERT INTO tracks(slug,title,icon,goal,description,level,hours,order_idx,published)
                 VALUES(?,?,?,?,?,?,?,?,1)
                 ON CONFLICT(slug) DO UPDATE SET title=?,icon=?,goal=?,description=?,level=?,hours=?,order_idx=?""",
              (t["slug"], t["title"], t["icon"], t["goal"], t["description"], t["level"],
               int(t.get("hours") or 0), i,
               t["title"], t["icon"], t["goal"], t["description"], t["level"],
               int(t.get("hours") or 0), i))
        row = db.one("SELECT id FROM tracks WHERE slug=?", (t["slug"],))
        if not row:
            continue
        db.ex("DELETE FROM track_items WHERE track_id=?", (row["id"],))
        for j, item in enumerate(t.get("items") or []):
            db.ex("""INSERT INTO track_items(track_id,kind,ref,title,note,order_idx)
                     VALUES(?,?,?,?,?,?)""",
                  (row["id"], item["kind"], str(item.get("ref") or ""),
                   item.get("title") or "", item.get("note") or "", j))


def _course_progress(user_id, title):
    course = db.one("SELECT * FROM courses WHERE title=? AND published=1", (title,))
    if not course:
        return {"pct": 0, "done": 0, "total": 0, "href": "courses.html", "exists": False}
    lessons = db.q("SELECT id FROM lessons WHERE course_id=? AND published=1", (course["id"],))
    ids = [l["id"] for l in lessons]
    done = 0
    if ids:
        marks = ",".join("?" * len(ids))
        done = db.one(f"""SELECT COUNT(*) c FROM progress
                          WHERE user_id=? AND completed=1 AND lesson_id IN ({marks})""",
                      (user_id, *ids))["c"]
    total = len(ids)
    return {"pct": round(done / total * 100) if total else 0, "done": done, "total": total,
            "href": f"course.html?id={course['id']}", "exists": True}


def _practice_progress(user_id, number):
    try:
        n = int(number)
    except (TypeError, ValueError):
        n = 0
    row = db.one("""SELECT COUNT(*) c FROM exam_attempts
                    WHERE user_id=? AND ege=? AND correct=1""", (user_id, n))
    done = 1 if row and row["c"] else 0
    return {"pct": 100 if done else 0, "done": done, "total": 1,
            "href": f"practice.html?number={n}", "exists": True}


def _project_progress(user_id, slug):
    p = db.one("SELECT * FROM projects WHERE slug=? AND published=1", (slug,))
    if not p:
        return {"pct": 0, "done": 0, "total": 1, "href": "projects.html", "exists": False}
    sub = db.one("""SELECT status FROM project_submissions
                    WHERE user_id=? AND project_id=? ORDER BY id DESC LIMIT 1""", (user_id, p["id"]))
    done = 1 if sub and sub["status"] == "accepted" else 0
    pct = 100 if done else (60 if sub and sub["status"] == "review" else 0)
    return {"pct": pct, "done": done, "total": 1,
            "href": f"projects.html?project={slug}", "exists": True}


def _diagnostic_progress(user_id):
    row = db.one("SELECT COUNT(*) c FROM exam_attempts WHERE user_id=?", (user_id,))
    c = int(row["c"] if row else 0)
    done = 1 if c >= 10 else 0
    return {"pct": min(100, round(c / 10 * 100)), "done": done, "total": 1,
            "href": "practice.html?mode=adaptive", "exists": True}


def _review_progress(user_id):
    total = db.one("SELECT COUNT(*) c FROM review_items WHERE user_id=?", (user_id,))["c"]
    learned = db.one("SELECT COUNT(*) c FROM review_items WHERE user_id=? AND reps>=2", (user_id,))["c"]
    due = db.one("SELECT COUNT(*) c FROM review_items WHERE user_id=? AND due_at<=?", (user_id, date.today().isoformat()))["c"]
    pct = 100 if total and not due and learned else (round(learned / total * 100) if total else 0)
    return {"pct": pct, "done": 1 if total and not due else 0, "total": 1,
            "href": "errors.html", "exists": True}


def item_progress(user_id, item):
    kind, ref = item["kind"], item["ref"]
    if kind == "course":
        return _course_progress(user_id, ref)
    if kind == "practice":
        return _practice_progress(user_id, ref)
    if kind == "project":
        return _project_progress(user_id, ref)
    if kind == "diagnostic":
        return _diagnostic_progress(user_id)
    if kind == "review":
        return _review_progress(user_id)
    return {"pct": 0, "done": 0, "total": 0, "href": "#", "exists": False}


def track_payload(row, user_id=None):
    items = db.q("SELECT * FROM track_items WHERE track_id=? ORDER BY order_idx, id", (row["id"],))
    out_items = []
    done = 0
    pct_sum = 0
    for it in items:
        pr = item_progress(user_id, it) if user_id else {"pct": 0, "done": 0, "total": 0, "href": "#", "exists": True}
        done += pr["done"]
        pct_sum += pr["pct"]
        title = it["title"]
        if not title:
            if it["kind"] == "course":
                c = db.one("SELECT title FROM courses WHERE title=?", (it["ref"],))
                title = c["title"] if c else it["ref"]
            elif it["kind"] == "project":
                p = db.one("SELECT title FROM projects WHERE slug=?", (it["ref"],))
                title = p["title"] if p else it["ref"]
            elif it["kind"] == "practice":
                title = f"Практика №{it['ref']}"
            else:
                title = {"diagnostic": "Диагностика", "review": "Тетрадь ошибок"}.get(it["kind"], it["ref"])
        out_items.append({
            "id": it["id"], "kind": it["kind"], "ref": it["ref"],
            "title": title, "note": it["note"], "progress": pr,
        })
    total = len(out_items)
    pct = round(pct_sum / total) if total else 0
    enrolled = None
    if user_id:
        e = db.one("SELECT * FROM track_enrollments WHERE user_id=? AND track_id=?", (user_id, row["id"]))
        enrolled = dict(e) if e else None
    next_item = next((x for x in out_items if not x["progress"]["done"]), None)
    return {
        "id": row["id"], "slug": row["slug"], "title": row["title"], "icon": row["icon"],
        "goal": row["goal"], "description": row["description"], "level": row["level"],
        "hours": row["hours"], "items": out_items, "total": total, "done": done,
        "pct": pct, "enrolled": enrolled, "next": next_item,
    }


def list_tracks(user_id=None):
    rows = db.q("SELECT * FROM tracks WHERE published=1 ORDER BY order_idx, id")
    return [track_payload(r, user_id) for r in rows]


def get_track(slug, user_id=None):
    row = db.one("SELECT * FROM tracks WHERE slug=? AND published=1", (slug,))
    return track_payload(row, user_id) if row else None


def enroll(user_id, slug, deadline=None):
    row = db.one("SELECT * FROM tracks WHERE slug=? AND published=1", (slug,))
    if not row:
        return None, "Трек не найден"
    db.ex("""INSERT INTO track_enrollments(user_id, track_id, deadline, created_at)
             VALUES(?,?,?,?)
             ON CONFLICT(user_id, track_id) DO UPDATE SET deadline=excluded.deadline""",
          (user_id, row["id"], deadline, db.now()))
    return track_payload(row, user_id), None
