from django.urls import path
from django.views.generic import RedirectView

from . import views

urlpatterns = [
    # statistics (the panel home; the old admin dashboard page was removed)
    path(
        "admin-panel/",
        RedirectView.as_view(pattern_name="admin_statistics"),
    ),
    path("admin-panel/statistics/", views.Statistics, name="admin_statistics"),
    # employees
    path("admin-panel/employees/", views.ManageEmployees, name="admin_employees"),
    path(
        "admin-panel/employees/create/",
        views.CreateEmployee,
        name="admin_employee_create",
    ),
    path(
        "admin-panel/employees/<int:pk>/edit/",
        views.EditEmployee,
        name="admin_employee_edit",
    ),
    path(
        "admin-panel/employees/<int:pk>/delete/",
        views.DeleteEmployee,
        name="admin_employee_delete",
    ),
    path(
        "admin-panel/employees/<int:pk>/toggle-active/",
        views.ToggleEmployeeActive,
        name="admin_employee_toggle_active",
    ),
    # document types
    path(
        "admin-panel/document-types/",
        views.ManageDocumentTypes,
        name="admin_document_types",
    ),
    path(
        "admin-panel/document-types/create/",
        views.CreateDocumentType,
        name="admin_document_type_create",
    ),
    path(
        "admin-panel/document-types/<int:pk>/edit/",
        views.EditDocumentType,
        name="admin_document_type_edit",
    ),
    path(
        "admin-panel/document-types/<int:pk>/delete/",
        views.DeleteDocumentType,
        name="admin_document_type_delete",
    ),
    # appointments
    path(
        "admin-panel/appointments/",
        views.ManageAppointments,
        name="admin_appointments",
    ),
    path(
        "admin-panel/appointments/<int:pk>/",
        views.AppointmentDetail,
        name="admin_appointment_detail",
    ),
    path(
        "admin-panel/appointments/<int:pk>/approve/",
        views.ApproveAppointment,
        name="admin_appointment_approve",
    ),
    path(
        "admin-panel/appointments/<int:pk>/cancel/",
        views.CancelAppointment,
        name="admin_appointment_cancel",
    ),
    path(
        "admin-panel/appointments/<int:pk>/done/",
        views.DoneAppointment,
        name="admin_appointment_done",
    ),
    path(
        "admin-panel/appointments/<int:pk>/delete/",
        views.DeleteAppointment,
        name="admin_appointment_delete",
    ),
]
