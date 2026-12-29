from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import (
    Appointment,
    AppointmentHistory,
    DocumentType,
    User,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Municipality", {"fields": ("full_name", "phone", "role")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Municipality", {"fields": ("full_name", "phone", "role")}),
    )
    list_display = ("username", "full_name", "email", "phone", "role", "is_staff")
    list_filter = ("role", "is_staff", "is_superuser")


@admin.register(DocumentType)
class DocumentTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at", "updated_at")
    search_fields = ("name", "description")


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        "reference_number",
        "citizen",
        "document_type",
        "appointment_date",
        "appointment_time",
        "status",
    )
    list_filter = ("status", "appointment_date", "document_type")
    search_fields = (
        "reference_number",
        "citizen__username",
        "citizen__full_name",
    )
    readonly_fields = ("reference_number", "created_at", "updated_at")


@admin.register(AppointmentHistory)
class AppointmentHistoryAdmin(admin.ModelAdmin):
    list_display = ("appointment", "old_status", "new_status", "changed_by", "created_at")
    list_filter = ("new_status", "created_at")
    readonly_fields = ("created_at",)
