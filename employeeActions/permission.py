from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse


def is_employee_or_superuser(user):
    """Only employees and superusers may manage appointments."""
    return user.is_authenticated and (
        user.is_superuser or getattr(user, "role", None) == "EMPLOYEE"
    )


def employee_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, "You should login to access this page.")
            return redirect(reverse("login"))
        if not is_employee_or_superuser(request.user):
            messages.error(request, "Only employees can access this page.")
            return redirect(reverse("home"))
        return view_func(request, *args, **kwargs)

    return wrapper
