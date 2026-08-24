from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.bookings.models import STATUS_CANCELLED, STATUS_CONFIRMED, Booking
from apps.notifications.models import Notification

from .forms import ProfileForm, RegisterForm, SavedPassengerForm
from .models import SavedPassenger


def register(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome to AEROVA, {user.first_name}. Your account is ready.")
            return redirect("accounts:dashboard")
    else:
        form = RegisterForm()
    return render(request, "accounts/register.html", {"form": form})


@login_required
def dashboard(request):
    now = timezone.now()
    bookings = Booking.objects.filter(user=request.user).exclude(status=STATUS_CANCELLED)

    upcoming = [
        b for b in bookings
        if b.status == STATUS_CONFIRMED and b.outbound_leg and b.outbound_leg.flight.departure_time >= now
    ]
    past = [
        b for b in bookings
        if not b.outbound_leg or b.outbound_leg.flight.departure_time < now
    ]
    upcoming.sort(key=lambda b: b.outbound_leg.flight.departure_time)
    past.sort(key=lambda b: b.outbound_leg.flight.departure_time if b.outbound_leg else now, reverse=True)

    context = {
        "upcoming_bookings": upcoming,
        "past_bookings": past,
        "saved_passengers": request.user.saved_passengers.all(),
        "notifications": request.user.notifications.all()[:10],
        "unread_count": request.user.notifications.filter(is_read=False).count(),
    }
    return render(request, "dashboard/dashboard.html", context)


@login_required
def profile(request):
    profile_obj = request.user.profile
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=profile_obj, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:profile")
    else:
        form = ProfileForm(instance=profile_obj, user=request.user)
    return render(request, "accounts/profile.html", {"form": form})


@login_required
def saved_passengers(request):
    if request.method == "POST":
        form = SavedPassengerForm(request.POST)
        if form.is_valid():
            traveler = form.save(commit=False)
            traveler.user = request.user
            traveler.save()
            messages.success(request, f"{traveler} saved to your travelers.")
            return redirect("accounts:saved_passengers")
    else:
        form = SavedPassengerForm()
    return render(
        request,
        "accounts/saved_passengers.html",
        {"form": form, "travelers": request.user.saved_passengers.all()},
    )


@login_required
def delete_saved_passenger(request, pk):
    traveler = get_object_or_404(SavedPassenger, pk=pk, user=request.user)
    if request.method == "POST":
        traveler.delete()
        messages.success(request, "Traveler removed.")
    return redirect("accounts:saved_passengers")


@login_required
def notifications(request):
    notes = request.user.notifications.all()
    notes.filter(is_read=False).update(is_read=True)
    return render(request, "dashboard/notifications.html", {"notifications": notes})
