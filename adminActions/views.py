from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from databaseModels.models import (
    Appointment,
    AppointmentHistory,
    DocumentType,
)

from .forms import DocumentTypeForm, EmployeeCreateForm, EmployeeEditForm
from .permission import admin_required

User = get_user_model()

PERIOD_DAYS = {"day": 1, "week": 7, "month": 30}
STAFF_ROLES = [User.Role.EMPLOYEE, User.Role.ADMIN]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _status_counts(appointments):
    """All statuses (zero-filled) with their counts in the given queryset."""
    counts = {
        row["status"]: row["count"]
        for row in appointments.values("status").annotate(count=Count("id"))
    }
    return [
        {
            "status": status.value,
            "label": status.label,
            "count": counts.get(status.value, 0),
        }
        for status in Appointment.Status
    ]


def _document_type_counts(appointments):
    """Document types with counts, ordered by most appointments first."""
    rows = list(
        appointments.values("document_type__name").annotate(
            count=Count("id")
        ).order_by("-count", "document_type__name")
    )
    max_count = max((row["count"] for row in rows), default=0)
    for row in rows:
        row["name"] = row.pop("document_type__name")
        row["percent"] = round(row["count"] * 100 / max_count) if max_count else 0
    return rows


def _daily_counts(days=14):
    """Zero-filled per-day appointment counts for the last `days` days."""
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    counts = {
        row["appointment_date"]: row["count"]
        for row in Appointment.objects.filter(
            appointment_date__gte=start, appointment_date__lte=today
        )
        .values("appointment_date")
        .annotate(count=Count("id"))
    }
    rows = []
    max_count = 0
    for offset in range(days):
        day = start + timedelta(days=offset)
        count = counts.get(day, 0)
        max_count = max(max_count, count)
        rows.append({"date": day, "count": count, "percent": 0})
    for row in rows:
        row["percent"] = round(row["count"] * 100 / max_count) if max_count else 0
    return rows


def _user_counts():
    return {
        "citizens_count": User.objects.filter(role=User.Role.CITIZEN).count(),
        "employees_count": User.objects.filter(role=User.Role.EMPLOYEE).count(),
        "admins_count": User.objects.filter(
            Q(role=User.Role.ADMIN) | Q(is_superuser=True)
        ).count(),
    }


def _is_last_admin(employee):
    """True if `employee` is the only remaining admin account."""
    if employee.is_superuser:
        return False
    has_other_admin = User.objects.filter(
        Q(role=User.Role.ADMIN) | Q(is_superuser=True)
    ).exclude(pk=employee.pk).exists()
    return not has_other_admin


def _staff_user_or_404(pk):
    return get_object_or_404(
        User.objects.filter(role__in=STAFF_ROLES), pk=pk
    )


def _redirect_after_status_change(request, appointment):
    """Go back to the page the action was submitted from, when it is one of
    the admin appointment pages (list or this appointment's detail)."""
    next_url = request.POST.get("next", "")
    allowed = (
        reverse("admin_appointments"),
        reverse("admin_appointment_detail", args=[appointment.pk]),
    )
    if next_url in allowed:
        return redirect(next_url)
    return redirect(reverse("admin_appointment_detail", args=[appointment.pk]))


# ---------------------------------------------------------------------------
# statistics
# ---------------------------------------------------------------------------
@admin_required
def Statistics(request):
    # Optional GET filter: ?period=day|week|month (default: all time)
    period = request.GET.get("period", "")
    appointments = Appointment.objects.all()
    if period in PERIOD_DAYS:
        today = timezone.localdate()
        appointments = appointments.filter(
            appointment_date__gte=today - timedelta(days=PERIOD_DAYS[period]),
            appointment_date__lte=today,
        )
    else:
        period = ""

    return render(
        request,
        "admin_panel/statistics.html",
        {
            "active": "statistics",
            "period": period,
            "total_count": appointments.count(),
            "by_status": _status_counts(appointments),
            "by_document_type": _document_type_counts(appointments),
            "daily_counts": _daily_counts(),
            **_user_counts(),
            "document_types_count": DocumentType.objects.count(),
        },
    )


