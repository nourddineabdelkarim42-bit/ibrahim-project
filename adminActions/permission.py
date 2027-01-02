from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse


def is_admin(user):
    """Only admins (role=ADMIN) and superusers may use the admin panel."""
    return user.is_authenticated and (
        user.is_superuser or getattr(user, "role", None) == "ADMIN"
    )


def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, "You should login to access this page.")
            return redirect(reverse("login"))
        if not is_admin(request.user):
            messages.error(request, "Only administrators can access this page.")
            return redirect(reverse("home"))
        return view_func(request, *args, **kwargs)

    return wrapper
