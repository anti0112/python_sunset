"""Карьерные треки и проекты."""
from django.db.models import Count
from django.urls import reverse
from django.utils import timezone

from analytics.models import ReviewItem
from career.models import Project, ProjectSubmission, Track, TrackEnrollment
from core import runner
from exams.models import ExamAttempt
from learning.access import visible_courses
from learning.models import Course, Progress
from learning.models import Lesson

KIND_LABEL = {
    "course": "Курс", "practice": "Практика", "project": "Проект",
    "diagnostic": "Диагностика", "review": "Повторение",
}


# ---------------------------------------------------------------- треки
def _course_progress(user, title):
    course = visible_courses(user).filter(title=title, published=True).first()
    if course is None:
        return {"pct": 0, "done": 0, "total": 0, "href": reverse("courses"), "exists": False}
    lessons = list(course.lessons.filter(published=True))
    if user and user.is_authenticated and lessons:
        done = Progress.objects.filter(
            user=user, lesson__in=lessons, completed=True
        ).count()
    else:
        done = 0
    total = len(lessons)
    return {
        "pct": round(done / total * 100) if total else 0, "done": done, "total": total,
        "href": reverse("course", args=[course.id]), "exists": True,
    }


def _practice_progress(user, number):
    try:
        number = int(number)
    except (TypeError, ValueError):
        number = 0
    done = 0
    if user and user.is_authenticated:
        done = 1 if ExamAttempt.objects.filter(user=user, ege=number, correct=True).exists() else 0
    return {
        "pct": 100 if done else 0, "done": done, "total": 1,
        "href": f"{reverse('practice')}?number={number}", "exists": True,
    }


def _project_progress(user, slug):
    project = Project.objects.filter(slug=slug, published=True).first()
    if project is None:
        return {"pct": 0, "done": 0, "total": 1, "href": reverse("projects"), "exists": False}
    submission = None
    if user and user.is_authenticated:
        submission = ProjectSubmission.objects.filter(user=user, project=project).first()
    done = 1 if submission and submission.status == "accepted" else 0
    pct = 100 if done else (60 if submission and submission.status == "review" else 0)
    return {
        "pct": pct, "done": done, "total": 1,
        "href": f"{reverse('projects')}?project={slug}", "exists": True,
    }


def _diagnostic_progress(user):
    attempts = 0
    if user and user.is_authenticated:
        attempts = ExamAttempt.objects.filter(user=user).count()
    return {
        "pct": min(100, round(attempts / 10 * 100)), "done": 1 if attempts >= 10 else 0,
        "total": 1, "href": f"{reverse('practice')}", "exists": True,
    }


def _review_progress(user):
    if not user or not user.is_authenticated:
        return {"pct": 0, "done": 0, "total": 1, "href": reverse("errors"), "exists": True}
    today = timezone.localdate().isoformat()
    qs = ReviewItem.objects.filter(user=user)
    total = qs.count()
    learned = qs.filter(reps__gte=2).count()
    due = qs.filter(due_at__lte=today).count()
    pct = 100 if total and not due and learned else (round(learned / total * 100) if total else 0)
    return {
        "pct": pct, "done": 1 if total and not due else 0, "total": 1,
        "href": reverse("errors"), "exists": True,
    }


def item_progress(user, item):
    if item.kind == "course":
        return _course_progress(user, item.ref)
    if item.kind == "practice":
        return _practice_progress(user, item.ref)
    if item.kind == "project":
        return _project_progress(user, item.ref)
    if item.kind == "diagnostic":
        return _diagnostic_progress(user)
    if item.kind == "review":
        return _review_progress(user)
    return {"pct": 0, "done": 0, "total": 0, "href": "#", "exists": False}


def item_title(item):
    if item.title:
        return item.title
    if item.kind == "course":
        course = Course.objects.filter(title=item.ref).first()
        return course.title if course else item.ref
    if item.kind == "project":
        project = Project.objects.filter(slug=item.ref).first()
        return project.title if project else item.ref
    if item.kind == "practice":
        return f"Практика №{item.ref}"
    return {"diagnostic": "Диагностика", "review": "Тетрадь ошибок"}.get(item.kind, item.ref)


def track_payload(track, user=None):
    items = []
    done = 0
    pct_sum = 0
    for item in track.items.all():
        progress = (
            item_progress(user, item) if user and user.is_authenticated
            else {"pct": 0, "done": 0, "total": 0, "href": "#", "exists": True}
        )
        done += progress["done"]
        pct_sum += progress["pct"]
        items.append({
            "item": item, "title": item_title(item), "kind_label": KIND_LABEL.get(item.kind, item.kind),
            "progress": progress,
        })
    total = len(items)
    enrolled = None
    if user and user.is_authenticated:
        enrolled = TrackEnrollment.objects.filter(user=user, track=track).first()
    return {
        "track": track, "items": items, "total": total, "done": done,
        "pct": round(pct_sum / total) if total else 0, "enrolled": enrolled,
        "next": next((x for x in items if not x["progress"]["done"]), None),
    }


def list_tracks(user=None):
    return [track_payload(t, user) for t in Track.objects.filter(published=True)]


