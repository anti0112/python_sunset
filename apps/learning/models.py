"""Курсы, уроки, прогресс и библиотека преподавателя."""
from django.conf import settings
from django.db import models

from core.utils import now_iso

DIFFICULTIES = {"EASY": "Лёгкий", "MEDIUM": "Средний", "HARD": "Сложный"}
VISIBILITIES = {"private": "Только я", "org": "Организация", "public": "Публичный"}


class Course(models.Model):
    slug = models.SlugField(max_length=160, unique=True)
    title = models.CharField(max_length=200)
    icon = models.CharField(max_length=8, default="📚")
    description = models.TextField(blank=True, default="")
    difficulty = models.CharField(max_length=10, default="EASY")
    required_level = models.IntegerField(default=1)
    order_idx = models.IntegerField(default=0)
    published = models.BooleanField(default=True)

    org = models.ForeignKey(
        "organizations.Organization", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="courses", db_column="org_id",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="owned_courses", db_column="owner_id",
    )
    visibility = models.CharField(max_length=16, default="public")
    source_course = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="forks", db_column="source_course_id"
    )

    created_at = models.CharField(max_length=40, blank=True, default="")
    updated_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "courses"
        ordering = ["order_idx", "id"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.created_at:
            self.created_at = now_iso()
        self.updated_at = now_iso()
        super().save(*args, **kwargs)

    @property
    def difficulty_label(self):
        return DIFFICULTIES.get(self.difficulty, self.difficulty)

    @property
    def visibility_label(self):
        return VISIBILITIES.get(self.visibility, self.visibility)


class Lesson(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="lessons", db_column="course_id")
    slug = models.CharField(max_length=160, blank=True, default="")
    title = models.CharField(max_length=200)
    icon = models.CharField(max_length=8, default="📖")
    description = models.TextField(blank=True, default="")
    difficulty = models.CharField(max_length=10, default="EASY")
    order_idx = models.IntegerField(default=0)
    blocks = models.JSONField(default=list, blank=True)
    published = models.BooleanField(default=True)
    created_at = models.CharField(max_length=40, blank=True, default="")
    updated_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "lessons"
        ordering = ["order_idx", "id"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.created_at:
            self.created_at = now_iso()
        self.updated_at = now_iso()
        super().save(*args, **kwargs)

    @property
    def quiz_count(self):
        return sum(1 for b in (self.blocks or []) if str(b.get("type", "")).startswith("quiz_"))

    @property
    def practice_count(self):
        return sum(1 for b in (self.blocks or []) if b.get("type") in ("monster", "canvas", "maze"))


class Progress(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, db_column="lesson_id")
    solved = models.JSONField(default=list, blank=True)
    defeated = models.JSONField(default=list, blank=True)
    drafts = models.JSONField(default=dict, blank=True)
    completed = models.BooleanField(default=False)
    hints = models.JSONField(default=list, blank=True)
    seconds = models.IntegerField(default=0)
    updated_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "progress"
        constraints = [models.UniqueConstraint(fields=["user", "lesson"], name="uniq_progress")]

    def __str__(self):
        return f"{self.user} → {self.lesson}"


class Attempt(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, db_column="lesson_id")
    block_id = models.CharField(max_length=60, blank=True, default="")
    kind = models.CharField(max_length=40, blank=True, default="")
    correct = models.BooleanField(default=False)
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "attempts"
        ordering = ["-id"]
