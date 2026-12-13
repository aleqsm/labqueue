from django.db import models

# Create your models here.
from django.conf import settings
from django.db import models
from django.utils import timezone
from schedule.models import Discipline, Slot


class Booking(models.Model):
    class Kind(models.TextChoices):
        SUBMIT = "submit", "Сдача"
        CONSULT = "consult", "Консультация"

    slot = models.ForeignKey(Slot, on_delete=models.CASCADE, related_name="bookings")
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    discipline = models.ForeignKey(Discipline, on_delete=models.CASCADE)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.SUBMIT)
    task = models.CharField(max_length=200)
    is_cancelled = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)