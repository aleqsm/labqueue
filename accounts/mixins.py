from django import forms
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class StudentRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Доступ только для студентов (role == 'student'), остальным — 403."""

    def test_func(self):
        return getattr(self.request.user, "role", None) == "student"


class TeacherRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Доступ только для преподавателей (role == 'teacher'), остальным — 403."""

    def test_func(self):
        return getattr(self.request.user, "role", None) == "teacher"


class BootstrapFormMixin:
    """Добавляет Bootstrap-классы полям формы."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            existing = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{existing} {css_class}".strip()