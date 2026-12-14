from django.urls import path

from . import views

urlpatterns = [
    path("signup/", views.SignUpView.as_view(), name="signup"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("my-bookings/", views.MyBookingsView.as_view(), name="my_bookings"),
    path("my-bookings/<int:pk>/edit/", views.MyBookingEditView.as_view(), name="my_booking_edit"),
    path("my-bookings/<int:pk>/cancel/", views.MyBookingCancelView.as_view(), name="my_booking_cancel"),
]