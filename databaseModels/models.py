import secrets
import string

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.dateparse import parse_date


class User(AbstractUser):
    class Role(models.TextChoices):
        CITIZEN = "CITIZEN", "Citizen"
        EMPLOYEE = "EMPLOYEE", "Employee"
        ADMIN = "ADMIN", "Admin"

    full_name = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CITIZEN,
    )

    def __str__(self):
        return self.full_name or self.username


class DocumentType(models.Model):
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Appointment(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        DONE = "DONE", "Done"
        CANCELLED = "CANCELLED", "Cancelled"

    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="appointments",
    )
    document_type = models.ForeignKey(
        DocumentType,
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    appointment_date = models.DateField()
    appointment_time = models.TimeField()
    reference_number = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
        blank=True,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-appointment_date", "-appointment_time"]

    def _generate_reference_number(self):
        alphabet = string.ascii_uppercase + string.digits
        appointment_date = self.appointment_date
        if isinstance(appointment_date, str):
            appointment_date = parse_date(appointment_date)
        while True:
            suffix = "".join(secrets.choice(alphabet) for _ in range(6))
            if appointment_date:
                candidate = f"MUN-{appointment_date:%Y%m%d}-{suffix}"
            else:
                candidate = f"MUN-{suffix}"
            if not Appointment.objects.filter(
                reference_number=candidate
            ).exists():
                return candidate

    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = self._generate_reference_number()
            update_fields = kwargs.get("update_fields")
            if update_fields is not None:
                kwargs["update_fields"] = set(update_fields) | {
                    "reference_number"
                }
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_number} - {self.citizen} ({self.status})"


class AppointmentHistory(models.Model):
    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.CASCADE,
        related_name="history",
    )
    old_status = models.CharField(
        max_length=20,
        choices=Appointment.Status.choices,
        blank=True,
        default="",
    )
    new_status = models.CharField(
        max_length=20,
        choices=Appointment.Status.choices,
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="appointment_changes",
    )
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Appointment histories"

    def __str__(self):
        return (
            f"{self.appointment.reference_number}: "
            f"{self.old_status or '-'} -> {self.new_status}"
        )
