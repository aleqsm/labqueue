from django.urls import path
from . import views

app_name = "schedule"

urlpatterns = [
    path("calendar/", views.calendar_view, name="calendar"),
    path("teacher/slots/", views.teacher_slots, name="teacher_slots"),
    path("teacher/slots/<int:pk>/edit/", views.SlotUpdateView.as_view(), name="slot_update"),
    path("teacher/slots/<int:pk>/cancel/", views.slot_cancel, name="slot_cancel"),
    path("teacher/bookings/", views.teacher_bookings, name="teacher_bookings"),
    path("teacher/template/", views.TemplateSlotListView.as_view(), name="template_list"),
    path("teacher/template/create/", views.TemplateSlotCreateView.as_view(), name="template_create"),
    path("teacher/template/<int:pk>/edit/", views.TemplateSlotUpdateView.as_view(), name="template_update"),
    path("teacher/template/<int:pk>/delete/", views.TemplateSlotDeleteView.as_view(), name="template_delete"),
    path("teacher/slots/create/", views.SlotCreateView.as_view(), name="slot_create"),
]