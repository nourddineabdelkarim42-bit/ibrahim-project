from django.contrib import messages
from django.contrib.auth import (
    authenticate,
    get_user_model,
    login as auth_login,
    logout as auth_logout,
)
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import SignInForm

User = get_user_model()


# login view
def login(request):
    if request.user.is_authenticated:
        return redirect(reverse("home"))

    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get("username", ""),
            password=request.POST.get("password", ""),
        )
        if user is not None:
            auth_login(request, user)
            messages.success(request, "Logged in successfully.")
            return redirect(reverse("home"))
        messages.error(request, "Invalid username or password.")

    return render(request, "auth/login.html")


# logout view
def logout(request):
    if request.method == "POST":
        auth_logout(request)
        messages.success(request, "Logged out successfully.")
    return redirect(reverse("home"))


# sign in view (register a new citizen account)
def signin(request):
    if request.user.is_authenticated:
        return redirect(reverse("home"))

    form = SignInForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.role = User.Role.CITIZEN
        user.save()
        messages.success(request, "Account created successfully. Please log in.")
        return redirect(reverse("login"))

    return render(request, "auth/signin.html", {"form": form})
