"""Переносит данные из старой SQLite-базы в Django-модели с сохранением id."""
import json
import sqlite3
from pathlib import Path

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import LegacySession, User
from analytics.models import Activity, ReviewItem
from career.models import Project, ProjectSubmission, Track, TrackEnrollment, TrackItem
from classrooms.models import Classroom, ClassroomAssignment, ClassroomMember
from community.models import Comment, CommentVote, Notification, Report
from core.models import AiCache, AiRequest
from exams.models import ExamAttempt
from gamification.models import (
    Achievement,
    Daily,
    Inventory,
    Product,
    Quest,
    Raid,
    RaidHit,
    Snippet,
    UserAchievement,
    UserQuest,
    UserSkill,
)
from learning.models import Attempt, Course, Lesson, Progress
from organizations.models import Organization, OrgMember


def jload(value, default):
    try:
        data = json.loads(value) if value else default
        return default if data is None else data
    except Exception:
        return default


def b(value):
    return bool(value)


class Command(BaseCommand):
    help = "Импортирует data/quest.db в Django-базу с сохранением id"

    def add_arguments(self, parser):
        parser.add_argument("--source", default=str(settings.BASE_DIR / "data" / "quest.db"))
        parser.add_argument(
            "--keep", action="store_true",
            help="Не очищать Django-таблицы перед импортом (по умолчанию очищаются)",
        )

    def handle(self, *args, **options):
        source = Path(options["source"])
        if not source.exists():
            raise CommandError(f"Старая база не найдена: {source}")

        con = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        specs = self.specs()
        self.ids = self.load_ids(con)

        if not options["keep"]:
            self.stdout.write("Очищаю Django-таблицы...")
            with transaction.atomic():
                for spec in reversed(specs):
                    spec["model"].objects.all().delete()

        total = 0
        with transaction.atomic():
            for spec in specs:
                table = spec["table"]
                try:
                    rows = con.execute(f'SELECT * FROM "{table}"').fetchall()
                except sqlite3.OperationalError:
                    self.stdout.write(self.style.WARNING(f"  пропуск {table}: нет таблицы"))
                    continue
                rows, skipped = self.filter_rows(table, rows)
                count = spec["import"](rows)
                total += count
                note = f" (пропущено {skipped})" if skipped else ""
                self.stdout.write(f"  {table}: {count}{note}")
        con.close()
        self.stdout.write(self.style.SUCCESS(f"Импортировано строк: {total}"))

    # ---------------------------------------------------------------- fk
    @staticmethod
    def load_ids(con):
        ids = {}
        for table, col in (
            ("users", "id"), ("courses", "id"), ("lessons", "id"), ("organizations", "id"),
            ("classrooms", "id"), ("tracks", "id"), ("projects", "id"), ("products", "id"),
            ("achievements", "code"), ("quests", "code"), ("comments", "id"),
        ):
            try:
                ids[table] = {r[0] for r in con.execute(f'SELECT "{col}" FROM "{table}"')}
            except sqlite3.OperationalError:
                ids[table] = set()
        return ids

    def fk_checks(self):
        return {
            "sessions": [("user_id", "users", False)],
            "organizations": [("owner_id", "users", False)],
            "org_members": [("org_id", "organizations", False), ("user_id", "users", False)],
            "courses": [("org_id", "organizations", True), ("owner_id", "users", True),
                        ("source_course_id", "courses", True)],
            "lessons": [("course_id", "courses", False)],
            "progress": [("user_id", "users", False), ("lesson_id", "lessons", False)],
            "attempts": [("user_id", "users", False), ("lesson_id", "lessons", False)],
            "activity": [("user_id", "users", False)],
            "inventory": [("user_id", "users", False), ("product_id", "products", False)],
            "user_achievements": [("user_id", "users", False), ("code", "achievements", False)],
            "user_quests": [("user_id", "users", False), ("code", "quests", False)],
            "dailies": [("user_id", "users", False)],
            "raid_hits": [("user_id", "users", False)],
            "snippets": [("user_id", "users", False)],
            "exam_attempts": [("user_id", "users", False)],
            "review_items": [("user_id", "users", False)],
            "user_skills": [("user_id", "users", False)],
            "ai_requests": [("user_id", "users", True)],
            "track_items": [("track_id", "tracks", False)],
            "track_enrollments": [("user_id", "users", False), ("track_id", "tracks", False)],
            "project_submissions": [("user_id", "users", False), ("project_id", "projects", False)],
            "comments": [("user_id", "users", False)],
            "comment_votes": [("comment_id", "comments", False), ("user_id", "users", False)],
            "notifications": [("user_id", "users", False)],
            "reports": [("user_id", "users", False)],
            "classrooms": [("org_id", "organizations", True), ("owner_id", "users", False)],
            "classroom_members": [("classroom_id", "classrooms", False), ("user_id", "users", False)],
            "classroom_assignments": [("classroom_id", "classrooms", False), ("created_by", "users", True)],
        }

    def filter_rows(self, table, rows):
        checks = self.fk_checks().get(table)
        if not checks:
            return list(rows), 0
        good, skipped = [], 0
        for row in rows:
            ok = True
            for col, parent, nullable in checks:
                value = row[col]
                if value is None:
                    if not nullable:
                        ok = False
                        break
                    continue
                if value not in self.ids.get(parent, set()):
                    ok = False
                    break
            if ok:
                good.append(row)
            else:
                skipped += 1
        return good, skipped


    # ---------------------------------------------------------------- specs
    def specs(self):
        return [
            {"table": "users", "model": User, "import": self.import_users},
            {"table": "sessions", "model": LegacySession, "import": self.import_sessions},
            {"table": "organizations", "model": Organization, "import": self.import_orgs},
            {"table": "org_members", "model": OrgMember, "import": self.import_org_members},
            {"table": "courses", "model": Course, "import": self.import_courses},
            {"table": "lessons", "model": Lesson, "import": self.import_lessons},
            {"table": "progress", "model": Progress, "import": self.import_progress},
            {"table": "attempts", "model": Attempt, "import": self.import_attempts},
            {"table": "activity", "model": Activity, "import": self.import_activity},
            {"table": "products", "model": Product, "import": self.import_products},
            {"table": "inventory", "model": Inventory, "import": self.import_inventory},
            {"table": "achievements", "model": Achievement, "import": self.import_achievements},
            {"table": "user_achievements", "model": UserAchievement, "import": self.import_user_achievements},
            {"table": "quests", "model": Quest, "import": self.import_quests},
            {"table": "user_quests", "model": UserQuest, "import": self.import_user_quests},
            {"table": "dailies", "model": Daily, "import": self.import_dailies},
            {"table": "raid", "model": Raid, "import": self.import_raid},
            {"table": "raid_hits", "model": RaidHit, "import": self.import_raid_hits},
            {"table": "snippets", "model": Snippet, "import": self.import_snippets},
            {"table": "exam_attempts", "model": ExamAttempt, "import": self.import_exam_attempts},
            {"table": "review_items", "model": ReviewItem, "import": self.import_review_items},
            {"table": "user_skills", "model": UserSkill, "import": self.import_user_skills},
            {"table": "ai_requests", "model": AiRequest, "import": self.import_ai_requests},
            {"table": "ai_cache", "model": AiCache, "import": self.import_ai_cache},
            {"table": "tracks", "model": Track, "import": self.import_tracks},
            {"table": "track_items", "model": TrackItem, "import": self.import_track_items},
            {"table": "track_enrollments", "model": TrackEnrollment, "import": self.import_track_enrollments},
            {"table": "projects", "model": Project, "import": self.import_projects},
            {"table": "project_submissions", "model": ProjectSubmission, "import": self.import_project_submissions},
            {"table": "comments", "model": Comment, "import": self.import_comments},
            {"table": "comment_votes", "model": CommentVote, "import": self.import_comment_votes},
            {"table": "notifications", "model": Notification, "import": self.import_notifications},
            {"table": "reports", "model": Report, "import": self.import_reports},
            {"table": "classrooms", "model": Classroom, "import": self.import_classrooms},
            {"table": "classroom_members", "model": ClassroomMember, "import": self.import_classroom_members},
            {"table": "classroom_assignments", "model": ClassroomAssignment, "import": self.import_classroom_assignments},
        ]

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def upsert(model, lookup, defaults):
        model.objects.update_or_create(defaults=defaults, **lookup)

    # ---------------------------------------------------------------- imports
    def import_users(self, rows):
        for r in rows:
            is_admin = b(r["is_admin"])
            self.upsert(
                User,
                {"id": r["id"]},
                {
                    "nick": r["nick"],
                    "avatar": r["avatar"] or "🧙",
                    "hero_class": r["hero_class"] or "Питонист",
                    "is_guest": b(r["is_guest"]),
                    "is_staff": is_admin,
                    "is_superuser": is_admin,
                    "is_admin_legacy": is_admin,
                    "is_active": True,
                    "xp": r["xp"] or 0,
                    "gold": r["gold"] if r["gold"] is not None else 300,
                    "gems": r["gems"] if r["gems"] is not None else 5,
                    "hp": r["hp"] if r["hp"] is not None else 100,
                    "mp": r["mp"] if r["mp"] is not None else 60,
                    "streak": r["streak"] or 0,
                    "last_active": r["last_active"],
                    "created_at": r["created_at"] or "",
                    "counters": jload(r["counters"], {}),
                    "boosters": jload(r["boosters"], {}),
                    "equipped": jload(r["equipped"], {}),
                    "pet_xp": jload(r["pet_xp"], {}),
                    "legacy_hash": r["pass_hash"] or "",
                    "legacy_salt": r["salt"] or "",
                    "password": make_password(None),
                },
            )
        return len(rows)

    def import_sessions(self, rows):
        for r in rows:
            self.upsert(
                LegacySession,
                {"token": r["token"]},
                {"user_id": r["user_id"], "created_at": r["created_at"] or "", "expires_at": r["expires_at"] or 0},
            )
        return len(rows)

    def import_orgs(self, rows):
        for r in rows:
            self.upsert(
                Organization,
                {"id": r["id"]},
                {
                    "name": r["name"],
                    "slug": r["slug"],
                    "owner_id": r["owner_id"],
                    "plan": r["plan"] or "pilot",
                    "is_personal": b(r["is_personal"]),
                    "status": r["status"] or "active",
                    "created_at": r["created_at"] or "",
                },
            )
        return len(rows)

    def import_org_members(self, rows):
        for r in rows:
            self.upsert(
                OrgMember,
                {"org_id": r["org_id"], "user_id": r["user_id"]},
                {"role": r["role"] or "teacher", "status": r["status"] or "active", "created_at": r["created_at"] or ""},
            )
        return len(rows)

    def import_courses(self, rows):
        for r in rows:
            keys = r.keys()
            self.upsert(
                Course,
                {"id": r["id"]},
                {
                    "slug": r["slug"] or f"course-{r['id']}",
                    "title": r["title"],
                    "icon": r["icon"] or "📚",
                    "description": r["description"] or "",
                    "difficulty": r["difficulty"] or "EASY",
                    "required_level": r["required_level"] or 1,
                    "order_idx": r["order_idx"] or 0,
                    "published": b(r["published"]),
                    "org_id": r["org_id"] if "org_id" in keys else None,
                    "owner_id": r["owner_id"] if "owner_id" in keys else None,
                    "visibility": (r["visibility"] if "visibility" in keys else None) or "public",
                    "source_course_id": r["source_course_id"] if "source_course_id" in keys else None,
                    "created_at": r["created_at"] or "",
                    "updated_at": r["updated_at"] or "",
                },
            )
        return len(rows)

    def import_lessons(self, rows):
        for r in rows:
            self.upsert(
                Lesson,
                {"id": r["id"]},
                {
                    "course_id": r["course_id"],
                    "slug": r["slug"] or "",
                    "title": r["title"],
                    "icon": r["icon"] or "📖",
                    "description": r["description"] or "",
                    "difficulty": r["difficulty"] or "EASY",
                    "order_idx": r["order_idx"] or 0,
                    "blocks": jload(r["blocks"], []),
                    "published": b(r["published"]),
                    "created_at": r["created_at"] or "",
                    "updated_at": r["updated_at"] or "",
                },
            )
        return len(rows)

    def import_progress(self, rows):
        for r in rows:
            self.upsert(
                Progress,
                {"user_id": r["user_id"], "lesson_id": r["lesson_id"]},
                {
                    "solved": jload(r["solved"], []),
                    "defeated": jload(r["defeated"], []),
                    "drafts": jload(r["drafts"], {}),
                    "completed": b(r["completed"]),
                    "hints": jload(r["hints"], []),
                    "seconds": r["seconds"] or 0,
                    "updated_at": r["updated_at"] or "",
                },
            )
        return len(rows)

    def import_attempts(self, rows):
        for r in rows:
            self.upsert(
                Attempt,
                {"id": r["id"]},
                {
                    "user_id": r["user_id"],
                    "lesson_id": r["lesson_id"],
                    "block_id": r["block_id"] or "",
                    "kind": r["kind"] or "",
                    "correct": b(r["correct"]),
                    "created_at": r["created_at"] or "",
                },
            )
        return len(rows)

    def import_activity(self, rows):
        for r in rows:
            self.upsert(
                Activity,
                {"user_id": r["user_id"], "day": r["day"]},
                {"xp": r["xp"] or 0, "tasks": r["tasks"] or 0, "minutes": r["minutes"] or 0, "lessons": r["lessons"] or 0},
            )
        return len(rows)

    def import_products(self, rows):
        for r in rows:
            self.upsert(
                Product,
                {"id": r["id"]},
                {
                    "name": r["name"] or "",
                    "icon": r["icon"] or "🎁",
                    "category": r["category"] or "",
                    "rarity": r["rarity"] or "common",
                    "price": r["price"] or 0,
                    "effect": jload(r["effect"], {}),
                    "description": r["description"] or "",
                    "order_idx": r["order_idx"] or 0,
                },
            )
        return len(rows)

    def import_inventory(self, rows):
        for r in rows:
            self.upsert(
                Inventory,
                {"user_id": r["user_id"], "product_id": r["product_id"]},
                {"qty": r["qty"] or 1, "acquired_at": r["acquired_at"] or ""},
            )
        return len(rows)

    def import_achievements(self, rows):
        for r in rows:
            self.upsert(
                Achievement,
                {"code": r["code"]},
                {
                    "name": r["name"] or "",
                    "icon": r["icon"] or "🏆",
                    "description": r["description"] or "",
                    "metric": r["metric"] or "",
                    "target": r["target"] or 1,
                    "reward_xp": r["reward_xp"] or 50,
                },
            )
        return len(rows)

    def import_user_achievements(self, rows):
        for r in rows:
            self.upsert(
                UserAchievement,
                {"user_id": r["user_id"], "achievement_id": r["code"]},
                {"unlocked_at": r["unlocked_at"] or ""},
            )
        return len(rows)

    def import_quests(self, rows):
        for r in rows:
            self.upsert(
                Quest,
                {"code": r["code"]},
                {
                    "title": r["title"] or "",
                    "icon": r["icon"] or "🎯",
                    "description": r["description"] or "",
                    "metric": r["metric"] or "",
                    "target": r["target"] or 1,
                    "reward_xp": r["reward_xp"] or 0,
                    "reward_gold": r["reward_gold"] or 0,
                    "reward_item": r["reward_item"] or "",
                    "difficulty": r["difficulty"] or "easy",
                },
            )
        return len(rows)

    def import_user_quests(self, rows):
        for r in rows:
            self.upsert(
                UserQuest,
                {"user_id": r["user_id"], "quest_id": r["code"]},
                {"progress": r["progress"] or 0, "claimed": b(r["claimed"])},
            )
        return len(rows)

    def import_dailies(self, rows):
        for r in rows:
            self.upsert(Daily, {"user_id": r["user_id"], "day": r["day"]}, {"data": jload(r["data"], {})})
        return len(rows)

    def import_raid(self, rows):
        for r in rows:
            self.upsert(
                Raid,
                {"id": r["id"]},
                {
                    "name": r["name"] or "",
                    "icon": r["icon"] or "🐲",
                    "hp_max": r["hp_max"] or 10000,
                    "hp": r["hp"] if r["hp"] is not None else 10000,
                    "generation": r["generation"] or 1,
                    "updated_at": r["updated_at"] or "",
                },
            )
        return len(rows)

    def import_raid_hits(self, rows):
        for r in rows:
            self.upsert(RaidHit, {"user_id": r["user_id"]}, {"damage": r["damage"] or 0, "kills": r["kills"] or 0})
        return len(rows)

    def import_snippets(self, rows):
        for r in rows:
            self.upsert(
                Snippet,
                {"id": r["id"]},
                {
                    "user_id": r["user_id"],
                    "title": r["title"] or "",
                    "code": r["code"] or "",
                    "created_at": r["created_at"] or "",
                },
            )
        return len(rows)

    def import_exam_attempts(self, rows):
        for r in rows:
            self.upsert(
                ExamAttempt,
                {"id": r["id"]},
                {
                    "user_id": r["user_id"],
                    "ege": r["ege"] or 0,
                    "task_key": r["task_key"] or "",
                    "source": r["source"] or "",
                    "session_id": r["session_id"] or "",
                    "answer": r["answer"] or "",
                    "correct": b(r["correct"]),
                    "seconds": r["seconds"] or 0,
                    "hint_used": b(r["hint_used"]),
                    "created_at": r["created_at"] or "",
                },
            )
        return len(rows)

    def import_review_items(self, rows):
        for r in rows:
            self.upsert(
                ReviewItem,
                {"user_id": r["user_id"], "item_key": r["item_key"]},
                {
                    "ege": r["ege"] or 0,
                    "topic": r["topic"] or "",
                    "source": r["source"] or "",
                    "task_json": jload(r["task_json"], {}),
                    "interval_days": r["interval_days"] or 1,
                    "ease": r["ease"] if r["ease"] is not None else 2.5,
                    "reps": r["reps"] or 0,
                    "lapses": r["lapses"] or 0,
                    "due_at": r["due_at"] or "",
                    "last_result": None if r["last_result"] is None else b(r["last_result"]),
                    "created_at": r["created_at"] or "",
                    "updated_at": r["updated_at"] or "",
                },
            )
        return len(rows)

    def import_user_skills(self, rows):
        for r in rows:
            self.upsert(
                UserSkill,
                {"user_id": r["user_id"], "skill": r["skill"]},
                {
                    "attempts": r["attempts"] or 0,
                    "correct": r["correct"] or 0,
                    "seconds": r["seconds"] or 0,
                    "updated_at": r["updated_at"] or "",
                },
            )
        return len(rows)

    def import_ai_requests(self, rows):
        for r in rows:
            self.upsert(
                AiRequest,
                {"id": r["id"]},
                {
                    "user_id": r["user_id"],
                    "kind": r["kind"] or "",
                    "model": r["model"] or "",
                    "ok": b(r["ok"]),
                    "cache_key": r["cache_key"] or "",
                    "prompt_tokens": r["prompt_tokens"] or 0,
                    "reply_tokens": r["reply_tokens"] or 0,
                    "created_at": r["created_at"] or "",
                },
            )
        return len(rows)

    def import_ai_cache(self, rows):
        for r in rows:
            self.upsert(AiCache, {"cache_key": r["cache_key"]}, {"response": r["response"], "created_at": r["created_at"] or ""})
        return len(rows)

    def import_tracks(self, rows):
        for r in rows:
            self.upsert(
                Track,
                {"id": r["id"]},
                {
                    "slug": r["slug"],
                    "title": r["title"] or "",
                    "icon": r["icon"] or "🗺️",
                    "goal": r["goal"] or "",
                    "description": r["description"] or "",
                    "level": r["level"] or "",
                    "hours": r["hours"] or 0,
                    "order_idx": r["order_idx"] or 0,
                    "published": b(r["published"]),
                },
            )
        return len(rows)

    def import_track_items(self, rows):
        for r in rows:
            self.upsert(
                TrackItem,
                {"id": r["id"]},
                {
                    "track_id": r["track_id"],
                    "kind": r["kind"],
                    "ref": r["ref"] or "",
                    "title": r["title"] or "",
                    "note": r["note"] or "",
                    "order_idx": r["order_idx"] or 0,
                },
            )
        return len(rows)

    def import_track_enrollments(self, rows):
        for r in rows:
            self.upsert(
                TrackEnrollment,
                {"user_id": r["user_id"], "track_id": r["track_id"]},
                {"deadline": r["deadline"], "created_at": r["created_at"] or ""},
            )
        return len(rows)

    def import_projects(self, rows):
        for r in rows:
            self.upsert(
                Project,
                {"id": r["id"]},
                {
                    "slug": r["slug"],
                    "title": r["title"] or "",
                    "icon": r["icon"] or "🧩",
                    "level": r["level"] or "",
                    "description": r["description"] or "",
                    "skills": jload(r["skills"], []),
                    "stages": jload(r["stages"], []),
                    "rubric": jload(r["rubric"], []),
                    "starter_code": r["starter_code"] or "",
                    "tests": jload(r["tests"], []),
                    "reward_xp": r["reward_xp"] or 120,
                    "reward_gold": r["reward_gold"] or 40,
                    "order_idx": r["order_idx"] or 0,
                    "published": b(r["published"]),
                },
            )
        return len(rows)

    def import_project_submissions(self, rows):
        for r in rows:
            self.upsert(
                ProjectSubmission,
                {"id": r["id"]},
                {
                    "user_id": r["user_id"],
                    "project_id": r["project_id"],
                    "code": r["code"] or "",
                    "repo_url": r["repo_url"] or "",
                    "status": r["status"] or "pending",
                    "score": r["score"] or 0,
                    "feedback": r["feedback"] or "",
                    "checks": jload(r["checks"], []),
                    "created_at": r["created_at"] or "",
                    "updated_at": r["updated_at"] or "",
                },
            )
        return len(rows)

    def import_comments(self, rows):
        for r in rows:
            self.upsert(
                Comment,
                {"id": r["id"]},
                {
                    "user_id": r["user_id"],
                    "target_kind": r["target_kind"],
                    "target_id": r["target_id"],
                    "parent_id": r["parent_id"],
                    "body": r["body"],
                    "hidden": b(r["hidden"]),
                    "score": r["score"] or 0,
                    "created_at": r["created_at"] or "",
                },
            )
        return len(rows)

    def import_comment_votes(self, rows):
        for r in rows:
            self.upsert(
                CommentVote,
                {"comment_id": r["comment_id"], "user_id": r["user_id"]},
                {"value": r["value"] or 1},
            )
        return len(rows)

    def import_notifications(self, rows):
        for r in rows:
            self.upsert(
                Notification,
                {"id": r["id"]},
                {
                    "user_id": r["user_id"],
                    "kind": r["kind"] or "",
                    "title": r["title"] or "",
                    "body": r["body"] or "",
                    "link": r["link"] or "",
                    "read": b(r["read"]),
                    "created_at": r["created_at"] or "",
                },
            )
        return len(rows)

    def import_reports(self, rows):
        for r in rows:
            self.upsert(
                Report,
                {"id": r["id"]},
                {
                    "user_id": r["user_id"],
                    "target_kind": r["target_kind"] or "",
                    "target_id": r["target_id"] or "",
                    "reason": r["reason"] or "",
                    "status": r["status"] or "open",
                    "created_at": r["created_at"] or "",
                },
            )
        return len(rows)

    def import_classrooms(self, rows):
        for r in rows:
            self.upsert(
                Classroom,
                {"id": r["id"]},
                {
                    "org_id": r["org_id"],
                    "owner_id": r["owner_id"],
                    "name": r["name"],
                    "subject": r["subject"] or "python",
                    "description": r["description"] or "",
                    "code": r["code"],
                    "archived": b(r["archived"]),
                    "created_at": r["created_at"] or "",
                },
            )
        return len(rows)

    def import_classroom_members(self, rows):
        for r in rows:
            self.upsert(
                ClassroomMember,
                {"classroom_id": r["classroom_id"], "user_id": r["user_id"]},
                {"joined_at": r["joined_at"] or ""},
            )
        return len(rows)

    def import_classroom_assignments(self, rows):
        for r in rows:
            self.upsert(
                ClassroomAssignment,
                {"id": r["id"]},
                {
                    "classroom_id": r["classroom_id"],
                    "kind": r["kind"],
                    "ref": r["ref"],
                    "title": r["title"] or "",
                    "note": r["note"] or "",
                    "target": r["target"] or 1,
                    "due_at": r["due_at"],
                    "created_by_id": r["created_by"],
                    "created_at": r["created_at"] or "",
                },
            )
        return len(rows)