# ---------------------------------------------------------------------------
# employees
# ---------------------------------------------------------------------------
@admin_required
def ManageEmployees(request):
    employees = User.objects.filter(role__in=STAFF_ROLES).order_by("-date_joined")

    role = request.GET.get("role", "")
    if role in STAFF_ROLES:
        employees = employees.filter(role=role)
    else:
        role = ""

    query = request.GET.get("q", "").strip()
    if query:
        employees = employees.filter(
            Q(username__icontains=query)
            | Q(full_name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query)
        )

    return render(
        request,
        "admin_panel/employees.html",
        {
            "active": "employees",
            "employees": employees,
            "roles": User.Role,
            "role_filter": role,
            "query": query,
        },
    )


@admin_required
def CreateEmployee(request):
    form = EmployeeCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        employee = form.save()
        messages.success(
            request, f"Account for {employee.username} created successfully."
        )
        return redirect(reverse("admin_employees"))

    return render(
        request,
        "admin_panel/employee_form.html",
        {
            "active": "employees",
            "form": form,
            "title": "Add Employee",
            "submit_label": "Create account",
        },
    )


@admin_required
def EditEmployee(request, pk):
    employee = _staff_user_or_404(pk)
    form = EmployeeEditForm(request.POST or None, instance=employee)

    if request.method == "POST" and form.is_valid():
        if employee.pk == request.user.pk and not form.cleaned_data["is_active"]:
            messages.error(request, "You cannot deactivate your own account.")
            return redirect(reverse("admin_employee_edit", args=[employee.pk]))
        if (
            employee.role == User.Role.ADMIN
            and form.cleaned_data["role"] != User.Role.ADMIN
            and _is_last_admin(employee)
        ):
            messages.error(
                request, "You cannot demote the last administrator account."
            )
            return redirect(reverse("admin_employee_edit", args=[employee.pk]))
        form.save()
        messages.success(
            request, f"Account for {employee.username} updated successfully."
        )
        return redirect(reverse("admin_employees"))

    return render(
        request,
        "admin_panel/employee_form.html",
        {
            "active": "employees",
            "form": form,
            "title": "Edit Employee",
            "submit_label": "Save changes",
            "employee": employee,
        },
    )


@admin_required
def DeleteEmployee(request, pk):
    employee = _staff_user_or_404(pk)
    if employee.pk == request.user.pk:
        messages.error(request, "You cannot delete your own account.")
        return redirect(reverse("admin_employees"))
    if employee.is_superuser:
        messages.error(request, "Superuser accounts cannot be deleted here.")
        return redirect(reverse("admin_employees"))
    if _is_last_admin(employee):
        messages.error(request, "You cannot delete the last administrator account.")
        return redirect(reverse("admin_employees"))

    if request.method == "POST":
        username = employee.username
        employee.delete()
        messages.success(request, f"Account for {username} deleted successfully.")
        return redirect(reverse("admin_employees"))

    return render(
        request,
        "admin_panel/employee_confirm_delete.html",
        {
            "active": "employees",
            "employee": employee,
            "citizen_appointments_count": employee.appointments.count(),
        },
    )


@admin_required
@require_POST
def ToggleEmployeeActive(request, pk):
    employee = _staff_user_or_404(pk)
    if employee.pk == request.user.pk:
        messages.error(request, "You cannot deactivate your own account.")
        return redirect(reverse("admin_employees"))
    if employee.is_active and _is_last_admin(employee):
        messages.error(
            request, "You cannot deactivate the last administrator account."
        )
        return redirect(reverse("admin_employees"))

    employee.is_active = not employee.is_active
    employee.save(update_fields=["is_active"])
    state = "activated" if employee.is_active else "deactivated"
    messages.success(request, f"Account for {employee.username} {state}.")
    return redirect(reverse("admin_employees"))


# ---------------------------------------------------------------------------
# document types
# ---------------------------------------------------------------------------
@admin_required
def ManageDocumentTypes(request):
    document_types = DocumentType.objects.annotate(
        appointments_count=Count("appointments")
    )
    query = request.GET.get("q", "").strip()
    if query:
        document_types = document_types.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )

    return render(
        request,
        "admin_panel/document_types.html",
        {
            "active": "document_types",
            "document_types": document_types,
            "query": query,
        },
    )


@admin_required
def CreateDocumentType(request):
    form = DocumentTypeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        document_type = form.save()
        messages.success(
            request, f"Document type {document_type.name} created successfully."
        )
        return redirect(reverse("admin_document_types"))

    return render(
        request,
        "admin_panel/document_type_form.html",
        {
            "active": "document_types",
            "form": form,
            "title": "Add Document Type",
            "submit_label": "Create document type",
        },
    )


