from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand

from bookings.services import book
from schedule.models import Discipline, Slot, TemplateSlot

try:
    from schedule.services import generate_slots
except ImportError:
    generate_slots = None

DISCIPLINES = [
    ("Основы алгоритмизации", 1),
    ("Математический анализ", 1),
    ("Базы данных", 2),
    ("ООП", 2),
    ("Теория вероятностей", 2),
    ("Веб-разработка", 3),
]

WEEK_TEMPLATE = [
    (0, 2, "Базы данных"),
    (1, 3, "ООП"),
    (2, 2, "Теория вероятностей"),
    (3, 1, "Основы алгоритмизации"),
    (4, 2, "Базы данных"),
]


class Command(BaseCommand):
    help = "Заливает тестовые данные для проверки очередей и расписания"

    def handle(self, *args, **options):
        User = get_user_model()

        discs = {}
        for name, course in DISCIPLINES:
            discs[name], _ = Discipline.objects.get_or_create(name=name, course=course)

        teacher, _ = User.objects.get_or_create(
            username="teacher",
            defaults={
                "role": "teacher",
                "email": "teacher@example.com",
                "last_name": "Тестова",
                "first_name": "Ирина",
                "patronymic": "Николаевна",
            },
        )
        teacher.role = "teacher"
        teacher.set_password("teacher12345")
        teacher.save()

        students = []
        for i in range(1, 6):
            student, _ = User.objects.get_or_create(
                username=f"2026{i:04d}",
                defaults={
                    "role": "student",
                    "email": f"student{i}@example.com",
                    "last_name": f"Студентов_{i}",
                    "first_name": "Иван",
                    "course": 2 if i <= 3 else 1,
                    "group": "11",
                    "telegram": f"student_{i}_tg",
                },
            )
            student.role = "student"
            student.course = 2 if i <= 3 else 1
            student.group = "11"
            student.telegram = f"student_{i}_tg"
            student.set_password("student12345")
            student.save()
            students.append(student)

        for weekday, pair_number, disc_name in WEEK_TEMPLATE:
            TemplateSlot.objects.update_or_create(
                teacher=teacher,
                weekday=weekday,
                pair_number=pair_number,
                defaults={
                    "discipline": discs[disc_name],
                    "capacity": 25,
                },
            )

        if generate_slots is not None:
            generate_slots(weeks=2)

        first_slot = (
            Slot.objects.filter(teacher=teacher, is_cancelled=False)
            .order_by("date", "pair_number")
            .first()
        )
        if first_slot:
            for student in students[:3]:
                try:
                    book(student, first_slot.pk, discs["Базы данных"], "Лабораторная 1")
                except ValidationError:
                    pass

        self.stdout.write(
            self.style.SUCCESS("Готово: teacher / teacher12345 и 20260001 / student12345")
        )