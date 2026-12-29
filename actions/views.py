from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from databaseModels.models import Appointment, AppointmentHistory, DocumentType


# home view
def Home(request):
    return render(
        request,
        "home/index.html",
        {"document_types": DocumentType.objects.all()},
    )


# book view (booking page)
def Book(request):
    if not request.user.is_authenticated:
        messages.error(request, "You should login to book appointements.")
        return redirect(reverse("login"))

    if request.method == "POST":
        document_type = get_object_or_404(
            DocumentType, pk=request.POST.get("document_type")
        )
        try:
            appointment = Appointment.objects.create(
                citizen=request.user,
                document_type=document_type,
                appointment_date=request.POST.get("appointment_date"),
                appointment_time=request.POST.get("appointment_time"),
                status=Appointment.Status.PENDING,
                notes=request.POST.get("notes", ""),
            )
        except (ValidationError, ValueError):
            messages.error(
                request, "Please provide a valid document type, date, and time."
            )
            return redirect(reverse("book"))

        AppointmentHistory.objects.create(
            appointment=appointment,
            old_status="",
            new_status=Appointment.Status.PENDING,
            changed_by=request.user,
            comment="Appointment booked from the booking page.",
        )
        messages.success(
            request,
            f"Appointment booked successfully. Reference: "
            f"{appointment.reference_number}",
        )
        return redirect(reverse("book"))

    return render(
        request,
        "booking/book.html",
        {"document_types": DocumentType.objects.all()},
    )


# appointments view (my appointments, most recent first)
def Appointments(request):
    if not request.user.is_authenticated:
        messages.error(request, "You should login to view your appointements.")
        return redirect(reverse("login"))

    appointments = Appointment.objects.filter(citizen=request.user).order_by(
        "-appointment_date", "-appointment_time"
    )
    return render(
        request,
        "appointments/appointments.html",
        {"appointments": appointments},
    )
