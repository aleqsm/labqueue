from django import forms

from accounts.mixins import BootstrapFormMixin
from schedule.models import Discipline


class BookingForm(BootstrapFormMixin, forms.Form):
    discipline = forms.ModelChoiceField(
        queryset=Discipline.objects.none(),
        label="Дисциплина",
    )
    task = forms.CharField(
        max_length=200,
        label="Что сдаёте / вопрос",
    )

    def __init__(self, *args, student=None, **kwargs):
        super().__init__(*args, **kwargs)
        qs = Discipline.objects.order_by("name")
        if student is not None and getattr(student, "course", None) is not None:
            qs = qs.filter(course=student.course)
        self.fields["discipline"].queryset = qs