from datetime import timedelta

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from databaseModels.models import Appointment, AppointmentHistory

from .permission import employee_required

PERIOD_DAYS = {"day": 1, "week": 7, "month": 30}


# manage appointments view (all appointments, for employees/superusers)
# Optional GET filters: ?period=day|week|month and ?q=<search text>
@employee_required
def ManageAppointments(request):
    appointments = Appointment.objects.select_related(
        "citizen", "document_type"
    ).all()

    period = request.GET.get("period", "")
    if period in PERIOD_DAYS:
        today = timezone.localdate()
        appointments = appointments.filter(
            appointment_date__gte=today - timedelta(days=PERIOD_DAYS[period]),
            appointment_date__lte=today,
        )
    else:
        period = ""

    query = request.GET.get("q", "").strip()
    if query:
        appointments = appointments.filter(
            Q(reference_number__icontains=query)
            | Q(citizen__username__icontains=query)
            | Q(citizen__full_name__icontains=query)
            | Q(document_type__name__icontains=query)
        )

    return render(
        request,
        "employee/manage_appointments.html",
        {
            "appointments": appointments,
            "statuses": Appointment.Status,
            "period": period,
            "query": query,
        },
    )


def _change_status(request, pk, new_status, allowed_from, verb, past, comment):
    appointment = get_object_or_404(Appointment, pk=pk)
    old_status = appointment.status
    if old_status not in allowed_from:
        messages.error(
            request,
            f"This appointment cannot be {verb} from its current status "
            f"({appointment.get_status_display()}).",
        )
        return redirect(reverse("manage_appointments"))

    appointment.status = new_status
    appointment.save(update_fields=["status", "updated_at"])
    AppointmentHistory.objects.create(
        appointment=appointment,
        old_status=old_status,
        new_status=new_status,
        changed_by=request.user,
        comment=comment,
    )
    messages.success(
        request,
        f"Appointment {appointment.reference_number} {past} successfully.",
    )
    return redirect(reverse("manage_appointments"))


# approve appointment view (pending -> approved)
@employee_required
@require_POST
def ApproveAppointment(request, pk):
    return _change_status(
        request,
        pk,
        Appointment.Status.APPROVED,
        allowed_from=[Appointment.Status.PENDING],
        verb="approved",
        past="approved",
        comment="Appointment approved by an employee.",
    )


# cancel appointment view (pending/approved -> cancelled)
@employee_required
@require_POST
def CancelAppointment(request, pk):
    return _change_status(
        request,
        pk,
        Appointment.Status.CANCELLED,
        allowed_from=[
            Appointment.Status.PENDING,
            Appointment.Status.APPROVED,
        ],
        verb="cancelled",
        past="cancelled",
        comment="Appointment cancelled by an employee.",
    )


# done appointment view (approved -> done)
@employee_required
@require_POST
def DoneAppointment(request, pk):
    return _change_status(
        request,
        pk,
        Appointment.Status.DONE,
        allowed_from=[Appointment.Status.APPROVED],
        verb="marked as done",
        past="marked as done",
        comment="Appointment marked as done by an employee.",
    )
