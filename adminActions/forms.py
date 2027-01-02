from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from databaseModels.models import DocumentType

User = get_user_model()

STAFF_ROLE_CHOICES = [
    (User.Role.EMPLOYEE, "Employee"),
    (User.Role.ADMIN, "Admin"),
]


class EmployeeCreateForm(UserCreationForm):
    """Create an employee/admin account from the admin panel."""

    full_name = forms.CharField(max_length=255, required=False)
    email = forms.EmailField(required=False)
    phone = forms.CharField(max_length=20, required=False)
    role = forms.ChoiceField(choices=STAFF_ROLE_CHOICES, initial=User.Role.EMPLOYEE)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "full_name", "email", "phone", "role")


class EmployeeEditForm(forms.ModelForm):
    """Edit an employee/admin account (password is left unchanged)."""

    role = forms.ChoiceField(choices=STAFF_ROLE_CHOICES)
    is_active = forms.BooleanField(
        required=False,
        help_text="Uncheck to deactivate this account (the user cannot log in).",
    )

    class Meta:
        model = User
        fields = ("username", "full_name", "email", "phone", "role", "is_active")


class DocumentTypeForm(forms.ModelForm):
    class Meta:
        model = DocumentType
        fields = ("name", "description")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
        }
