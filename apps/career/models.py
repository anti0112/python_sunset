"""Карьерные треки и проекты."""
from django.conf import settings
from django.db import models


class Track(models.Model):
    slug = models.SlugField(max_length=120, unique=True)
    title = models.CharField(max_length=160)
    icon = models.CharField(max_length=8, default="🗺️")
    goal = models.TextField(blank=True, default="")
    description = models.TextField(blank=True, default="")
    level = models.CharField(max_length=40, blank=True, default="")
    hours = models.IntegerField(default=0)
    order_idx = models.IntegerField(default=0)
    published = models.BooleanField(default=True)

    class Meta:
        db_table = "tracks"
        ordering = ["order_idx", "id"]

    def __str__(self):
        return self.title


class TrackItem(models.Model):
    track = models.ForeignKey(Track, on_delete=models.CASCADE, related_name="items", db_column="track_id")
    kind = models.CharField(max_length=40)
    ref = models.CharField(max_length=120, blank=True, default="")
    title = models.CharField(max_length=200, blank=True, default="")
    note = models.TextField(blank=True, default="")
    order_idx = models.IntegerField(default=0)

    class Meta:
        db_table = "track_items"
        ordering = ["order_idx", "id"]


class TrackEnrollment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    track = models.ForeignKey(Track, on_delete=models.CASCADE, db_column="track_id")
    deadline = models.CharField(max_length=40, blank=True, null=True)
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "track_enrollments"
        constraints = [models.UniqueConstraint(fields=["user", "track"], name="uniq_track_enrollment")]


class Project(models.Model):
    slug = models.SlugField(max_length=120, unique=True)
    title = models.CharField(max_length=160)
    icon = models.CharField(max_length=8, default="🧩")
    level = models.CharField(max_length=40, blank=True, default="")
    description = models.TextField(blank=True, default="")
    skills = models.JSONField(default=list, blank=True)
    stages = models.JSONField(default=list, blank=True)
    rubric = models.JSONField(default=list, blank=True)
    starter_code = models.TextField(blank=True, default="")
    tests = models.JSONField(default=list, blank=True)
    reward_xp = models.IntegerField(default=120)
    reward_gold = models.IntegerField(default=40)
    order_idx = models.IntegerField(default=0)
    published = models.BooleanField(default=True)

    class Meta:
        db_table = "projects"
        ordering = ["order_idx", "id"]

    def __str__(self):
        return self.title


class ProjectSubmission(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column="user_id")
    project = models.ForeignKey(Project, on_delete=models.CASCADE, db_column="project_id")
    code = models.TextField(blank=True, default="")
    repo_url = models.CharField(max_length=300, blank=True, default="")
    status = models.CharField(max_length=20, default="pending")
    score = models.IntegerField(default=0)
    feedback = models.TextField(blank=True, default="")
    checks = models.JSONField(default=list, blank=True)
    created_at = models.CharField(max_length=40, blank=True, default="")
    updated_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "project_submissions"
        ordering = ["-id"]
