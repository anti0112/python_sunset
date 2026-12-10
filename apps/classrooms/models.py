"""Классы учителя, участники и задания."""
from django.conf import settings
from django.db import models

SUBJECTS = {
    "python": "Python",
    "ege": "ЕГЭ информатика",
    "school": "Школьная информатика",
    "algo": "Алгоритмы",
}
KINDS = {
    "course": "Курс",
    "lesson": "Урок",
    "track": "Трек",
    "project": "Проект",
    "exam": "Номер ЕГЭ",
}


class Classroom(models.Model):
    org = models.ForeignKey(
        "organizations.Organization", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="classrooms", db_column="org_id",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_classrooms", db_column="owner_id"
    )
    name = models.CharField(max_length=120)
    subject = models.CharField(max_length=40, default="python")
    description = models.TextField(blank=True, default="")
    code = models.CharField(max_length=20, unique=True)
    archived = models.BooleanField(default=False)
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "classrooms"
        ordering = ["-id"]

    def __str__(self):
        return self.name

    @property
    def subject_label(self):
        return SUBJECTS.get(self.subject, self.subject)


class ClassroomMember(models.Model):
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name="members", db_column="classroom_id")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="classroom_memberships", db_column="user_id"
    )
    joined_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "classroom_members"
        constraints = [models.UniqueConstraint(fields=["classroom", "user"], name="uniq_classroom_member")]


class ClassroomAssignment(models.Model):
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name="assignments", db_column="classroom_id")
    kind = models.CharField(max_length=20)
    ref = models.CharField(max_length=120)
    title = models.CharField(max_length=200, blank=True, default="")
    note = models.TextField(blank=True, default="")
    target = models.IntegerField(default=1)
    due_at = models.CharField(max_length=40, blank=True, null=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, db_column="created_by"
    )
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "classroom_assignments"
        ordering = ["id"]
        indexes = [models.Index(fields=["classroom", "id"], name="idx_classroom_assignments")]

    @property
    def kind_label(self):
        return KINDS.get(self.kind, self.kind)


class Homework(models.Model):
    """Домашнее задание класса с ручной сдачей и проверкой."""

    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, related_name="homeworks", db_column="classroom_id"
    )
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True, default="")
    due_at = models.CharField(max_length=40, blank=True, null=True)
    max_score = models.IntegerField(default=100)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="created_homeworks", db_column="created_by",
    )
    created_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "classroom_homeworks"
        ordering = ["-id"]
        indexes = [models.Index(fields=["classroom", "id"], name="idx_classroom_homeworks")]

    def __str__(self):
        return self.title


class HomeworkSubmission(models.Model):
    """Ответ ученика на домашнее задание."""

    STATUSES = {
        "submitted": "На проверке",
        "accepted": "Принято",
        "returned": "На доработку",
    }

    homework = models.ForeignKey(
        Homework, on_delete=models.CASCADE, related_name="submissions", db_column="homework_id"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="homework_submissions",
        db_column="user_id",
    )
    body = models.TextField(blank=True, default="")
    link = models.CharField(max_length=500, blank=True, default="")
    status = models.CharField(max_length=20, default="submitted")
    score = models.IntegerField(default=0)
    feedback = models.TextField(blank=True, default="")
    created_at = models.CharField(max_length=40, blank=True, default="")
    updated_at = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "classroom_homework_submissions"
        ordering = ["-id"]
        constraints = [
            models.UniqueConstraint(fields=["homework", "user"], name="uniq_homework_submission"),
        ]

    @property
    def status_label(self):
        return self.STATUSES.get(self.status, self.status)
