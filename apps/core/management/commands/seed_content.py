"""Наполняет Django-базу системным контентом из content/*.py.

Идемпотентна: курсы, уроки, товары, треки и проекты обновляются по устойчивым
ключам, а не дублируются.
"""
import re
import sys

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User
from career.models import Project, Track, TrackItem
from core.utils import now_iso
from gamification.models import Achievement, Product, Quest, Raid
from learning.models import Course, Lesson
from organizations.models import OrgMember, Organization


def slugify(text, n=0):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", str(text).lower()).strip("-")
    return s or f"item-{n}"


class Command(BaseCommand):
    help = "Заполняет базу курсами, уроками, товарами, треками и проектами"

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Перезаписать уроки системных курсов")

    def handle(self, *args, **options):
        for path in (settings.BASE_DIR / "content",):
            if str(path) not in sys.path:
                sys.path.insert(0, str(path))

        with transaction.atomic():
            self.seed_catalog()
            self.seed_plans()
            self.seed_users()
            courses = self.seed_courses(force=options["force"])
            tracks = self.seed_tracks()
            projects = self.seed_projects()
            self.ensure_personal_orgs()

        self.stdout.write(
            self.style.SUCCESS(
                f"Контент готов: курсов {Course.objects.count()}, уроков {Lesson.objects.count()}, "
                f"треков {tracks}, проектов {projects}, товаров {Product.objects.count()}"
            )
        )

    # ---------------------------------------------------------------- catalog
    def seed_plans(self):
        from billing.services import ensure_plans

        ensure_plans()

    def seed_catalog(self):
        from catalog import PRODUCTS, ACHIEVEMENTS, QUESTS

        for i, p in enumerate(PRODUCTS):
            pid, name, icon, cat, rarity, price, effect, desc = p
            Product.objects.update_or_create(
                id=pid,
                defaults={
                    "name": name, "icon": icon, "category": cat, "rarity": rarity,
                    "price": price, "effect": effect, "description": desc, "order_idx": i,
                },
            )
        for a in ACHIEVEMENTS:
            code, name, icon, description, metric, target, reward_xp = a
            Achievement.objects.update_or_create(
                code=code,
                defaults={
                    "name": name, "icon": icon, "description": description,
                    "metric": metric, "target": target, "reward_xp": reward_xp,
                },
            )
        for q in QUESTS:
            code, title, icon, description, metric, target, xp, gold, item, difficulty = q
            Quest.objects.update_or_create(
                code=code,
                defaults={
                    "title": title, "icon": icon, "description": description, "metric": metric,
                    "target": target, "reward_xp": xp, "reward_gold": gold,
                    "reward_item": item, "difficulty": difficulty,
                },
            )
        Raid.objects.update_or_create(
            id=1,
            defaults={"name": "Рейд-босс", "icon": "🐲", "hp_max": 10000, "hp": 10000,
                      "generation": 1, "updated_at": now_iso()},
        )

    def seed_users(self):
        if not User.objects.filter(nick="admin").exists():
            u = User.objects.create_user("admin", "admin123", avatar="👑", hero_class="Администратор")
            u.is_staff = True
            u.is_superuser = True
            u.is_admin_legacy = True
            u.xp, u.gold, u.gems = 2500, 5000, 20
            u.save()
        if not User.objects.filter(nick="demo").exists():
            u = User.objects.create_user("demo", "demo123", avatar="🐍", hero_class="Ученик")
            u.xp, u.gold, u.gems = 1200, 1240, 8
            u.save()

    # ---------------------------------------------------------------- courses
    def load_courses(self):
        import course_algo, course_basics, course_data, course_errors, course_git
        import course_oop, course_projects, course_sql, course_stdlib, course_web

        return [
            course_basics.COURSE, course_data.COURSE, course_errors.COURSE, course_oop.COURSE,
            course_stdlib.COURSE, course_algo.COURSE, course_projects.COURSE,
            course_git.COURSE, course_sql.COURSE, course_web.COURSE,
        ]

    def seed_courses(self, force=False):
        from visuals import visual_for

        order = Course.objects.count()
        total = 0
        existing_system = {
            c.title: c for c in Course.objects.filter(org__isnull=True, owner__isnull=True)
        }
        for ci, c in enumerate(self.load_courses()):
            course = existing_system.get(c["title"])
            if course is None:
                # Слаг как в старой базе: латиница, иначе item-{index}.
                slug = slugify(c["title"], ci)
                course, created = Course.objects.update_or_create(
                    slug=slug,
                    defaults={
                        "title": c["title"], "icon": c["icon"], "description": c["description"],
                        "difficulty": c["difficulty"], "required_level": c.get("requiredLevel", 1),
                        "order_idx": order, "published": True, "visibility": "public",
                        "org_id": None, "owner_id": None,
                    },
                )
                existing_system[c["title"]] = course
            else:
                created = False
            course.order_idx = order
            course.published = True
            course.visibility = "public"
            course.save(update_fields=["order_idx", "published", "visibility", "updated_at"])
            order += 1

            existing = {l.order_idx: l for l in course.lessons.all()}
            if existing and not force and not created:
                # Уроки уже есть — не трогаем ручные правки.
                continue
            for li, ls in enumerate(c["lessons"]):
                raw = [dict(b) for b in ls["blocks"]]
                vis = visual_for(c["title"], ls["title"])
                if vis:
                    at = next((i for i, b in enumerate(raw) if b["type"] == "text"), len(raw) - 1)
                    raw.insert(at + 1, {"type": "text", "data": {
                        "content": vis, "visual": True, "title": "Визуальная шпаргалка"}})
                blocks = [{"id": f"b{bi + 1}", "type": b["type"], "data": b["data"]}
                          for bi, b in enumerate(raw)]
                Lesson.objects.update_or_create(
                    course=course,
                    order_idx=li,
                    defaults={
                        "slug": f"{course.id}-{li + 1}",
                        "title": ls["title"], "icon": ls["icon"],
                        "description": ls["description"], "difficulty": ls["difficulty"],
                        "blocks": blocks, "published": True,
                    },
                )
                total += 1
        return total

    # ---------------------------------------------------------------- tracks
    def seed_tracks(self):
        from tracks_content import TRACKS

        for i, t in enumerate(TRACKS):
            track, _ = Track.objects.update_or_create(
                slug=t["slug"],
                defaults={
                    "title": t["title"], "icon": t["icon"], "goal": t["goal"],
                    "description": t["description"], "level": t["level"],
                    "hours": int(t.get("hours") or 0), "order_idx": i, "published": True,
                },
            )
            track.items.all().delete()
            for j, item in enumerate(t.get("items") or []):
                TrackItem.objects.create(
                    track=track, kind=item["kind"], ref=str(item.get("ref") or ""),
                    title=item.get("title") or "", note=item.get("note") or "", order_idx=j,
                )
        return len(TRACKS)

    # ---------------------------------------------------------------- projects
    def seed_projects(self):
        from projects_content import PROJECTS

        for i, p in enumerate(PROJECTS):
            reward = p.get("reward") or {}
            Project.objects.update_or_create(
                slug=p["slug"],
                defaults={
                    "title": p["title"], "icon": p["icon"], "level": p["level"],
                    "description": p["description"], "skills": p.get("skills") or [],
                    "stages": p.get("stages") or [], "rubric": p.get("rubric") or [],
                    "starter_code": p.get("starter") or "", "tests": p.get("tests") or [],
                    "reward_xp": int(reward.get("xp") or 150),
                    "reward_gold": int(reward.get("gold") or 60),
                    "order_idx": i, "published": True,
                },
            )
        return len(PROJECTS)

    def ensure_personal_orgs(self):
        for user in User.objects.filter(is_guest=False):
            org, _ = Organization.objects.get_or_create(
                owner=user, is_personal=True,
                defaults={"name": f"Кабинет {user.nick}", "plan": "pilot", "status": "active"},
            )
            OrgMember.objects.get_or_create(org=org, user=user, defaults={"role": "owner", "status": "active"})
