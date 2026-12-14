from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from bookings.models import Booking
from bookings.services import active_count, book, cancel_booking, slot_limit, update_booking
from schedule.models import MAX_CAPACITY, Discipline, Slot

User = get_user_model()


class BookingRulesTestCase(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.future_date = self.today + timedelta(days=3)
        self.past_date = self.today - timedelta(days=1)

        self.disc_db_c2 = Discipline.objects.create(name="Базы данных", course=2)
        self.disc_oop_c2 = Discipline.objects.create(name="ООП", course=2)
        self.disc_algo_c1 = Discipline.objects.create(name="Алгоритмы", course=1)

        self.teacher = User.objects.create_user(
            username="prep1",
            password="password123",
            role="teacher",
            last_name="Иванов",
            first_name="Пётр",
        )
        self.student_c2 = User.objects.create_user(
            username="stud_c2",
            password="password123",
            role="student",
            course=2,
            group="201",
            telegram="stud_c2_tg",
            last_name="Смирнов",
            first_name="Алексей",
        )
        self.other_student_c2 = User.objects.create_user(
            username="stud_c2_b",
            password="password123",
            role="student",
            course=2,
            group="201",
            telegram="stud_c2_b_tg",
            last_name="Петров",
            first_name="Никита",
        )
        self.student_c1 = User.objects.create_user(
            username="stud_c1",
            password="password123",
            role="student",
            course=1,
            group="101",
            last_name="Кузнецов",
            first_name="Макар",
        )

        self.slot = Slot.objects.create(
            teacher=self.teacher,
            pair_number=2,
            discipline=self.disc_db_c2,
            capacity=MAX_CAPACITY,
            date=self.future_date,
            is_cancelled=False,
        )

    def test_book_submit_and_consult_kinds(self):
        b_submit = book(self.student_c2, self.slot.pk, self.disc_db_c2, "ЛР 1")
        b_consult = book(self.student_c2, self.slot.pk, self.disc_oop_c2, "Вопрос по наследованию")

        self.assertEqual(b_submit.kind, Booking.Kind.SUBMIT)
        self.assertEqual(b_consult.kind, Booking.Kind.CONSULT)
        self.assertEqual(active_count(self.slot), 2)

    def test_reject_wrong_course(self):
        with self.assertRaises(ValidationError):
            book(self.student_c1, self.slot.pk, self.disc_db_c2, "ЛР 1")

    def test_reject_duplicate_active_booking(self):
        book(self.student_c2, self.slot.pk, self.disc_db_c2, "ЛР 1")
        with self.assertRaises(ValidationError):
            book(self.student_c2, self.slot.pk, self.disc_db_c2, "ЛР 1 повторно")

    def test_reject_when_slot_full(self):
        small_slot = Slot.objects.create(
            teacher=self.teacher,
            pair_number=4,
            discipline=self.disc_db_c2,
            capacity=1,
            date=self.future_date,
        )
        book(self.student_c2, small_slot.pk, self.disc_db_c2, "Первый")
        with self.assertRaises(ValidationError):
            book(self.other_student_c2, small_slot.pk, self.disc_db_c2, "Второй")    

    def test_capacity_capped_at_max_capacity_even_if_higher(self):
        over_capacity_slot = Slot.objects.create(
            teacher=self.teacher,
            pair_number=3,
            discipline=self.disc_db_c2,
            capacity=100,
            date=self.future_date,
        )
        self.assertEqual(slot_limit(over_capacity_slot), MAX_CAPACITY)

        for idx in range(MAX_CAPACITY):
            st = User.objects.create_user(
                username=f"cap_student_{idx}",
                password="password123",
                role="student",
                course=2,
            )
            book(st, over_capacity_slot.pk, self.disc_db_c2, f"Работа {idx}")

        self.assertEqual(active_count(over_capacity_slot), MAX_CAPACITY)
        with self.assertRaises(ValidationError):
            book(self.student_c2, over_capacity_slot.pk, self.disc_db_c2, "26-й студент")

    def test_reject_cancelled_or_past_slot(self):
        cancelled_slot = Slot.objects.create(
            teacher=self.teacher,
            pair_number=1,
            discipline=self.disc_db_c2,
            capacity=10,
            date=self.future_date,
            is_cancelled=True,
        )
        past_slot = Slot.objects.create(
            teacher=self.teacher,
            pair_number=1,
            discipline=self.disc_db_c2,
            capacity=10,
            date=self.past_date,
            is_cancelled=False,
        )

        with self.assertRaises(ValidationError):
            book(self.student_c2, cancelled_slot.pk, self.disc_db_c2, "ЛР 1")
        with self.assertRaises(ValidationError):
            book(self.student_c2, past_slot.pk, self.disc_db_c2, "ЛР 1")

    def test_reject_teacher_booking(self):
        with self.assertRaises(ValidationError):
            book(self.teacher, self.slot.pk, self.disc_db_c2, "Проверка")

    def test_rebook_after_cancel_moves_to_end_without_duplicate(self):
        first = book(self.student_c2, self.slot.pk, self.disc_db_c2, "Первая попытка")
        book(self.other_student_c2, self.slot.pk, self.disc_db_c2, "Второй студент")
        cancel_booking(first, self.student_c2)

        first.refresh_from_db()
        self.assertTrue(first.is_cancelled)

        rebooked = book(self.student_c2, self.slot.pk, self.disc_db_c2, "Новая попытка")
        self.assertEqual(rebooked.pk, first.pk)
        self.assertFalse(rebooked.is_cancelled)
        self.assertEqual(
            Booking.objects.filter(slot=self.slot, student=self.student_c2, discipline=self.disc_db_c2).count(),
            1,
        )
        ordered_ids = list(
            self.slot.bookings.filter(is_cancelled=False).order_by("created_at", "id").values_list("id", flat=True)
        )
        self.assertEqual(ordered_ids[-1], first.pk)

    def test_cannot_cancel_or_edit_other_student_booking(self):
        b = book(self.student_c2, self.slot.pk, self.disc_db_c2, "Моя задача")

        with self.assertRaises(PermissionDenied):
            cancel_booking(b, self.other_student_c2)

        with self.assertRaises(PermissionDenied):
            update_booking(b, self.other_student_c2, self.disc_oop_c2, "Чужая правка")

    def test_update_booking_changes_kind_and_task(self):
        b = book(self.student_c2, self.slot.pk, self.disc_db_c2, "ЛР 1")
        self.assertEqual(b.kind, Booking.Kind.SUBMIT)

        updated = update_booking(b, self.student_c2, self.disc_oop_c2, "Вопросы по ООП")
        self.assertEqual(updated.kind, Booking.Kind.CONSULT)
        self.assertEqual(updated.task, "Вопросы по ООП")

    def test_slot_detail_view_renders_for_logged_in_user(self):
        book(self.student_c2, self.slot.pk, self.disc_db_c2, "Сдача ЛР 2")
        self.client.force_login(self.student_c2)
        response = self.client.get(reverse("slot_detail", kwargs={"pk": self.slot.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Сдача ЛР 2")