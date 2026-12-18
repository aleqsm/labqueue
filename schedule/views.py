from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from accounts.models import User
from bookings.models import Booking
from .forms import SlotUpdateForm, TemplateSlotForm
from .forms import SlotCreateForm, SlotUpdateForm, TemplateSlotForm
from .models import Discipline, Slot, TemplateSlot
from .services import generate_slots


def _is_teacher(user) -> bool:
    return bool(
        user.is_authenticated
        and (getattr(user, "role", None) == User.Role.TEACHER or user.is_superuser)
    )


class TeacherRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return _is_teacher(self.request.user)


class TemplateSlotListView(TeacherRequiredMixin, ListView):
    model = TemplateSlot
    template_name = "schedule/template_list.html"
    context_object_name = "templates"

    def get_queryset(self):
        qs = TemplateSlot.objects.select_related("discipline", "teacher").order_by(
            "weekday", "pair_number"
        )
        if not self.request.user.is_superuser:
            qs = qs.filter(teacher=self.request.user)
        return qs


class SlotCreateView(TeacherRequiredMixin, CreateView):
    model = Slot
    form_class = SlotCreateForm
    template_name = "schedule/slot_form.html"
    success_url = reverse_lazy("schedule:calendar")

    def get_initial(self):
        initial = super().get_initial()
        date_str = self.request.GET.get("date")
        pair_str = self.request.GET.get("pair")
        if date_str:
            initial["date"] = date_str
        if pair_str and pair_str.isdigit():
            initial["pair_number"] = int(pair_str)
        return initial

    def form_valid(self, form):
        form.instance.teacher = self.request.user
        messages.success(self.request, "Пара добавлена в календарь.")
        return super().form_valid(form)

class TemplateSlotUpdateView(TeacherRequiredMixin, UpdateView):
    model = TemplateSlot
    form_class = TemplateSlotForm
    template_name = "schedule/template_form.html"
    success_url = reverse_lazy("schedule:template_list")

    def get_queryset(self):
        qs = TemplateSlot.objects.all()
        if not self.request.user.is_superuser:
            qs = qs.filter(teacher=self.request.user)
        return qs

    def form_valid(self, form):
        messages.success(self.request, "Эталонный слот обновлён.")
        return super().form_valid(form)


class TemplateSlotDeleteView(TeacherRequiredMixin, DeleteView):
    model = TemplateSlot
    template_name = "schedule/template_confirm_delete.html"
    success_url = reverse_lazy("schedule:template_list")
    context_object_name = "template_slot"

    def get_queryset(self):
        qs = TemplateSlot.objects.all()
        if not self.request.user.is_superuser:
            qs = qs.filter(teacher=self.request.user)
        return qs

    def form_valid(self, form):
        messages.success(self.request, "Эталонный слот удалён.")
        return super().form_valid(form)


def calendar_view(request):
    generate_slots(weeks=2)
    start_date = timezone.localdate()
    end_date = start_date + timedelta(days=13)
    days = [start_date + timedelta(days=offset) for offset in range(14)]

    slots = list(
        Slot.objects.filter(date__range=(start_date, end_date))
        .select_related("teacher", "discipline")
        .annotate(
            active_bookings=Count(
                "bookings", filter=Q(bookings__is_cancelled=False)
            )
        )
        .order_by("pair_number", "date", "teacher_id")
    )

    pair_numbers = sorted({s.pair_number for s in slots}) or [1, 2, 3, 4, 5]
    slot_map = {}
    for slot in slots:
        slot_map.setdefault((slot.pair_number, slot.date), []).append(slot)

    rows = []
    for pair_num in pair_numbers:
        cells = []
        for day in days:
            day_slots = slot_map.get((pair_num, day), [])
            if not day_slots:
                status = "empty"
            elif all(s.is_cancelled for s in day_slots):
                status = "cancelled"
            elif any(
                (not s.is_cancelled) and (s.active_bookings < s.capacity)
                for s in day_slots
            ):
                status = "open"
            else:
                status = "full"
            cells.append(
                {
                    "date": day,
                    "slots": day_slots,
                    "status": status,
                }
            )
        rows.append({"pair_number": pair_num, "cells": cells})

    context = {
    "days": days,
    "rows": rows,
    "start_date": start_date,
    "end_date": end_date,
    "is_teacher": _is_teacher(request.user),
}
    return render(request, "schedule/calendar.html", context)


