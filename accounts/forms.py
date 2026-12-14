from django import forms
from django.contrib.auth.forms import UserCreationForm

from accounts.mixins import BootstrapFormMixin
from .models import User


class StudentSignUpForm(BootstrapFormMixin, UserCreationForm):
    email = forms.EmailField(required=True, label="Email")
    last_name = forms.CharField(required=True, label="Фамилия")
    first_name = forms.CharField(required=True, label="Имя")
    patronymic = forms.CharField(required=False, label="Отчество")
    course = forms.IntegerField(min_value=1, max_value=6, required=True, label="Курс")
    group = forms.CharField(max_length=10, required=True, label="Группа")
    telegram = forms.CharField(max_length=33, required=True, label="Telegram (без @)")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = [
            "username",
            "last_name",
            "first_name",
            "patronymic",
            "email",
            "course",
            "group",
            "telegram",
        ]
        labels = {
            "username": "Номер студенческого билета",
        }

    def clean_telegram(self):
        tg = self.cleaned_data["telegram"].strip().lstrip("@")
        if not tg:
            raise forms.ValidationError("Укажите Telegram username")
        return tg

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.STUDENT
        if commit:
            user.save()
        return user


class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    course = forms.IntegerField(min_value=1, max_value=6, required=False, label="Курс")
    group = forms.CharField(max_length=10, required=False, label="Группа")
    telegram = forms.CharField(max_length=33, required=True, label="Telegram (без @)")

    class Meta:
        model = User
        fields = [
            "last_name",
            "first_name",
            "patronymic",
            "email",
            "course",
            "group",
            "telegram",
        ]
        labels = {
            "last_name": "Фамилия",
            "first_name": "Имя",
            "patronymic": "Отчество",
            "email": "Email",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.role != User.Role.STUDENT:
            self.fields.pop("course", None)
            self.fields.pop("group", None)

    def clean_telegram(self):
        tg = (self.cleaned_data.get("telegram") or "").strip().lstrip("@")
        if not tg:
            raise forms.ValidationError("Укажите Telegram username")
        return tg