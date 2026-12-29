from django.urls import path

from . import views

urlpatterns = [
    path(
        "employee/appointments/",
        views.ManageAppointments,
        name="manage_appointments",
    ),
    path(
        "employee/appointments/<int:pk>/approve/",
        views.ApproveAppointment,
        name="approve_appointment",
    ),
    path(
        "employee/appointments/<int:pk>/cancel/",
        views.CancelAppointment,
        name="cancel_appointment",
    ),
    path(
        "employee/appointments/<int:pk>/done/",
        views.DoneAppointment,
        name="done_appointment",
    ),
]
