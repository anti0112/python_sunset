"""Сообщество: комментарии, голоса, уведомления и жалобы."""
import re
from datetime import datetime, timedelta

from accounts.services import level_info
from community.models import Comment, CommentVote, Notification, Report
from core.utils import now_iso

MAX_BODY = 2000
MIN_BODY = 3
RATE_LIMIT = 6
RATE_WINDOW_MIN = 10


def _clean(text):
    s = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    s = re.sub(r"\n{4,}", "\n\n\n", s)
    return s.strip()[:MAX_BODY]


def target_link(kind, target_id):
    if kind == "lesson":
        return f"/lessons/{target_id}/"
    if kind == "project":
        return f"/projects/{target_id}/"
    if kind == "class":
        return f"/classes/?id={target_id}"
    if kind == "course":
        return f"/courses/{target_id}/"
    return "/"


def notify(user_id, kind, title, body="", link=""):
    if not user_id:
        return
    Notification.objects.create(
        user_id=user_id, kind=kind, title=str(title)[:160],
        body=str(body)[:500], link=str(link)[:300], read=False,
        created_at=now_iso(),
    )


def notify_admins(kind, title, body="", link=""):
    from django.contrib.auth import get_user_model

    for user_id in get_user_model().objects.filter(is_staff=True).values_list("id", flat=True):
        notify(user_id, kind, title, body, link)


def _author(row):
    return {
        "id": row.user_id, "nick": row.user.nick, "avatar": row.user.avatar,
        "level": level_info(row.user.xp)["level"],
    }


def comments(user_id, target_kind, target_id):
    rows = (
        Comment.objects.filter(target_kind=target_kind, target_id=str(target_id), hidden=False)
        .select_related("user").order_by("created_at", "id")
    )
    votes = {}
    if user_id:
        rows = list(rows)
        comment_ids = [row.id for row in rows]
        for vote in CommentVote.objects.filter(user_id=user_id, comment_id__in=comment_ids):
            votes[vote.comment_id] = vote.value
    out, by_parent = [], {}
    for row in rows:
        item = {
            "id": row.id, "body": row.body, "createdAt": row.created_at,
            "parentId": row.parent_id, "score": row.score,
            "myVote": votes.get(row.id, 0), "author": _author(row),
            "mine": bool(user_id and row.user_id == user_id), "replies": [],
        }
        if row.parent_id:
            by_parent.setdefault(row.parent_id, []).append(item)
        else:
            out.append(item)
    for item in out:
        item["replies"] = by_parent.get(item["id"], [])
    for parent_id, items in by_parent.items():
        if not any(x["id"] == parent_id for x in out):
            out.extend(items)
    return out


def add_comment(user_id, target_kind, target_id, body, parent_id=None):
    body = _clean(body)
    if len(body) < MIN_BODY:
        return None, "Комментарий слишком короткий"
    since = (datetime.utcnow() - timedelta(minutes=RATE_WINDOW_MIN)).isoformat(timespec="seconds")
    recent = Comment.objects.filter(user_id=user_id, created_at__gte=since).count()
    if recent >= RATE_LIMIT:
        return None, f"Слишком много комментариев. Подожди {RATE_WINDOW_MIN} минут."
    parent = None
    if parent_id:
        parent = Comment.objects.filter(id=int(parent_id)).first()
        if (
            not parent or parent.hidden or parent.target_kind != target_kind
            or str(parent.target_id) != str(target_id)
        ):
            return None, "Комментарий, на который ты отвечаешь, не найден"
    comment = Comment.objects.create(
        user_id=user_id, target_kind=target_kind, target_id=str(target_id),
        parent_id=int(parent_id) if parent_id else None, body=body,
        created_at=now_iso(),
    )
    if parent and parent.user_id != user_id:
        notify(parent.user_id, "reply", "Ответ на твой комментарий", body[:180],
               target_link(target_kind, target_id))
    return {"id": comment.id, "body": body}, None


def vote(user_id, comment_id, value):
    try:
        value = 1 if int(value) >= 0 else -1
    except (TypeError, ValueError):
        value = 1
    comment = Comment.objects.filter(id=comment_id, hidden=False).first()
    if not comment:
        return None, "Комментарий не найден"
    if comment.user_id == user_id:
        return None, "Нельзя голосовать за свой комментарий"
    CommentVote.objects.update_or_create(
        comment=comment, user_id=user_id, defaults={"value": value}
    )
    score = sum(CommentVote.objects.filter(comment=comment).values_list("value", flat=True))
    comment.score = int(score)
    comment.save(update_fields=["score"])
    return {"score": int(score), "myVote": value}, None


def report(user_id, target_kind, target_id, reason=""):
    reason = _clean(reason)[:500]
    Report.objects.create(
        user_id=user_id, target_kind=target_kind, target_id=str(target_id),
        reason=reason, status="open", created_at=now_iso(),
    )
    notify_admins("report", "Новая жалоба", reason or "Без пояснения",
                  target_link(target_kind, target_id))
    return {"ok": True}, None


def notifications(user_id, limit=30):
    limit = max(1, min(int(limit or 30), 100))
    rows = Notification.objects.filter(user=user_id)[:limit]
    unread = Notification.objects.filter(user=user_id, read=False).count()
    return {
        "notifications": [
            {"id": row.id, "kind": row.kind, "title": row.title, "body": row.body,
             "link": row.link, "read": row.read, "created_at": row.created_at}
            for row in rows
        ],
        "unread": unread,
    }


def mark_read(user_id, ids=None):
    qs = Notification.objects.filter(user=user_id)
    if ids:
        clean = []
        for item in ids:
            try:
                clean.append(int(item))
            except (TypeError, ValueError):
                pass
        qs = qs.filter(id__in=clean)
    qs.update(read=True)
    return {"ok": True}


def admin_reports():
    return [
        {"id": row.id, "user_id": row.user_id, "nick": row.user.nick,
         "avatar": row.user.avatar, "target_kind": row.target_kind,
         "target_id": row.target_id, "reason": row.reason, "status": row.status,
         "created_at": row.created_at}
        for row in Report.objects.select_related("user")[:100]
    ]


def moderate(report_id, action):
    row = Report.objects.filter(id=report_id).first()
    if not row:
        return None, "Жалоба не найдена"
    if action == "hide":
        if row.target_kind == "comment":
            Comment.objects.filter(id=int(row.target_id or 0)).update(hidden=True)
        row.status = "hidden"
    elif action == "delete":
        if row.target_kind == "comment":
            comment_id = int(row.target_id or 0)
            CommentVote.objects.filter(comment_id=comment_id).delete()
            Comment.objects.filter(id=comment_id).delete()
        row.status = "deleted"
    elif action == "dismiss":
        row.status = "dismissed"
    else:
        return None, "Неизвестное действие"
    row.save(update_fields=["status"])
    return {"ok": True}, None
