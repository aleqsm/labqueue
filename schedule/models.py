from django.db import models

# Create your models here.
from django.core.validators import MaxValueValidator, MinValueValidator

MAX_CAPACITY = 25
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

MAX_CAPACITY = 25


class Discipline(models.Model):
    name = models.CharField(max_length=150)
    course = models.PositiveSmallIntegerField()

    def __str__(self):
        return f"{self.name} ({self.course} курс)"


class BaseSlot(models.Model):
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="%(class)ss",
    )
    pair_number = models.PositiveSmallIntegerField()
    discipline = models.ForeignKey(Discipline, on_delete=models.CASCADE)
    capacity = models.PositiveSmallIntegerField(
        default=MAX_CAPACITY,
        validators=[MinValueValidator(1), MaxValueValidator(MAX_CAPACITY)],
    )

    class Meta:
        abstract = True


class TemplateSlot(BaseSlot):
    weekday = models.PositiveSmallIntegerField()


class Slot(BaseSlot):
    date = models.DateField()
    is_cancelled = models.BooleanField(default=False)