from django.urls import path

from . import views

urlpatterns = [
    path("slots/<int:pk>/", views.slot_detail, name="slot_detail"),
]