"""Кабинет учителя: сводка по классам, ученикам, темам и проверкам."""
from collections import OrderedDict
from datetime import date, timedelta

from django.db.models import Count, Q

from classrooms.models import Classroom, HomeworkSubmission
from classrooms.services import SUBJECTS, _class_stats, _managed_class_ids
from core.utils import now_iso
from exams.models import ExamAttempt
from exams.services import catalog as exam_catalog

WEAK_PCT = 60
WEAK_ATTEMPTS = 3


def _empty():
    return {
        "canTeach": False,
        "classes": [], "students": [], "topics": [], "review": [],
        "stats": {
            "classes": 0, "students": 0, "assignments": 0, "avgPct": 0,
            "done": 0, "total": 0, "overdue": 0, "toReview": 0,
            "weakTopics": 0, "active7": 0,
        },
        "generatedAt": now_iso(),
    }


def _number_meta():
    """Номер ЕГЭ → название и тема из банка заданий."""
    out = {}
    for row in exam_catalog().get("numbers", []):
        try:
            out[int(row.get("ege") or 0)] = row
        except (TypeError, ValueError):
            continue
    return out


def overview(user):
    """Сводка учителя по всем классам, где он может управлять."""
    class_ids = _managed_class_ids(user)
    if not class_ids:
        return _empty()
    rows = list(
        Classroom.objects.filter(id__in=class_ids, archived=False)
        .select_related("org", "owner")
        .order_by("name", "id")
    )
    if not rows:
        return _empty()

    classes = []
    students = OrderedDict()
    assignment_total = done_total = pair_total = overdue_total = 0
    for row in rows:
        stats = _class_stats(row)
        classes.append({
            "id": row.id, "name": row.name, "subject": row.subject,
            "subjectLabel": SUBJECTS.get(row.subject, SUBJECTS.get("python", row.subject)),
            "members": len(stats["members"]),
            "assignments": len(stats["assignments"]),
            "avgPct": stats["avgPct"], "done": stats["done"],
            "total": stats["total"], "overdue": stats["overdue"],
        })
        assignment_total += len(stats["assignments"])
        pair_total += stats["total"]
        done_total += stats["done"]
        overdue_total += stats["overdue"]
        for member in stats["members"]:
            item = students.get(member["id"])
            if not item:
                item = {
                    "id": member["id"], "nick": member["nick"],
                    "avatar": member["avatar"], "level": member["level"],
                    "xp": member["xp"], "lastActive": member["lastActive"] or "",
                    "classes": [], "classIds": [], "done": 0, "total": 0,
                    "overdue": 0, "pct": 0, "pctSum": 0, "pctCount": 0,
                    "attempts": 0, "correct": 0,
                }
                students[member["id"]] = item
            item["classes"].append(row.name)
            item["classIds"].append(row.id)
            item["done"] += member["done"]
            item["total"] += member["total"]
            item["overdue"] += member["overdue"]
            item["pctSum"] += member["pct"]
            item["pctCount"] += 1

    for item in students.values():
        item["pct"] = round(item["pctSum"] / item["pctCount"]) if item["pctCount"] else 0
        item.pop("pctSum", None)
        item.pop("pctCount", None)

    ids = list(students)
    attempt_map = {
        row["user_id"]: row
        for row in (
            ExamAttempt.objects.filter(user_id__in=ids)
            .values("user_id")
            .annotate(
                attempts=Count("id"),
                correct=Count("id", filter=Q(correct=True)),
            )
        )
    }
    for uid, item in students.items():
        attempt = attempt_map.get(uid) or {}
        item["attempts"] = attempt.get("attempts") or 0
        item["correct"] = attempt.get("correct") or 0

    meta = _number_meta()
    topics = []
    for row in (
        ExamAttempt.objects.filter(user_id__in=ids, ege__gt=0)
        .values("ege")
        .annotate(
            attempts=Count("id"),
            correct=Count("id", filter=Q(correct=True)),
            students=Count("user_id", distinct=True),
        )
        .order_by("ege")
    ):
        attempts = row["attempts"] or 0
        correct = row["correct"] or 0
        info = meta.get(int(row["ege"])) or {}
        topics.append({
            "ege": row["ege"],
            "title": info.get("title") or f"Задание №{row['ege']}",
            "topic": info.get("topic") or "",
            "attempts": attempts, "correct": correct,
            "students": row["students"] or 0,
            "pct": round(correct / attempts * 100) if attempts else 0,
        })
    topics.sort(key=lambda t: (t["pct"], -t["attempts"], t["ege"]))

    review = []
    for sub in (
        HomeworkSubmission.objects
        .filter(homework__classroom_id__in=[r.id for r in rows], status="submitted")
        .select_related("user", "homework", "homework__classroom")
        .order_by("created_at", "id")
    ):
        homework = sub.homework
        review.append({
            "id": sub.id, "homeworkId": homework.id,
            "homeworkTitle": homework.title,
            "classroomId": homework.classroom_id,
            "classroomName": homework.classroom.name,
            "maxScore": homework.max_score, "dueAt": homework.due_at or "",
            "user": {
                "id": sub.user_id, "nick": sub.user.nick,
                "avatar": sub.user.avatar,
            },
            "body": sub.body, "link": sub.link,
            "createdAt": sub.created_at, "updatedAt": sub.updated_at,
            "url": (
                f"/homework/?class={homework.classroom_id}"
                f"&hw={homework.id}&sub={sub.id}"
            ),
        })

    week_ago = (date.today() - timedelta(days=7)).isoformat()
    active7 = sum(
        1 for s in students.values()
        if (s["lastActive"] or "")[:10] >= week_ago
    )
    weak = sum(
        1 for t in topics
        if t["pct"] < WEAK_PCT and t["attempts"] >= WEAK_ATTEMPTS
    )
    avg_pct = (
        round(sum(s["pct"] for s in students.values()) / len(students))
        if students else 0
    )
    return {
        "canTeach": True,
        "classes": classes,
        "students": sorted(students.values(), key=lambda x: x["nick"].lower()),
        "topics": topics,
        "review": review,
        "stats": {
            "classes": len(classes), "students": len(students),
            "assignments": assignment_total,
            "avgPct": avg_pct,
            "done": done_total, "total": pair_total,
            "overdue": overdue_total, "toReview": len(review),
            "weakTopics": weak, "active7": active7,
        },
        "generatedAt": now_iso(),
    }


def csv_report(user, kind="students"):
    """CSV-отчёт по ученикам или темам: (имя файла, строки)."""
    data = overview(user)
    stamp = date.today().isoformat()
    if kind == "topics":
        rows = [["Номер", "Задание", "Тема", "Попыток", "Верно", "Успех, %", "Учеников"]]
        for topic in data["topics"]:
            rows.append([
                topic["ege"], topic["title"], topic["topic"], topic["attempts"],
                topic["correct"], topic["pct"], topic["students"],
            ])
        return f"python-quest-topics-{stamp}.csv", rows
    rows = [[
        "Ученик", "Классы", "Уровень", "XP", "Прогресс, %", "Сдано",
        "Всего", "Просрочено", "Заданий в тренажёре", "Верно",
        "Последняя активность",
    ]]
    for item in sorted(data["students"], key=lambda x: x["nick"].lower()):
        rows.append([
            item["nick"], ", ".join(item["classes"]), item["level"], item["xp"],
            item["pct"], item["done"], item["total"], item["overdue"],
            item["attempts"], item["correct"], (item["lastActive"] or "")[:10],
        ])
    return f"python-quest-students-{stamp}.csv", rows
