from django.shortcuts import render

# Create your views here.
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from schedule.models import Slot
from .forms import BookingForm
from .services import active_count, book, slot_limit


@login_required
def slot_detail(request, pk):
    slot = get_object_or_404(Slot.objects.select_related("teacher", "discipline"), pk=pk)
    user = request.user
    taken = active_count(slot)
    limit = slot_limit(slot)
    can_book = (
        getattr(user, "role", None) == "student"
        and not slot.is_cancelled
        and slot.date >= timezone.localdate()
        and taken < limit
    )

    form = None
    if can_book:
        form = BookingForm(request.POST or None, student=user)
        if request.method == "POST" and form.is_valid():
            try:
                book(
                    user,
                    slot.pk,
                    form.cleaned_data["discipline"],
                    form.cleaned_data["task"],
                )
            except ValidationError as e:
                form.add_error(None, e)
            else:
                messages.success(request, "Вы записаны.")
                return redirect("slot_detail", pk=slot.pk)

    bookings = (
        slot.bookings.filter(is_cancelled=False)
        .select_related("student", "discipline")
        .order_by("created_at", "id")
    )
    return render(
        request,
        "bookings/slot_detail.html",
        {
            "slot": slot,
            "bookings": bookings,
            "taken": taken,
            "limit": limit,
            "form": form,
        },
    )