from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.destinations.models import Destination
from apps.flights.models import Aircraft, Airport

from .forms import ContactForm, NewsletterForm
from .models import Offer


def home(request):
    context = {
        "airports": Airport.objects.all().order_by("city"),
        "destinations": Destination.objects.filter(is_featured=True)[:9],
        "offers": Offer.objects.filter(is_active=True)[:6],
        "fleet": Aircraft.objects.all()[:6],
    }
    return render(request, "home.html", context)


def about(request):
    return render(request, "core/about.html")


def contact(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Thank you — your message has been received. Our team will reply shortly.")
            return redirect("core:contact")
    else:
        form = ContactForm()
    return render(request, "core/contact.html", {"form": form})


@require_POST
def newsletter_subscribe(request):
    form = NewsletterForm(request.POST)
    if form.is_valid():
        form.save()
        return JsonResponse({"ok": True, "message": "You're subscribed. Welcome aboard."})
    return JsonResponse({"ok": False, "errors": form.errors}, status=400)


def custom_404(request, exception=None):
    return render(request, "core/404.html", status=404)


def custom_500(request):
    return render(request, "core/500.html", status=500)
