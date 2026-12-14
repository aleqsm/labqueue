from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from bookings.models import Booking
from schedule.models import MAX_CAPACITY, Slot


def slot_limit(slot: Slot) -> int:
    """Фактический потолок мест на паре (не больше MAX_CAPACITY = 25)."""
    return min(slot.capacity, MAX_CAPACITY)


def active_count(slot: Slot) -> int:
    """Количество активных (неотменённых) записей на пару."""
    return slot.bookings.filter(is_cancelled=False).count()


def _resolve_kind(slot: Slot, discipline) -> str:
    """Если дисциплина совпадает с основной парой — сдача, иначе консультация."""
    if slot.discipline_id == discipline.id:
        return Booking.Kind.SUBMIT
    return Booking.Kind.CONSULT


@transaction.atomic
def book(student, slot_id: int, discipline, task: str) -> Booking:
    """Записывает студента на пару с проверкой правил и блокировкой слота."""
    if getattr(student, "role", None) != "student":
        raise ValidationError("Записываться на пары могут только студенты.")

    slot = Slot.objects.select_for_update().select_related("discipline").get(pk=slot_id)

    if slot.is_cancelled:
        raise ValidationError("Пара отменена преподавателем.")

    if slot.date < timezone.localdate():
        raise ValidationError("Нельзя записаться на прошедшую пару.")

    if discipline.course != student.course:
        raise ValidationError("Дисциплина не соответствует курсу студента.")

    task_clean = (task or "").strip()
    if not task_clean:
        raise ValidationError("Укажите, что именно сдаёте или по какому вопросу нужна консультация.")

    duplicate_exists = Booking.objects.filter(
        slot=slot,
        student=student,
        discipline=discipline,
        is_cancelled=False,
    ).exists()
    if duplicate_exists:
        raise ValidationError("У вас уже есть активная запись по этой дисциплине на эту пару.")

    if active_count(slot) >= slot_limit(slot):
        raise ValidationError("На этой паре уже заняты все доступные места.")

    kind = _resolve_kind(slot, discipline)
    now = timezone.now()

    existing_cancelled = Booking.objects.filter(
        slot=slot,
        student=student,
        discipline=discipline,
        is_cancelled=True,
    ).first()

    if existing_cancelled:
        existing_cancelled.is_cancelled = False
        existing_cancelled.kind = kind
        existing_cancelled.task = task_clean
        existing_cancelled.created_at = now
        existing_cancelled.save(update_fields=["is_cancelled", "kind", "task", "created_at"])
        return existing_cancelled

    return Booking.objects.create(
        slot=slot,
        student=student,
        discipline=discipline,
        kind=kind,
        task=task_clean,
        is_cancelled=False,
        created_at=now,
    )


@transaction.atomic
def cancel_booking(booking: Booking, user) -> Booking:
    """Отменяет запись студента на предстоящей неотменённой паре."""
    locked_booking = Booking.objects.select_for_update().select_related("slot").get(pk=booking.pk)

    if locked_booking.student_id != user.id:
        raise PermissionDenied("Нельзя отменить чужую запись.")

    if locked_booking.slot.is_cancelled or locked_booking.slot.date < timezone.localdate():
        raise ValidationError("Изменять записи можно только на предстоящих открытых парах.")

    locked_booking.is_cancelled = True
    locked_booking.save(update_fields=["is_cancelled"])
    return locked_booking


@transaction.atomic
def update_booking(booking: Booking, user, discipline, task: str) -> Booking:
    """Обновляет дисциплину и задачу активной записи студента."""
    locked_booking = (
        Booking.objects.select_for_update()
        .select_related("slot", "slot__discipline", "student")
        .get(pk=booking.pk)
    )

    if locked_booking.student_id != user.id:
        raise PermissionDenied("Нельзя редактировать чужую запись.")

    if locked_booking.is_cancelled:
        raise ValidationError("Отменённую запись нельзя отредактировать.")

    if locked_booking.slot.is_cancelled or locked_booking.slot.date < timezone.localdate():
        raise ValidationError("Изменять записи можно только на предстоящих открытых парах.")

    if discipline.course != locked_booking.student.course:
        raise ValidationError("Дисциплина не соответствует курсу студента.")

    task_clean = (task or "").strip()
    if not task_clean:
        raise ValidationError("Укажите тему сдачи или консультации.")

    conflict = (
        Booking.objects.filter(
            slot=locked_booking.slot,
            student=locked_booking.student,
            discipline=discipline,
            is_cancelled=False,
        )
        .exclude(pk=locked_booking.pk)
        .exists()
    )
    if conflict:
        raise ValidationError("У вас уже есть другая активная запись по этой дисциплине на эту пару.")

    other_cancelled = (
        Booking.objects.filter(
            slot=locked_booking.slot,
            student=locked_booking.student,
            discipline=discipline,
            is_cancelled=True,
        )
        .exclude(pk=locked_booking.pk)
        .first()
    )
    if other_cancelled:
        other_cancelled.delete()

    locked_booking.discipline = discipline
    locked_booking.task = task_clean
    locked_booking.kind = _resolve_kind(locked_booking.slot, discipline)
    locked_booking.save(update_fields=["discipline", "task", "kind"])
    return locked_booking