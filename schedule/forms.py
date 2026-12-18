from django import forms
from .models import Slot, TemplateSlot


class BootstrapFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                css_class = "form-check-input"
            elif isinstance(widget, forms.Select):
                css_class = "form-select"
            else:
                css_class = "form-control"
            existing = widget.attrs.get("class", "")
            widget.attrs["class"] = f"{existing} {css_class}".strip()


class TemplateSlotForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = TemplateSlot
        fields = ["weekday", "pair_number", "discipline", "capacity"]


class SlotUpdateForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Slot
        fields = ["discipline", "capacity", "is_cancelled"]

class SlotCreateForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Slot
        fields = ["date", "pair_number", "discipline", "capacity"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
        }