@admin_required
def EditDocumentType(request, pk):
    document_type = get_object_or_404(DocumentType, pk=pk)
    form = DocumentTypeForm(request.POST or None, instance=document_type)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request, f"Document type {document_type.name} updated successfully."
        )
        return redirect(reverse("admin_document_types"))

    return render(
        request,
        "admin_panel/document_type_form.html",
        {
            "active": "document_types",
            "form": form,
            "title": "Edit Document Type",
            "submit_label": "Save changes",
            "document_type": document_type,
        },
    )


@admin_required
def DeleteDocumentType(request, pk):
    document_type = get_object_or_404(DocumentType, pk=pk)
    appointments_count = document_type.appointments.count()

    if request.method == "POST":
        try:
            document_type.delete()
        except ProtectedError:
            messages.error(
                request,
                f"Document type {document_type.name} cannot be deleted because "
                f"it has {appointments_count} appointment(s).",
            )
            return redirect(reverse("admin_document_types"))
        messages.success(
            request, f"Document type {document_type.name} deleted successfully."
        )
        return redirect(reverse("admin_document_types"))

    return render(
        request,
        "admin_panel/document_type_confirm_delete.html",
        {
            "active": "document_types",
            "document_type": document_type,
            "appointments_count": appointments_count,
        },
    )


# ---------------------------------------------------------------------------
# appointments
# ---------------------------------------------------------------------------
@admin_required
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

    status = request.GET.get("status", "")
    if status in Appointment.Status.values:
        appointments = appointments.filter(status=status)
    else:
        status = ""

    document_type_id = request.GET.get("document_type", "")
    if document_type_id.isdigit():
        appointments = appointments.filter(document_type_id=document_type_id)
    else:
        document_type_id = ""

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
        "admin_panel/appointments.html",
        {
            "active": "appointments",
            "appointments": appointments,
            "statuses": Appointment.Status,
            "document_types": DocumentType.objects.all(),
            "period": period,
            "status_filter": status,
            "document_type_filter": document_type_id,
            "query": query,
        },
    )


@admin_required
def AppointmentDetail(request, pk):
    appointment = get_object_or_404(
        Appointment.objects.select_related("citizen", "document_type"), pk=pk
    )
    return render(
        request,
        "admin_panel/appointment_detail.html",
        {
            "active": "appointments",
            "appointment": appointment,
            "statuses": Appointment.Status,
            "history": appointment.history.select_related("changed_by"),
        },
    )


def _change_status(request, pk, new_status, allowed_from, verb, past):
    appointment = get_object_or_404(Appointment, pk=pk)
    old_status = appointment.status
    if old_status not in allowed_from:
        messages.error(
            request,
            f"This appointment cannot be {verb} from its current status "
            f"({appointment.get_status_display()}).",
        )
        return _redirect_after_status_change(request, appointment)

    appointment.status = new_status
    appointment.save(update_fields=["status", "updated_at"])
    AppointmentHistory.objects.create(
        appointment=appointment,
        old_status=old_status,
        new_status=new_status,
        changed_by=request.user,
        comment="Appointment handled by an administrator.",
    )
    messages.success(
        request,
        f"Appointment {appointment.reference_number} {past} successfully.",
    )
    return _redirect_after_status_change(request, appointment)


@admin_required
@require_POST
def ApproveAppointment(request, pk):
    return _change_status(
        request,
        pk,
        Appointment.Status.APPROVED,
        allowed_from=[Appointment.Status.PENDING],
        verb="approved",
        past="approved",
    )


@admin_required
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
    )


@admin_required
@require_POST
def DoneAppointment(request, pk):
    return _change_status(
        request,
        pk,
        Appointment.Status.DONE,
        allowed_from=[Appointment.Status.APPROVED],
        verb="marked as done",
        past="marked as done",
    )


@admin_required
def DeleteAppointment(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    if request.method == "POST":
        reference = appointment.reference_number
        appointment.delete()
        messages.success(
            request, f"Appointment {reference} deleted successfully."
        )
        return redirect(reverse("admin_appointments"))

    return render(
        request,
        "admin_panel/appointment_confirm_delete.html",
        {
            "active": "appointments",
            "appointment": appointment,
        },
    )
