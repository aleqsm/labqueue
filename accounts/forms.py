from django import forms
from django.contrib.auth.forms import UserCreationForm

from .mixins import BootstrapFormMixin
from .models import User


class StudentSignUpForm(BootstrapFormMixin, UserCreationForm):
    email = forms.EmailField(required=True, label="Email")
    last_name = forms.CharField(required=True, max_length=150, label="Фамилия")
    first_name = forms.CharField(required=True, max_length=150, label="Имя")
    patronymic = forms.CharField(required=False, max_length=150, label="Отчество")
    course = forms.IntegerField(min_value=1, max_value=6, required=True, label="Курс")
    group = forms.CharField(required=True, max_length=32, label="Группа")
    telegram = forms.CharField(
        required=False,
        max_length=64,
        label="Telegram",
        help_text="Например: @username",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "username",
            "email",
            "last_name",
            "first_name",
            "patronymic",
            "course",
            "group",
            "telegram",
        )

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.STUDENT
        if commit:
            user.save()
        return user