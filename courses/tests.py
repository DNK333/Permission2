import json

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.urls import reverse

from .models import Course
from .signals import GROUP_PERMISSIONS


class CoursePermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student_group = Group.objects.get(name="Students")
        cls.teacher_group = Group.objects.get(name="Teachers")
        cls.admin_group = Group.objects.get(name="Administrators")

        cls.unprivileged = cls._make_user("unprivileged")
        cls.student = cls._make_user("student")
        cls.teacher = cls._make_user("teacher")
        cls.administrator = cls._make_user("administrator")

        cls.student.groups.add(cls.student_group)
        cls.teacher.groups.add(cls.teacher_group)
        cls.administrator.groups.add(cls.admin_group)

        cls.course = Course.objects.create(title="Django basics", description="Intro")

    @staticmethod
    def _make_user(username):
        from django.contrib.auth import get_user_model

        return get_user_model().objects.create_user(username=username, password="test-pass")

    def _request(self, user, method, url, data=None):
        self.client.force_login(user)
        request = getattr(self.client, method)
        if data is not None:
            return request(url, data=json.dumps(data), content_type="application/json")
        return request(url)

    def test_default_permissions_are_created_and_groups_receive_expected_permissions(self):
        content_type = ContentType.objects.get_for_model(Course)
        permissions = {
            permission.codename
            for permission in Permission.objects.filter(content_type=content_type)
        }
        self.assertTrue(
            {"view_course", "add_course", "change_course", "delete_course"}.issubset(permissions)
        )

        for group, codenames in (
            (self.student_group, GROUP_PERMISSIONS["Students"]),
            (self.teacher_group, GROUP_PERMISSIONS["Teachers"]),
            (self.admin_group, GROUP_PERMISSIONS["Administrators"]),
        ):
            self.assertEqual(
                set(group.permissions.values_list("codename", flat=True)),
                set(codenames),
            )

    def test_group_permissions_are_applied_by_has_perm(self):
        self.assertFalse(self.unprivileged.has_perm("courses.view_course"))
        self.assertTrue(self.student.has_perm("courses.view_course"))
        self.assertFalse(self.student.has_perm("courses.add_course"))
        self.assertTrue(self.teacher.has_perm("courses.add_course"))
        self.assertTrue(self.teacher.has_perm("courses.change_course"))
        self.assertFalse(self.teacher.has_perm("courses.delete_course"))
        for action in ("view", "add", "change", "delete"):
            self.assertTrue(self.administrator.has_perm(f"courses.{action}_course"))

    def test_user_without_permissions_gets_403_for_every_action(self):
        collection = reverse("courses:course-list")
        detail = reverse("courses:course-detail", args=[self.course.pk])

        self.assertEqual(self._request(self.unprivileged, "get", collection).status_code, 403)
        self.assertEqual(self._request(self.unprivileged, "post", collection, {"title": "New"}).status_code, 403)
        self.assertEqual(self._request(self.unprivileged, "patch", detail, {"title": "Changed"}).status_code, 403)
        self.assertEqual(self._request(self.unprivileged, "delete", detail).status_code, 403)

    def test_student_can_read_but_cannot_write(self):
        collection = reverse("courses:course-list")
        detail = reverse("courses:course-detail", args=[self.course.pk])

        response = self._request(self.student, "get", collection)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(self._request(self.student, "post", collection, {"title": "New"}).status_code, 403)
        self.assertEqual(self._request(self.student, "patch", detail, {"title": "Changed"}).status_code, 403)
        self.assertEqual(self._request(self.student, "delete", detail).status_code, 403)

    def test_teacher_can_create_and_update_but_cannot_delete(self):
        collection = reverse("courses:course-list")
        response = self._request(
            self.teacher,
            "post",
            collection,
            {"title": "Advanced Django", "description": "More"},
        )
        self.assertEqual(response.status_code, 201)
        created_course_id = response.json()["id"]

        detail = reverse("courses:course-detail", args=[created_course_id])
        response = self._request(self.teacher, "patch", detail, {"title": "Advanced Django 2"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["title"], "Advanced Django 2")
        self.assertEqual(self._request(self.teacher, "delete", detail).status_code, 403)

    def test_administrator_can_create_read_update_and_delete(self):
        collection = reverse("courses:course-list")
        response = self._request(self.administrator, "post", collection, {"title": "Admin course"})
        self.assertEqual(response.status_code, 201)

        detail = reverse("courses:course-detail", args=[response.json()["id"]])
        self.assertEqual(self._request(self.administrator, "get", detail).status_code, 200)
        self.assertEqual(
            self._request(self.administrator, "put", detail, {"title": "Updated"}).status_code,
            200,
        )
        self.assertEqual(self._request(self.administrator, "delete", detail).status_code, 204)

    def test_anonymous_user_is_denied(self):
        response = self.client.get(reverse("courses:course-list"))
        self.assertEqual(response.status_code, 403)