def get_track(slug, user=None):
    track = Track.objects.filter(slug=slug, published=True).first()
    return track_payload(track, user) if track else None


def enroll(user, slug, deadline=None):
    track = Track.objects.filter(slug=slug, published=True).first()
    if track is None:
        raise ValueError("Трек не найден")
    row, _ = TrackEnrollment.objects.get_or_create(
        user=user, track=track,
        defaults={"created_at": timezone.now().isoformat(timespec="seconds")},
    )
    row.deadline = deadline or None
    row.save(update_fields=["deadline"])
    return track_payload(track, user)


# ---------------------------------------------------------------- проекты
def project_payload(project, user=None):
    submission = None
    if user and user.is_authenticated:
        row = ProjectSubmission.objects.filter(user=user, project=project).first()
        if row:
            submission = {
                "id": row.id, "status": row.status, "score": row.score,
                "feedback": row.feedback, "repo_url": row.repo_url,
                "code": row.code,
                "checks": row.checks or [], "created_at": row.created_at,
                "updated_at": row.updated_at,
            }
    return {
        "project": project, "tests_count": len(project.tests or []),
        "submission": submission,
        "accepted": bool(submission and submission["status"] == "accepted"),
        "reward": {"xp": project.reward_xp, "gold": project.reward_gold},
    }


def list_projects(user=None):
    return [project_payload(p, user) for p in Project.objects.filter(published=True)]


def get_project(slug, user=None):
    project = Project.objects.filter(slug=slug, published=True).first()
    return project_payload(project, user) if project else None


def submit_project(user, slug, code, repo_url=""):
    project = Project.objects.filter(slug=slug, published=True).first()
    if project is None:
        raise ValueError("Проект не найден")
    code = str(code or "")
    if len(code.strip()) < 20:
        raise ValueError("Код слишком короткий — добавь решение")
    if len(code) > 30000:
        raise ValueError("Код слишком длинный (максимум 30 000 символов)")
    result = runner.run_safe(code, tests=project.tests or [])
    checks = [
        {"name": t.get("name"), "ok": bool(t.get("ok")), "message": t.get("message") or ""}
        for t in (result.get("tests") or [])
    ]
    passed = bool(result.get("success"))
    status = "accepted" if passed else "failed"
    score = 100 if passed else 0
    feedback = ""
    if not passed:
        bad = [c for c in checks if not c["ok"]]
        if result.get("error"):
            feedback = f"<b>Ошибка запуска:</b> {result['error']}"
        elif bad:
            feedback = "<b>Что не прошло:</b><br>" + "<br>".join(
                f"• {c['name']}: {c['message']}" for c in bad[:6]
            )
        else:
            feedback = "<b>Тесты не пройдены.</b> Проверь условие и крайние случаи."
    now = timezone.now().isoformat(timespec="seconds")
    submission = ProjectSubmission.objects.create(
        user=user, project=project, code=code[:30000], repo_url=str(repo_url or "")[:300],
        status=status, score=score, feedback=feedback, checks=checks,
        created_at=now, updated_at=now,
    )
    from accounts.services import bump, check_achievements, grant

    rewards, unlocked = {"xp": 0, "gold": 0}, []
    if passed:
        first = not ProjectSubmission.objects.filter(
            user=user, project=project, status="accepted"
        ).exclude(id=submission.id).exists()
        if first:
            rewards = grant(user, xp=project.reward_xp, gold=project.reward_gold, tasks=1)
            bump(user, "projects", 1)
            unlocked = check_achievements(user)
    return {
        "passed": passed, "status": status, "score": score, "feedback": feedback,
        "checks": checks, "rewards": rewards, "unlocked": unlocked,
        "submission": submission,
    }


def my_submissions(user):
    rows = ProjectSubmission.objects.filter(user=user).select_related("project")[:50]
    return [{
        "submission": row, "project": row.project,
        "checks": row.checks or [],
    } for row in rows]


def portfolio(user):
    projects = Project.objects.filter(
        projectsubmission__user=user, projectsubmission__status="accepted"
    ).distinct()
    return list(projects)


def admin_submissions(status=None):
    rows = ProjectSubmission.objects.select_related("project", "user").order_by("-id")
    if status:
        rows = rows.filter(status=status)
    return [{
        "id": row.id, "title": row.project.title, "icon": row.project.icon,
        "slug": row.project.slug, "nick": row.user.nick, "avatar": row.user.avatar,
        "status": row.status, "score": row.score, "repoUrl": row.repo_url,
        "code": row.code, "feedback": row.feedback, "checks": row.checks or [],
        "createdAt": row.created_at,
    } for row in rows[:100]]


def review_submission(sub_id, status, score=None, feedback=""):
    row = ProjectSubmission.objects.filter(id=sub_id).first()
    if row is None:
        return None, "Работа не найдена"
    if status not in ("accepted", "review", "failed"):
        return None, "Неизвестный статус"
    score = int(score if score is not None else (100 if status == "accepted" else 0))
    row.status = status
    row.score = max(0, min(100, score))
    row.feedback = feedback or ""
    row.updated_at = timezone.now().isoformat(timespec="seconds")
    row.save(update_fields=["status", "score", "feedback", "updated_at"])
    return {"ok": True}, None
