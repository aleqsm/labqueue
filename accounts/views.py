from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView

from bookings.models import Booking
from bookings.services import cancel_booking, update_booking
from schedule.models import Discipline

from .forms import ProfileForm, StudentSignUpForm
from .mixins import StudentRequiredMixin


class SignUpView(CreateView):
    form_class = StudentSignUpForm
    template_name = "registration/signup.html"
    success_url = reverse_lazy("login")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.success_url)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Аккаунт студента создан. Можно войти.")
        return response


class ProfileView(LoginRequiredMixin, View):
    template_name = "accounts/profile.html"

    def get(self, request):
        form = ProfileForm(instance=request.user)
        return render(request, self.template_name, {"form": form})

    def post(self, request):
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Профиль успешно обновлён.")
            return redirect("profile")
        return render(request, self.template_name, {"form": form})


class MyBookingsView(StudentRequiredMixin, View):
    template_name = "accounts/my_bookings.html"

    def get(self, request):
        today = timezone.localdate()
        base_qs = (
            Booking.objects.filter(student=request.user)
            .select_related("slot", "slot__discipline", "discipline")
            .order_by("slot__date", "slot__pair_number", "created_at")
        )
        upcoming = base_qs.filter(is_cancelled=False, slot__date__gte=today)
        archive = (
            Booking.objects.filter(student=request.user)
            .exclude(pk__in=upcoming.values("pk"))
            .select_related("slot", "slot__discipline", "discipline")
            .order_by("-slot__date", "-slot__pair_number", "-created_at")
        )
        disciplines = Discipline.objects.filter(course=request.user.course).order_by("name")

        return render(
            request,
            self.template_name,
            {
                "upcoming_bookings": upcoming,
                "archive_bookings": archive,
                "disciplines": disciplines,
            },
        )


class MyBookingEditView(StudentRequiredMixin, View):
    def post(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk, student=request.user)
        discipline_id = request.POST.get("discipline")
        task = request.POST.get("task", "")

        discipline = get_object_or_404(Discipline, pk=discipline_id)
        try:
            update_booking(booking=booking, user=request.user, discipline=discipline, task=task)
            messages.success(request, "Запись обновлена.")
        except (ValidationError, PermissionDenied) as exc:
            msg = exc.messages[0] if hasattr(exc, "messages") else str(exc)
            messages.error(request, msg)

        return redirect("my_bookings")


class MyBookingCancelView(StudentRequiredMixin, View):
    def post(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk, student=request.user)
        try:
            cancel_booking(booking=booking, user=request.user)
            messages.success(request, "Запись отменена.")
        except (ValidationError, PermissionDenied) as exc:
            msg = exc.messages[0] if hasattr(exc, "messages") else str(exc)
            messages.error(request, msg)

        return redirect("my_bookings")