def teacher_slots(request):
    if not _is_teacher(request.user):
        return HttpResponseForbidden("Доступ разрешён только преподавателям.")

    today = timezone.localdate()
    qs = (
        Slot.objects.filter(date__gte=today)
        .select_related("discipline", "teacher")
        .annotate(
            active_bookings=Count(
                "bookings", filter=Q(bookings__is_cancelled=False)
            )
        )
        .order_by("date", "pair_number")
    )
    if not request.user.is_superuser:
        qs = qs.filter(teacher=request.user)

    return render(request, "schedule/teacher_slots.html", {"slots": qs})


class SlotUpdateView(TeacherRequiredMixin, UpdateView):
    model = Slot
    form_class = SlotUpdateForm
    template_name = "schedule/slot_form.html"
    success_url = reverse_lazy("schedule:teacher_slots")
    context_object_name = "slot"

    def get_queryset(self):
        qs = Slot.objects.select_related("discipline", "teacher")
        if not self.request.user.is_superuser:
            qs = qs.filter(teacher=self.request.user)
        return qs

    def form_valid(self, form):
        messages.success(self.request, "Пара обновлена.")
        return super().form_valid(form)


@require_POST
def slot_cancel(request, pk):
    if not _is_teacher(request.user):
        return HttpResponseForbidden("Доступ разрешён только преподавателям.")

    qs = Slot.objects.select_related("discipline", "teacher")
    if not request.user.is_superuser:
        qs = qs.filter(teacher=request.user)
    slot = get_object_or_404(qs, pk=pk)

    slot.is_cancelled = True
    slot.save(update_fields=["is_cancelled"])

    active_bookings = Booking.objects.filter(
        slot=slot, is_cancelled=False
    ).select_related("student", "discipline")

    emails = [
        b.student.email for b in active_bookings if b.student and b.student.email
    ]
    if emails:
        send_mail(
            subject=f"Отмена пары {slot.date:%d.%m.%Y}, пара №{slot.pair_number}",
            message=(
                f"Пара {slot.date:%d.%m.%Y} (пара №{slot.pair_number}, "
                f"{slot.discipline.name}) отменена преподавателем."
            ),
            from_email=None,
            recipient_list=emails,
            fail_silently=True,
        )

    messages.warning(request, "Пара отменена, записанные студенты уведомлены.")
    return redirect("schedule:teacher_slots")


def teacher_bookings(request):
    if not _is_teacher(request.user):
        return HttpResponseForbidden("Доступ разрешён только преподавателям.")

    q = request.GET.get("q", "").strip()
    discipline_id = request.GET.get("discipline", "").strip()

    qs = (
        Booking.objects.filter(is_cancelled=False)
        .select_related("slot", "student", "discipline")
        .order_by("slot__date", "slot__pair_number", "created_at")
    )
    if not request.user.is_superuser:
        qs = qs.filter(slot__teacher=request.user)

    if q:
        qs = qs.filter(
            Q(student__last_name__icontains=q)
            | Q(student__first_name__icontains=q)
            | Q(student__patronymic__icontains=q)
            | Q(student__group__icontains=q)
            | Q(task__icontains=q)
        )

    if discipline_id.isdigit():
        qs = qs.filter(discipline_id=int(discipline_id))

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "bookings": page_obj.object_list,
        "disciplines": Discipline.objects.order_by("name"),
        "q": q,
        "selected_discipline": discipline_id,
    }
    return render(request, "schedule/teacher_bookings.html", context)