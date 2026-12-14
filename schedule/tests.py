from datetime import timedelta
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from .models import Discipline, Slot, TemplateSlot
from .services import generate_slots


class ScheduleTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(
            username="teacher1",
            password="password123",
            role=User.Role.TEACHER,
        )
        self.student = User.objects.create_user(
            username="student1",
            password="password123",
            role=User.Role.STUDENT,
        )
        self.discipline = Discipline.objects.create(name="Базы данных", course=2)

        today = timezone.localdate()
        monday = today - timedelta(days=today.weekday())
        self.test_date = monday
        TemplateSlot.objects.create(
            teacher=self.teacher,
            weekday=0,
            pair_number=1,
            discipline=self.discipline,
            capacity=10,
        )

    def test_generate_slots_no_duplicates(self):
        first_created = generate_slots(weeks=2)
        self.assertGreaterEqual(first_created, 2)
        count_after_first = Slot.objects.count()

        second_created = generate_slots(weeks=2)
        self.assertEqual(second_created, 0)
        self.assertEqual(Slot.objects.count(), count_after_first)

    def test_student_forbidden_on_teacher_views(self):
        self.client.force_login(self.student)
        for url_name in [
            "schedule:template_list",
            "schedule:template_create",
            "schedule:teacher_slots",
            "schedule:teacher_bookings",
        ]:
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 403)