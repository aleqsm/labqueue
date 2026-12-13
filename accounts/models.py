from django.db import models

# Create your models here.
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", "Студент"
        TEACHER = "teacher", "Преподаватель"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    patronymic = models.CharField(max_length=150, blank=True)
    course = models.PositiveSmallIntegerField(null=True, blank=True)
    group = models.CharField(max_length=32, blank=True)
    telegram = models.CharField(max_length=64, blank=True)

    def __str__(self):
        return " ".join(p for p in (self.last_name, self.first_name) if p) or self.username

    @property
    def full_name(self):
        return " ".join(p for p in (self.last_name, self.first_name, self.patronymic) if p)