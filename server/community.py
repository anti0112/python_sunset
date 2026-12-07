"""Сообщество: комментарии, голоса, уведомления и жалобы."""
import re
from datetime import datetime, timedelta

import db

MAX_BODY = 2000
MIN_BODY = 3
RATE_LIMIT = 6          # не больше 6 комментариев
RATE_WINDOW_MIN = 10    # за 10 минут


def _clean(text):
    s = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    s = re.sub(r"\n{4,}", "\n\n\n", s)
    return s.strip()[:MAX_BODY]


def notify(user_id, kind, title, body="", link=""):
    if not user_id:
        return
    db.ex("""INSERT INTO notifications(user_id, kind, title, body, link, read, created_at)
             VALUES(?,?,?,?,?,0,?)""",
          (user_id, kind, str(title)[:160], str(body)[:500], str(link)[:300], db.now()))


def notify_admins(kind, title, body="", link=""):
    for r in db.q("SELECT id FROM users WHERE is_admin=1"):
        notify(r["id"], kind, title, body, link)


def _author(row):
    return {"id": row["user_id"], "nick": row["nick"], "avatar": row["avatar"],
            "level": db.level_info(row["xp"])["level"]}


def comments(user_id, target_kind, target_id):
    rows = db.q("""SELECT c.*, u.nick, u.avatar, u.xp FROM comments c
                   JOIN users u ON u.id=c.user_id
                   WHERE c.target_kind=? AND c.target_id=? AND c.hidden=0
                   ORDER BY c.created_at, c.id""", (target_kind, str(target_id)))
    votes = {}
    if user_id:
        for v in db.q("""SELECT v.comment_id, v.value FROM comment_votes v
                         JOIN comments c ON c.id=v.comment_id
                         WHERE v.user_id=? AND c.target_kind=? AND c.target_id=?""",
                      (user_id, target_kind, str(target_id))):
            votes[v["comment_id"]] = v["value"]
    out, by_parent = [], {}
    for r in rows:
        item = {"id": r["id"], "body": r["body"], "createdAt": r["created_at"],
                "parentId": r["parent_id"], "score": r["score"], "myVote": votes.get(r["id"], 0),
                "author": _author(r), "mine": bool(user_id and r["user_id"] == user_id),
                "replies": []}
        if r["parent_id"]:
            by_parent.setdefault(r["parent_id"], []).append(item)
        else:
            out.append(item)
    for item in out:
        item["replies"] = by_parent.get(item["id"], [])
    # Ответы на ответы показываем в корне, чтобы не строить бесконечное дерево.
    for pid, items in by_parent.items():
        if not any(x["id"] == pid for x in out):
            out.extend(items)
    return out


def add_comment(user_id, target_kind, target_id, body, parent_id=None):
    body = _clean(body)
    if len(body) < MIN_BODY:
        return None, "Комментарий слишком короткий"
    since = (datetime.utcnow() - timedelta(minutes=RATE_WINDOW_MIN)).isoformat(timespec="seconds")
    recent = db.one("""SELECT COUNT(*) c FROM comments WHERE user_id=? AND created_at>=?""",
                    (user_id, since))["c"]
    if recent >= RATE_LIMIT:
        return None, f"Слишком много комментариев. Подожди {RATE_WINDOW_MIN} минут."
    parent = None
    if parent_id:
        parent = db.one("SELECT * FROM comments WHERE id=?", (int(parent_id),))
        if not parent or parent["hidden"] or parent["target_kind"] != target_kind \
                or str(parent["target_id"]) != str(target_id):
            return None, "Комментарий, на который ты отвечаешь, не найден"
    cur = db.ex("""INSERT INTO comments(user_id, target_kind, target_id, parent_id, body, created_at)
                   VALUES(?,?,?,?,?,?)""",
                (user_id, target_kind, str(target_id), int(parent_id) if parent_id else None,
                 body, db.now()))
    link = {"lesson": "lesson.html?id=", "project": "projects.html?project="}.get(target_kind, "")
    if parent and parent["user_id"] != user_id:
        notify(parent["user_id"], "reply", "Ответ на твой комментарий", body[:180], link + str(target_id))
    return {"id": cur.lastrowid, "body": body}, None


def vote(user_id, comment_id, value):
    try:
        v = 1 if int(value) >= 0 else -1
    except (TypeError, ValueError):
        v = 1
    c = db.one("SELECT * FROM comments WHERE id=? AND hidden=0", (comment_id,))
    if not c:
        return None, "Комментарий не найден"
    if c["user_id"] == user_id:
        return None, "Нельзя голосовать за свой комментарий"
    db.ex("""INSERT INTO comment_votes(comment_id, user_id, value) VALUES(?,?,?)
             ON CONFLICT(comment_id, user_id) DO UPDATE SET value=excluded.value""",
          (comment_id, user_id, v))
    score = db.one("SELECT COALESCE(SUM(value),0) s FROM comment_votes WHERE comment_id=?",
                   (comment_id,))["s"]
    db.ex("UPDATE comments SET score=? WHERE id=?", (int(score), comment_id))
    return {"score": int(score), "myVote": v}, None


def report(user_id, target_kind, target_id, reason=""):
    reason = _clean(reason)[:500]
    db.ex("""INSERT INTO reports(user_id, target_kind, target_id, reason, status, created_at)
             VALUES(?,?,?,?,'open',?)""",
          (user_id, target_kind, str(target_id), reason, db.now()))
    notify_admins("report", "Новая жалоба", reason or "Без пояснения",
                  {"lesson": "lesson.html?id=", "comment": ""}.get(target_kind, "") + str(target_id))
    return {"ok": True}, None


def notifications(user_id, limit=30):
    rows = db.q("""SELECT * FROM notifications WHERE user_id=?
                   ORDER BY id DESC LIMIT ?""", (user_id, max(1, min(int(limit or 30), 100))))
    unread = db.one("SELECT COUNT(*) c FROM notifications WHERE user_id=? AND read=0", (user_id,))["c"]
    return {"notifications": [dict(r) for r in rows], "unread": int(unread)}


def mark_read(user_id, ids=None):
    if ids:
        marks = ",".join("?" * len(ids))
        db.ex(f"UPDATE notifications SET read=1 WHERE user_id=? AND id IN ({marks})",
              (user_id, *[int(i) for i in ids]))
    else:
        db.ex("UPDATE notifications SET read=1 WHERE user_id=?", (user_id,))
    return {"ok": True}


def admin_reports():
    rows = db.q("""SELECT r.*, u.nick, u.avatar FROM reports r
                   JOIN users u ON u.id=r.user_id ORDER BY r.id DESC LIMIT 100""")
    return [dict(r) for r in rows]


def moderate(report_id, action):
    r = db.one("SELECT * FROM reports WHERE id=?", (report_id,))
    if not r:
        return None, "Жалоба не найдена"
    if action == "hide":
        if r["target_kind"] == "comment":
            db.ex("UPDATE comments SET hidden=1 WHERE id=?", (int(r["target_id"]),))
        db.ex("UPDATE reports SET status='hidden' WHERE id=?", (report_id,))
    elif action == "delete":
        if r["target_kind"] == "comment":
            db.ex("DELETE FROM comment_votes WHERE comment_id=?", (int(r["target_id"]),))
            db.ex("DELETE FROM comments WHERE id=?", (int(r["target_id"]),))
        db.ex("UPDATE reports SET status='deleted' WHERE id=?", (report_id,))
    elif action == "dismiss":
        db.ex("UPDATE reports SET status='dismissed' WHERE id=?", (report_id,))
    else:
        return None, "Неизвестное действие"
    return {"ok": True}, None
