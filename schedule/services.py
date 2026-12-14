from datetime import timedelta
from django.utils import timezone
from .models import Slot, TemplateSlot


def generate_slots(weeks: int = 2) -> int:
    today = timezone.localdate()
    monday = today - timedelta(days=today.weekday())
    templates = list(TemplateSlot.objects.select_related("teacher", "discipline"))

    created_count = 0
    for week_idx in range(weeks):
        week_start = monday + timedelta(weeks=week_idx)
        for tpl in templates:
            slot_date = week_start + timedelta(days=tpl.weekday)
            _, created = Slot.objects.get_or_create(
                teacher=tpl.teacher,
                date=slot_date,
                pair_number=tpl.pair_number,
                defaults={
                    "discipline": tpl.discipline,
                    "capacity": tpl.capacity,
                    "is_cancelled": False,
                },
            )
            if created:
                created_count += 1

    return created_count