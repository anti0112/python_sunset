"""Интеграционные тесты Django-страниц и JSON-виджетов."""
import json

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from billing.models import BillingEvent, Invoice, Subscription
from career.models import Project, ProjectSubmission
from classrooms.models import (
    Classroom, ClassroomAssignment, ClassroomMember, Homework, HomeworkSubmission,
)
from community.models import Comment, Notification, Report
from exams.models import ExamAttempt
from gamification.models import Snippet
from learning.models import Course, Lesson, Progress
from organizations.models import Organization


def post_json(client, url, payload):
    return client.post(url, data=json.dumps(payload), content_type="application/json")


class PageAccessTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("tester", "secret123")

    def test_private_pages_redirect_anonymous(self):
        for name in ("library", "notifications", "playground"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302)
            self.assertIn("/login/", response["Location"])

    def test_shell_pages_open_for_anonymous(self):
        for name in ("classes", "orgs"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)

    def test_private_pages_open_for_user(self):
        self.client.force_login(self.user)
        for name in ("library", "notifications", "playground", "classes", "orgs"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)

    def test_public_pages_open(self):
        for name in ("home", "courses", "projects", "tracks", "practice"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)
        self.assertEqual(self.client.get(reverse("errors")).status_code, 302)


class LibraryApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("teacher", "secret123")
        self.client.force_login(self.user)

    def test_create_course_and_lesson(self):
        response = post_json(self.client, reverse("api_library_course_create"), {
            "title": "Мой курс", "description": "Для теста", "visibility": "private",
        })
        self.assertEqual(response.status_code, 200)
        course_id = response.json()["course"]["id"]
        self.assertTrue(Course.objects.filter(id=course_id, owner=self.user).exists())

        response = post_json(self.client, reverse("api_library_lesson_create", args=[course_id]), {
            "title": "Урок 1", "icon": "📖",
        })
        self.assertEqual(response.status_code, 200)
        lesson_id = response.json()["id"]

        response = self.client.patch(
            reverse("api_library_lesson", args=[lesson_id]),
            data=json.dumps({"blocks": [{"type": "text", "data": {"content": "<p>Привет</p><script>alert(1)</script>"}}]}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        lesson = Lesson.objects.get(id=lesson_id)
        self.assertNotIn("<script", lesson.blocks[0]["data"]["content"])
        self.assertIn("Привет", lesson.blocks[0]["data"]["content"])

    def test_duplicate_system_course(self):
        source = Course.objects.create(
            slug="system-course", title="Системный", icon="🐍", description="",
            difficulty="EASY", order_idx=1, published=True, org=None, visibility="public",
        )
        Lesson.objects.create(
            course=source, slug="system-lesson", title="Урок", icon="📖", description="",
            difficulty="EASY", order_idx=1, blocks=[], published=True,
        )
        response = post_json(self.client, reverse("api_library_course_duplicate", args=[source.id]), {})
        self.assertEqual(response.status_code, 200)
        copy = Course.objects.get(id=response.json()["course"]["id"])
        self.assertEqual(copy.source_course_id, source.id)
        self.assertEqual(copy.lessons.count(), 1)


class ClassroomApiTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user("teacher", "secret123")
        self.student = User.objects.create_user("student", "secret123")

    def test_create_join_and_assignment(self):
        self.client.force_login(self.teacher)
        response = post_json(self.client, reverse("api_classrooms"), {"name": "Класс 9А"})
        self.assertEqual(response.status_code, 200)
        classroom_id = response.json()["classroom"]["id"]
        code = Classroom.objects.get(id=classroom_id).code

        self.client.force_login(self.student)
        response = post_json(self.client, reverse("api_classrooms_join"), {"code": code})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(ClassroomMember.objects.filter(classroom_id=classroom_id, user=self.student).exists())

        course = Course.objects.create(
            slug="assigned", title="Курс для класса", icon="📚", description="",
            difficulty="EASY", order_idx=1, published=True, org=None, visibility="public",
        )
        self.client.force_login(self.teacher)
        response = post_json(
            self.client, reverse("api_classroom_assignment_add", args=[classroom_id]),
            {"kind": "course", "ref": str(course.id), "dueAt": "2026-12-31"},
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.get(reverse("api_classroom", args=[classroom_id]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["assignments"]), 1)


class OrganizationApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("owner", "secret123")
        self.client.force_login(self.user)

    def test_personal_org_and_create_team(self):
        response = self.client.get(reverse("api_orgs"))
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.json()["orgs"]), 1)

        response = post_json(self.client, reverse("api_orgs"), {"name": "Школа", "plan": "pro"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["organization"]["plan"]["key"], "pro")


class CommunityApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("speaker", "secret123")
        self.client.force_login(self.user)

    def test_comment_vote_and_notifications(self):
        response = post_json(self.client, reverse("api_comments"), {
            "targetKind": "lesson", "targetId": "1", "body": "Полезный урок",
        })
        self.assertEqual(response.status_code, 200)
        comment_id = response.json()["comment"]["id"]

        response = self.client.get(reverse("api_comments"), {"targetKind": "lesson", "targetId": "1"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["comments"][0]["body"], "Полезный урок")

        Notification.objects.create(
            user=self.user, kind="reply", title="Ответ", body="", link="", read=False,
            created_at="2026-01-01T00:00:00",
        )
        response = self.client.get(reverse("api_notifications"))
        self.assertEqual(response.json()["unread"], 1)
        response = post_json(self.client, reverse("api_notifications_read"), {})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Comment.objects.count(), 1)


class ClassroomFlowTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user("flow_teacher", "secret123")
        self.student = User.objects.create_user("flow_student", "secret123")
        self.other = User.objects.create_user("flow_other", "secret123")

    def _class(self):
        self.client.force_login(self.teacher)
        response = post_json(self.client, reverse("api_classrooms"), {
            "name": "Поток 9А", "subject": "ege", "description": "тест",
        })
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_join_rotate_remove_and_archive(self):
        detail = self._class()
        cid = detail["classroom"]["id"]
        code = detail["classroom"]["code"]

        self.client.force_login(self.student)
        response = post_json(self.client, reverse("api_classrooms_join"), {"code": "ZZZZZZ"})
        self.assertEqual(response.status_code, 400)
        response = post_json(self.client, reverse("api_classrooms_join"), {"code": code.lower()})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["role"], "student")
        response = post_json(self.client, reverse("api_classrooms_join"), {"code": code})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["classroom"]["membersCount"], 1)

        response = self.client.get(reverse("api_classroom", args=[cid]))
        self.assertEqual(response.json()["classroom"]["code"], "")

        self.client.force_login(self.teacher)
        response = post_json(self.client, reverse("api_classroom_rotate", args=[cid]), {})
        self.assertEqual(response.status_code, 200)
        new_code = response.json()["code"]
        self.assertNotEqual(new_code, code)

        self.client.force_login(self.other)
        response = post_json(self.client, reverse("api_classrooms_join"), {"code": code})
        self.assertEqual(response.status_code, 400)
        response = post_json(self.client, reverse("api_classrooms_join"), {"code": new_code})
        self.assertEqual(response.status_code, 200)

        self.client.force_login(self.teacher)
        response = post_json(
            self.client, reverse("api_classroom_remove_member", args=[cid, self.other.id]), {}
        )
        self.assertEqual(response.status_code, 200)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("api_classroom", args=[cid])).status_code, 403)

        self.client.force_login(self.student)
        response = post_json(self.client, reverse("api_classroom_leave", args=[cid]), {})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get(reverse("api_classroom", args=[cid])).status_code, 403)

        self.client.force_login(self.teacher)
        response = self.client.patch(
            reverse("api_classroom", args=[cid]),
            data=json.dumps({"archived": True}), content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.client.force_login(self.other)
        response = post_json(self.client, reverse("api_classrooms_join"), {"code": new_code})
        self.assertEqual(response.status_code, 400)

    def test_student_cannot_manage(self):
        detail = self._class()
        cid = detail["classroom"]["id"]
        self.client.force_login(self.student)
        response = self.client.patch(
            reverse("api_classroom", args=[cid]),
            data=json.dumps({"name": "Взлом"}), content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        response = post_json(self.client, reverse("api_classroom_rotate", args=[cid]), {})
        self.assertEqual(response.status_code, 403)
        response = post_json(self.client, reverse("api_classroom_assignment_add", args=[cid]), {
            "kind": "course", "ref": "1",
        })
        self.assertEqual(response.status_code, 403)
        response = self.client.delete(reverse("api_classroom", args=[cid]))
        self.assertEqual(response.status_code, 403)

    def test_assignment_validation_and_duplicates(self):
        detail = self._class()
        cid = detail["classroom"]["id"]
        response = post_json(self.client, reverse("api_classroom_assignment_add", args=[cid]), {
            "kind": "unknown", "ref": "1",
        })
        self.assertEqual(response.status_code, 400)
        response = post_json(self.client, reverse("api_classroom_assignment_add", args=[cid]), {
            "kind": "exam", "ref": "99",
        })
        self.assertEqual(response.status_code, 400)
        response = post_json(self.client, reverse("api_classroom_assignment_add", args=[cid]), {
            "kind": "exam", "ref": "5", "target": 2,
        })
        self.assertEqual(response.status_code, 200)
        assignment_id = response.json()["id"]
        response = post_json(self.client, reverse("api_classroom_assignment_add", args=[cid]), {
            "kind": "exam", "ref": "5", "target": 2,
        })
        self.assertEqual(response.status_code, 400)
        response = self.client.delete(reverse("api_classroom_assignment", args=[cid, assignment_id]))
        self.assertEqual(response.status_code, 200)


class HomeworkFlowTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user("hw_teacher", "secret123")
        self.student = User.objects.create_user("hw_student", "secret123")
        self.outsider = User.objects.create_user("hw_outsider", "secret123")

    def _class_and_homework(self):
        self.client.force_login(self.teacher)
        response = post_json(self.client, reverse("api_classrooms"), {
            "name": "Класс домашек", "subject": "python",
        })
        self.assertEqual(response.status_code, 200)
        cid = response.json()["classroom"]["id"]
        code = response.json()["classroom"]["code"]
        response = post_json(self.client, reverse("api_homework"), {
            "classroomId": cid, "title": "Циклы и списки",
            "description": "Реши 5 задач", "dueAt": "2099-01-01", "maxScore": 50,
        })
        self.assertEqual(response.status_code, 200, response.content[:300])
        hid = response.json()["homework"]["id"]
        self.client.force_login(self.student)
        post_json(self.client, reverse("api_classrooms_join"), {"code": code})
        return cid, hid

    def test_student_submit_teacher_review(self):
        cid, hid = self._class_and_homework()

        response = self.client.get(reverse("api_homework"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["role"], "student")
        self.assertEqual(response.json()["stats"]["active"], 1)

        response = post_json(self.client, reverse("api_homework_submit", args=[hid]), {})
        self.assertEqual(response.status_code, 400)
        response = post_json(self.client, reverse("api_homework_submit", args=[hid]), {
            "body": "print('ok')", "link": "https://example.com/work",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["submission"]["status"], "submitted")

        response = self.client.get(reverse("api_homework"))
        item = response.json()["items"][0]
        self.assertEqual(item["status"], "submitted")
        self.assertEqual(item["mySubmission"]["body"], "print('ok')")

        self.client.force_login(self.teacher)
        response = self.client.get(reverse("api_homework"))
        item = response.json()["items"][0]
        self.assertEqual(item["pendingCount"], 1)
        self.assertEqual(item["submissions"][0]["user"]["nick"], "hw_student")

        sid = item["submissions"][0]["id"]
        response = post_json(
            self.client, reverse("api_homework_review", args=[hid, sid]),
            {"status": "accepted", "score": 45, "feedback": "Хорошо"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["submission"]["score"], 45)

        self.client.force_login(self.student)
        item = self.client.get(reverse("api_homework")).json()["items"][0]
        self.assertEqual(item["status"], "accepted")
        self.assertEqual(item["mySubmission"]["score"], 45)
        self.assertEqual(item["mySubmission"]["feedback"], "Хорошо")

        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Домашки")

    def test_permissions_and_delete(self):
        cid, hid = self._class_and_homework()

        self.client.force_login(self.student)
        response = post_json(self.client, reverse("api_homework"), {
            "classroomId": cid, "title": "Взлом",
        })
        self.assertEqual(response.status_code, 403)
        response = post_json(self.client, reverse("api_homework_submit", args=[hid]), {
            "body": "ответ",
        })
        self.assertEqual(response.status_code, 200)
        sid = response.json()["submission"]["id"]
        response = post_json(
            self.client, reverse("api_homework_review", args=[hid, sid]),
            {"status": "accepted", "score": 100},
        )
        self.assertEqual(response.status_code, 403)
        response = self.client.delete(reverse("api_homework_detail", args=[hid]))
        self.assertEqual(response.status_code, 403)

        self.client.force_login(self.outsider)
        self.assertEqual(self.client.get(reverse("api_homework")).json()["items"], [])
        self.assertEqual(self.client.get(reverse("api_homework_detail", args=[hid])).status_code, 403)

        self.client.force_login(self.teacher)
        response = post_json(self.client, reverse("api_homework_submit", args=[hid]), {"body": "x"})
        self.assertEqual(response.status_code, 400)
        response = self.client.patch(
            reverse("api_homework_detail", args=[hid]),
            data=json.dumps({"title": "Новое имя", "maxScore": 80}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["homework"]["title"], "Новое имя")
        self.assertEqual(response.json()["homework"]["maxScore"], 80)
        response = self.client.delete(reverse("api_homework_detail", args=[hid]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get(reverse("api_homework_detail", args=[hid])).status_code, 404)

    def test_homework_page(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("homework")).status_code, 200)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("homework")).status_code, 200)


class OrganizationFlowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("org_owner2", "secret123")
        self.teacher = User.objects.create_user("org_teacher2", "secret123")
        self.outsider = User.objects.create_user("org_outsider2", "secret123")

    def _org(self):
        self.client.force_login(self.owner)
        response = post_json(self.client, reverse("api_orgs"), {"name": "Школа потока", "plan": "pro"})
        self.assertEqual(response.status_code, 200)
        return response.json()["organization"]["id"]

    def test_team_roles_and_class_transfer(self):
        oid = self._org()

        self.client.force_login(self.teacher)
        response = post_json(self.client, reverse("api_org_member_add", args=[oid]), {
            "nick": "org_outsider2", "role": "teacher",
        })
        self.assertEqual(response.status_code, 403)

        self.client.force_login(self.owner)
        response = post_json(self.client, reverse("api_org_member_add", args=[oid]), {
            "nick": "org_teacher2", "role": "teacher",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["members"]), 2)
        self.assertTrue(Notification.objects.filter(
            user=self.teacher, title="Приглашение в организацию"
        ).exists())

        response = post_json(self.client, reverse("api_org_member_add", args=[oid]), {
            "nick": "org_teacher2", "role": "teacher",
        })
        self.assertEqual(response.status_code, 400)

        response = self.client.patch(
            reverse("api_org_member", args=[oid, self.teacher.id]),
            data=json.dumps({"role": "assistant"}), content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            next(m for m in response.json()["members"] if m["id"] == self.teacher.id)["role"],
            "assistant",
        )

        response = self.client.patch(
            reverse("api_org_member", args=[oid, self.owner.id]),
            data=json.dumps({"role": "teacher"}), content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

        # возвращаем преподавателя и создаём класс в организации
        self.client.patch(
            reverse("api_org_member", args=[oid, self.teacher.id]),
            data=json.dumps({"role": "teacher"}), content_type="application/json",
        )
        response = post_json(self.client, reverse("api_classrooms"), {
            "name": "Класс команды", "subject": "python", "orgId": oid,
        })
        self.assertEqual(response.status_code, 200)
        cid = response.json()["classroom"]["id"]
        self.assertEqual(response.json()["classroom"]["org"]["id"], oid)

        response = post_json(self.client, reverse("api_org_class_transfer", args=[oid, cid]), {
            "ownerId": self.teacher.id,
        })
        self.assertEqual(response.status_code, 200, response.content[:400])
        self.assertEqual(Classroom.objects.get(id=cid).owner_id, self.teacher.id)

        response = post_json(self.client, reverse("api_org_member_remove", args=[oid, self.teacher.id]), {})
        self.assertEqual(response.status_code, 400)

        post_json(self.client, reverse("api_org_class_transfer", args=[oid, cid]), {
            "ownerId": self.owner.id,
        })
        Classroom.objects.filter(id=cid).delete()
        response = post_json(self.client, reverse("api_org_member_remove", args=[oid, self.teacher.id]), {})
        self.assertEqual(response.status_code, 200)

        response = post_json(self.client, reverse("api_org_archive", args=[oid]), {})
        self.assertEqual(response.status_code, 200)
        response = self.client.get(reverse("api_orgs"))
        self.assertFalse(any(o["id"] == oid for o in response.json()["orgs"]))
        self.assertTrue(any(o["id"] == oid for o in response.json()["archived"]))
        response = post_json(self.client, reverse("api_org_restore", args=[oid]), {})
        self.assertEqual(response.status_code, 200)
        response = self.client.get(reverse("api_orgs"))
        self.assertTrue(any(o["id"] == oid for o in response.json()["orgs"]))

    def test_guest_cannot_create_org(self):
        guest = User.objects.create_user("org_guest2", "secret123", is_guest=True)
        self.client.force_login(guest)
        response = post_json(self.client, reverse("api_orgs"), {"name": "Гостевая школа"})
        self.assertEqual(response.status_code, 403)


class BillingFlowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("bill_owner", "secret123")
        self.teacher = User.objects.create_user("bill_teacher", "secret123")
        self.outsider = User.objects.create_user("bill_outsider", "secret123")
        self.client.force_login(self.owner)
        response = post_json(self.client, reverse("api_orgs"), {
            "name": "Школа тарифов", "plan": "pilot",
        })
        self.assertEqual(response.status_code, 200, response.content[:300])
        self.oid = response.json()["organization"]["id"]
        response = post_json(self.client, reverse("api_org_member_add", args=[self.oid]), {
            "nick": "bill_teacher", "role": "teacher",
        })
        self.assertEqual(response.status_code, 200, response.content[:300])

    def test_page_and_overview(self):
        self.assertEqual(self.client.get(reverse("tariffs")).status_code, 200)
        response = self.client.get(reverse("api_billing"), {"org": self.oid})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["org"]["id"], self.oid)
        self.assertEqual(data["org"]["canManage"], True)
        self.assertEqual(data["subscription"]["planCode"], "pilot")
        self.assertEqual([p["code"] for p in data["plans"]], ["pilot", "pro", "studio"])
        current = [p for p in data["plans"] if p["current"]]
        self.assertEqual([p["code"] for p in current], ["pilot"])
        self.assertEqual(data["usage"]["teachers"], 2)
        self.assertFalse(any(data["overLimit"].values()))
        self.client.logout()
        self.assertEqual(self.client.get(reverse("tariffs")).status_code, 302)

    def test_owner_changes_plan(self):
        response = post_json(self.client, reverse("api_billing_change"), {
            "orgId": self.oid, "plan": "pro",
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("redirect", data)
        self.assertIn("/tariffs/checkout/", data["redirect"])
        invoice = Invoice.objects.get(org_id=self.oid, plan_code="pro", status="open")
        self.assertIn(str(invoice.id), data["redirect"])
        self.assertEqual(invoice.amount, 2490)
        self.assertTrue(invoice.number.startswith("PQ-"))
        self.assertEqual(Organization.objects.get(id=self.oid).plan, "pilot")
        self.assertEqual(
            BillingEvent.objects.filter(org_id=self.oid, action="invoice_created").count(), 1
        )

        self.assertEqual(
            self.client.get(reverse("billing_checkout", args=[invoice.id])).status_code, 200
        )
        response = self.client.post(reverse("billing_checkout_pay", args=[invoice.id]))
        self.assertEqual(response.status_code, 302)
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, "paid")
        self.assertTrue(invoice.paid_at)
        self.assertEqual(Organization.objects.get(id=self.oid).plan, "pro")
        self.assertEqual(Subscription.objects.get(org_id=self.oid).plan_code, "pro")
        self.assertEqual(
            BillingEvent.objects.filter(org_id=self.oid, action="payment").count(), 1
        )
        self.assertTrue(
            Notification.objects.filter(user=self.owner, kind="billing").exists()
        )

        data = self.client.get(reverse("api_billing"), {"org": self.oid}).json()
        self.assertEqual([row["status"] for row in data["invoices"]], ["paid"])
        current = [p["code"] for p in data["plans"] if p["current"]]
        self.assertEqual(current, ["pro"])

        response = post_json(self.client, reverse("api_billing_change"), {
            "orgId": self.oid, "plan": "pilot",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["org"]["planCode"], "pilot")
        self.assertEqual(Organization.objects.get(id=self.oid).plan, "pilot")

    def test_invoice_reuse_and_cancel(self):
        first = post_json(self.client, reverse("api_billing_change"), {
            "orgId": self.oid, "plan": "pro",
        }).json()
        second = post_json(self.client, reverse("api_billing_change"), {
            "orgId": self.oid, "plan": "pro",
        }).json()
        self.assertEqual(first["redirect"], second["redirect"])
        self.assertEqual(
            Invoice.objects.filter(org_id=self.oid, status="open").count(), 1
        )
        invoice = Invoice.objects.get(org_id=self.oid, status="open")

        response = self.client.post(
            reverse("billing_checkout_cancel", args=[invoice.id]), follow=True
        )
        self.assertEqual(response.status_code, 200)
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, "canceled")
        self.assertEqual(Organization.objects.get(id=self.oid).plan, "pilot")

        response = self.client.post(
            reverse("billing_checkout_pay", args=[invoice.id]), follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Счёт отменён")
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, "canceled")
        self.assertEqual(Organization.objects.get(id=self.oid).plan, "pilot")

        response = post_json(self.client, reverse("api_billing_change"), {
            "orgId": self.oid, "plan": "pro",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            Invoice.objects.filter(org_id=self.oid, status="open").count(), 1
        )

    def test_checkout_access(self):
        invoice = Invoice.objects.create(
            org=Organization.objects.get(id=self.oid),
            number="PQ-TEST-0001",
            plan_code="pro",
            amount=2490,
            created_at="2026-12-10T00:00:00",
        )
        url = reverse("billing_checkout", args=[invoice.id])
        for nick in ("bill_teacher", "bill_outsider"):
            self.client.force_login(User.objects.get(nick=nick))
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response["Location"], reverse("tariffs"))
            response = self.client.post(
                reverse("billing_checkout_pay", args=[invoice.id])
            )
            self.assertEqual(response.status_code, 302)
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, "open")

        self.client.logout()
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])

    def test_org_update_syncs_subscription(self):
        response = self.client.patch(
            reverse("api_org", args=[self.oid]),
            data=json.dumps({"plan": "studio"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Organization.objects.get(id=self.oid).plan, "studio")
        self.assertEqual(Subscription.objects.get(org_id=self.oid).plan_code, "studio")

    def test_permissions_and_validation(self):
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("api_billing"), {"org": self.oid})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["canManage"])
        response = post_json(self.client, reverse("api_billing_change"), {
            "orgId": self.oid, "plan": "pro",
        })
        self.assertEqual(response.status_code, 403)

        self.client.force_login(self.outsider)
        response = self.client.get(reverse("api_billing"), {"org": self.oid})
        self.assertEqual(response.status_code, 403, response.content[:300])
        self.assertEqual(
            post_json(self.client, reverse("api_billing_change"), {
                "orgId": self.oid, "plan": "pro",
            }).status_code,
            403,
        )

        self.client.force_login(self.owner)
        self.assertEqual(
            post_json(self.client, reverse("api_billing_change"), {
                "orgId": self.oid, "plan": "nope",
            }).status_code,
            400,
        )
        self.assertEqual(
            post_json(self.client, reverse("api_billing_change"), {
                "orgId": 999999, "plan": "pro",
            }).status_code,
            403,
        )
        response = post_json(self.client, reverse("api_billing_change"), {
            "orgId": self.oid, "plan": "pro",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("redirect", response.json())

    def test_personal_org_is_free(self):
        self.client.get(reverse("api_orgs"))
        personal = Organization.objects.get(owner=self.owner, is_personal=True)
        response = post_json(self.client, reverse("api_billing_change"), {
            "orgId": personal.id, "plan": "pro",
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Organization.objects.get(id=personal.id).plan, "pilot")
        self.assertFalse(Invoice.objects.filter(org=personal).exists())


class PlaygroundApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("coder", "secret123")
        self.client.force_login(self.user)

    def test_snippets_roundtrip(self):
        response = self.client.get(reverse("api_examples"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["examples"])

        response = post_json(self.client, reverse("api_snippets"), {"title": "Тест", "code": "print(1)"})
        self.assertEqual(response.status_code, 200)
        snippet_id = response.json()["id"]
        self.assertTrue(Snippet.objects.filter(id=snippet_id, user=self.user).exists())

        response = self.client.get(reverse("api_snippets"))
        self.assertEqual(len(response.json()["snippets"]), 1)

        response = self.client.delete(reverse("api_snippet", args=[snippet_id]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Snippet.objects.filter(id=snippet_id).exists())


class AdminPanelTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("boss", "secret123")
        self.admin.is_staff = True
        self.admin.save(update_fields=["is_staff"])
        self.plain = User.objects.create_user("pupil", "secret123")

    def test_pages_require_admin(self):
        self.assertEqual(self.client.get(reverse("admin_index")).status_code, 302)
        self.client.force_login(self.plain)
        response = self.client.get(reverse("admin_index"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/dashboard/", response["Location"])
        self.client.force_login(self.admin)
        for name in ("admin_index", "admin_courses", "admin_lessons", "admin_constructor", "admin_moderation"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_api_requires_admin(self):
        self.assertEqual(self.client.get(reverse("api_admin_stats")).status_code, 401)
        self.client.force_login(self.plain)
        self.assertEqual(self.client.get(reverse("api_admin_stats")).status_code, 403)

    def test_dashboard_and_users(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("api_admin_stats"))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        for key in ("stats", "popular", "hardBlocks", "recentUsers", "raid"):
            self.assertIn(key, data)

        response = self.client.get(reverse("api_admin_users"))
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.json()["users"]), 2)

        response = self.client.patch(
            reverse("api_admin_user", args=[self.plain.id]),
            data=json.dumps({"xp": 77, "gold": 5, "isAdmin": True}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.plain.refresh_from_db()
        self.assertEqual(self.plain.xp, 77)
        self.assertEqual(self.plain.gold, 5)
        self.assertTrue(self.plain.is_admin)

    def test_course_and_lesson_crud(self):
        self.client.force_login(self.admin)
        response = post_json(self.client, reverse("api_admin_courses"), {
            "title": "Админ-курс", "icon": "🧪", "description": "тест",
            "difficulty": "MEDIUM", "requiredLevel": 2, "published": 1,
        })
        self.assertEqual(response.status_code, 200)
        course_id = response.json()["id"]
        self.assertTrue(Course.objects.filter(id=course_id, title="Админ-курс").exists())

        response = self.client.patch(
            reverse("api_admin_course", args=[course_id]),
            data=json.dumps({"title": "Админ-курс 2", "published": 0}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        course = Course.objects.get(id=course_id)
        self.assertEqual(course.title, "Админ-курс 2")
        self.assertFalse(course.published)

        response = post_json(self.client, reverse("api_admin_lessons"), {
            "title": "Урок админа", "courseId": course_id,
            "blocks": [{"type": "text", "data": {"content": "Привет"}}],
        })
        self.assertEqual(response.status_code, 200)
        lesson_id = response.json()["id"]
        lesson = Lesson.objects.get(id=lesson_id)
        self.assertEqual(lesson.blocks[0]["id"], "b1")

        response = self.client.get(reverse("api_admin_lesson", args=[lesson_id]))
        self.assertEqual(response.json()["lesson"]["title"], "Урок админа")

        response = self.client.patch(
            reverse("api_admin_lesson", args=[lesson_id]),
            data=json.dumps({"blocks": [{"type": "quiz_choice", "data": {"question": "2+2?"}}], "published": 0}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        lesson.refresh_from_db()
        self.assertEqual(lesson.blocks[0]["type"], "quiz_choice")
        self.assertFalse(lesson.published)

        response = post_json(self.client, reverse("api_admin_lesson_duplicate", args=[lesson_id]), {})
        self.assertEqual(response.status_code, 200)
        copy_id = response.json()["id"]
        copy = Lesson.objects.get(id=copy_id)
        self.assertIn("копия", copy.title)
        self.assertFalse(copy.published)

        response = self.client.get(reverse("api_admin_lessons"), {"courseId": course_id})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["lessons"]), 2)

        response = self.client.delete(reverse("api_admin_lesson", args=[copy_id]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Lesson.objects.filter(id=copy_id).exists())

        response = self.client.delete(reverse("api_admin_course", args=[course_id]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["deletedLessons"], 1)
        self.assertFalse(Course.objects.filter(id=course_id).exists())

    def test_export_import(self):
        self.client.force_login(self.admin)
        course = Course.objects.create(
            slug="export-course", title="Экспорт", icon="📦", description="",
            difficulty="EASY", order_idx=1, published=True, visibility="public",
        )
        Lesson.objects.create(
            course=course, slug="export-lesson", title="Урок экспорта", icon="📖",
            description="", difficulty="EASY", order_idx=1,
            blocks=[{"id": "b1", "type": "text", "data": {"content": "hi"}}], published=True,
        )
        response = self.client.get(reverse("api_admin_export"))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(any(c["id"] == course.id for c in data["courses"]))
        self.assertTrue(any(l["course_id"] == course.id for l in data["lessons"]))

        response = post_json(self.client, reverse("api_admin_import"), {
            "course": {"id": course.id},
            "lessons": [{"title": "Импорт-урок", "blocks": [{"type": "text", "data": {"content": "ok"}}]}],
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["courseId"], course.id)
        self.assertEqual(len(response.json()["lessonIds"]), 1)
        self.assertTrue(Lesson.objects.filter(course=course, title="Импорт-урок").exists())

    def test_moderation_and_classrooms(self):
        self.client.force_login(self.admin)
        comment = Comment.objects.create(
            user=self.plain, target_kind="lesson", target_id="1", body="спам",
            created_at="2026-01-01T00:00:00",
        )
        report = Report.objects.create(
            user=self.plain, target_kind="comment", target_id=str(comment.id),
            reason="спам", status="open", created_at="2026-01-01T00:00:00",
        )
        response = self.client.get(reverse("api_admin_reports"))
        self.assertEqual(len(response.json()["reports"]), 1)

        response = post_json(self.client, reverse("api_admin_moderate", args=[report.id]), {"action": "hide"})
        self.assertEqual(response.status_code, 200)
        report.refresh_from_db()
        comment.refresh_from_db()
        self.assertEqual(report.status, "hidden")
        self.assertTrue(comment.hidden)

        project = Project.objects.create(
            slug="admin-project", title="Проект", icon="🧩", level="EASY",
            description="", order_idx=1, published=True,
        )
        submission = ProjectSubmission.objects.create(
            user=self.plain, project=project, code="print(1)", status="review",
            score=0, feedback="", checks=[], created_at="2026-01-01T00:00:00",
            updated_at="2026-01-01T00:00:00",
        )
        response = self.client.get(reverse("api_admin_submissions"))
        self.assertEqual(len(response.json()["submissions"]), 1)
        response = self.client.patch(
            reverse("api_admin_submission", args=[submission.id]),
            data=json.dumps({"status": "accepted", "score": 100, "feedback": "ок"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        submission.refresh_from_db()
        self.assertEqual(submission.status, "accepted")
        self.assertEqual(submission.score, 100)
        self.assertEqual(submission.feedback, "ок")

        classroom = Classroom.objects.create(
            owner=self.admin, name="Класс админа", subject="python",
            code="ADMIN1", created_at="2026-01-01T00:00:00",
        )
        response = self.client.get(reverse("api_admin_classrooms"))
        self.assertEqual(len(response.json()["classrooms"]), 1)
        response = self.client.delete(reverse("api_admin_classroom", args=[classroom.id]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Classroom.objects.filter(id=classroom.id).exists())


class TeacherDashboardTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user("dash_teacher", "secret123")
        self.student = User.objects.create_user("dash_student", "secret123")
        self.outsider = User.objects.create_user("dash_outsider", "secret123")
        course = Course.objects.create(
            slug="dash-course", title="Курс аналитики", icon="📊", description="",
            difficulty="EASY", order_idx=1, published=True, visibility="public",
        )
        self.lesson1 = Lesson.objects.create(
            course=course, slug="dash-1", title="Урок 1", icon="📖", description="",
            difficulty="EASY", order_idx=1, blocks=[], published=True,
        )
        self.lesson2 = Lesson.objects.create(
            course=course, slug="dash-2", title="Урок 2", icon="📖", description="",
            difficulty="EASY", order_idx=2, blocks=[], published=True,
        )
        self.classroom = Classroom.objects.create(
            owner=self.teacher, name="Аналитика 9А", subject="ege",
            code="ANAL01", created_at="2026-01-01T00:00:00",
        )
        ClassroomMember.objects.create(
            classroom=self.classroom, user=self.student,
            joined_at="2026-01-01T00:00:00",
        )
        ClassroomAssignment.objects.create(
            classroom=self.classroom, kind="course", ref=str(course.id),
            title="Курс аналитики", target=1, created_at="2026-01-01T00:00:00",
        )
        ClassroomAssignment.objects.create(
            classroom=self.classroom, kind="exam", ref="1",
            title="Задание 1", target=2, created_at="2026-01-01T00:00:00",
        )
        Progress.objects.create(user=self.student, lesson=self.lesson1, completed=True)
        ExamAttempt.objects.create(
            user=self.student, ege=1, correct=True, created_at="2026-02-01T10:00:00",
        )
        ExamAttempt.objects.create(
            user=self.student, ege=1, correct=False, created_at="2026-02-01T10:05:00",
        )
        ExamAttempt.objects.create(
            user=self.student, ege=2, correct=False, created_at="2026-02-02T10:00:00",
        )
        homework = Homework.objects.create(
            classroom=self.classroom, title="Списки", description="",
            due_at="2099-01-01", max_score=50, created_by=self.teacher,
            created_at="2026-02-03T10:00:00",
        )
        self.submission = HomeworkSubmission.objects.create(
            homework=homework, user=self.student, body="print(1)",
            status="submitted", created_at="2026-02-04T10:00:00",
        )

    def test_guest_and_non_teacher(self):
        self.assertEqual(self.client.get(reverse("api_teacher")).status_code, 401)
        self.client.force_login(self.outsider)
        data = self.client.get(reverse("api_teacher")).json()
        self.assertFalse(data["canTeach"])
        self.assertEqual(data["students"], [])
        self.client.force_login(self.student)
        self.assertFalse(self.client.get(reverse("api_teacher")).json()["canTeach"])

    def test_overview_payload(self):
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("api_teacher"))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["canTeach"])
        self.assertEqual(data["stats"]["classes"], 1)
        self.assertEqual(data["stats"]["students"], 1)
        self.assertEqual(data["stats"]["assignments"], 2)
        self.assertEqual(data["stats"]["done"], 0)
        self.assertEqual(data["stats"]["total"], 2)
        self.assertEqual(data["stats"]["avgPct"], 50)
        self.assertEqual(data["stats"]["toReview"], 1)

        student = data["students"][0]
        self.assertEqual(student["nick"], "dash_student")
        self.assertEqual(student["classes"], ["Аналитика 9А"])
        self.assertEqual(student["pct"], 50)
        self.assertEqual(student["done"], 0)
        self.assertEqual(student["total"], 2)
        self.assertEqual(student["attempts"], 3)
        self.assertEqual(student["correct"], 1)

        self.assertEqual([t["ege"] for t in data["topics"]], [2, 1])
        self.assertEqual(data["topics"][0]["pct"], 0)
        self.assertEqual(data["topics"][1]["attempts"], 2)

        self.assertEqual(len(data["review"]), 1)
        review = data["review"][0]
        self.assertEqual(review["user"]["nick"], "dash_student")
        self.assertEqual(review["homeworkTitle"], "Списки")
        self.assertIn(f"class={self.classroom.id}", review["url"])
        self.assertIn(f"sub={self.submission.id}", review["url"])

    def test_csv_export(self):
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("api_teacher_export"), {"kind": "students"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])
        self.assertIn("attachment", response["Content-Disposition"])
        text = response.content.decode("utf-8-sig")
        self.assertIn("Ученик", text)
        self.assertIn("dash_student", text)
        self.assertIn("Аналитика 9А", text)

        response = self.client.get(reverse("api_teacher_export"), {"kind": "topics"})
        text = response.content.decode("utf-8-sig")
        self.assertIn("Номер", text)
        self.assertIn("Задание", text)

    def test_archived_class_hidden(self):
        self.client.force_login(self.teacher)
        self.classroom.archived = True
        self.classroom.save(update_fields=["archived"])
        data = self.client.get(reverse("api_teacher")).json()
        self.assertFalse(data["canTeach"])

    def test_page_opens(self):
        self.assertEqual(self.client.get(reverse("teacher")).status_code, 200)
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("teacher")).status_code, 200)


class LessonTeachingTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user("teach_teacher", "secret123")
        self.student = User.objects.create_user("teach_student", "secret123")
        self.outsider = User.objects.create_user("teach_outsider", "secret123")
        self.course = Course.objects.create(
            slug="teach-course", title="Курс для урока", icon="📘", description="",
            difficulty="EASY", order_idx=1, published=True, visibility="public",
        )
        self.lesson = Lesson.objects.create(
            course=self.course, slug="teach-1", title="Списки и срезы", icon="📖",
            description="", difficulty="EASY", order_idx=1, published=True,
            blocks=[
                {"id": "b1", "type": "heading",
                 "data": {"chapter": "ШАГ 1", "title": "Списки", "icon": "📌"}},
                {"id": "b2", "type": "text",
                 "data": {"content": "<p>Список — изменяемая последовательность.</p>"}},
                {"id": "b3", "type": "quiz_choice",
                 "data": {"question": "Сколько элементов?", "options": ["1", "2"],
                          "correctIdx": 1, "successMsg": "Верно", "errorMsg": "Нет"}},
                {"id": "b4", "type": "quiz_input",
                 "data": {"question": "Введи ответ", "answer": "42", "accept": ["42"],
                          "hint": "Подсказка", "successMsg": "Верно", "errorMsg": "Нет"}},
            ],
        )
        self.classroom = Classroom.objects.create(
            owner=self.teacher, name="Урок 9Б", subject="python",
            code="TEACH01", created_at="2026-02-01T10:00:00",
        )
        ClassroomMember.objects.create(
            classroom=self.classroom, user=self.student,
            joined_at="2026-02-01T10:00:00",
        )

    def test_lesson_assignment_and_progress(self):
        self.client.force_login(self.teacher)
        response = post_json(
            self.client,
            reverse("api_classroom_assignment_add", args=[self.classroom.id]),
            {"kind": "lesson", "ref": self.lesson.id, "dueAt": "2099-01-01"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["title"], "Списки и срезы")

        detail = self.client.get(
            reverse("api_classroom", args=[self.classroom.id])
        ).json()
        assignment = detail["assignments"][0]
        self.assertEqual(assignment["kind"], "lesson")
        self.assertEqual(assignment["kindLabel"], "Урок")
        progress = detail["members"][0]["progress"][0]
        self.assertEqual(progress["status"], "active")
        self.assertEqual(progress["total"], 1)
        self.assertEqual(progress["pct"], 0)
        self.assertEqual(progress["href"], f"/lessons/{self.lesson.id}/")

        Progress.objects.create(user=self.student, lesson=self.lesson, completed=True)
        detail = self.client.get(
            reverse("api_classroom", args=[self.classroom.id])
        ).json()
        progress = detail["members"][0]["progress"][0]
        self.assertEqual(progress["status"], "done")
        self.assertEqual(progress["pct"], 100)

        options = self.client.get(reverse("api_classrooms_options")).json()
        self.assertTrue(any(l["id"] == self.lesson.id for l in options["lessons"]))

        duplicate = post_json(
            self.client,
            reverse("api_classroom_assignment_add", args=[self.classroom.id]),
            {"kind": "lesson", "ref": self.lesson.id},
        )
        self.assertEqual(duplicate.status_code, 400)

    def test_teach_page_access_and_content(self):
        url = reverse("lesson_teach", args=[self.lesson.id])
        guest = self.client.get(url)
        self.assertEqual(guest.status_code, 302)
        self.assertIn("/login/", guest["Location"])

        self.client.force_login(self.outsider)
        self.assertEqual(self.client.get(url).status_code, 403)

        self.client.force_login(self.student)
        self.assertEqual(self.client.get(url).status_code, 403)

        self.client.force_login(self.teacher)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertIn("Списки и срезы", html)
        self.assertIn("Сколько элементов?", html)
        self.assertIn("Показать ответы", html)
        self.assertIn('class="teach-page"', html)

        self.client.force_login(self.outsider)
        self.course.owner = self.outsider
        self.course.save(update_fields=["owner"])
        self.assertEqual(self.client.get(url).status_code, 200)
