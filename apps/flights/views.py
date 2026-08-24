import json
from datetime import datetime

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET

from .forms import FlightSearchForm
from .models import Airport, Flight
from .utils import available_airlines_for, search_flights


@require_GET
def airport_list_json(request):
    """Small JSON endpoint powering the From/To airport autocomplete widgets."""
    airports = Airport.objects.all().order_by("city")
    data = [
        {"code": a.code, "city": a.city, "name": a.name, "country": a.country}
        for a in airports
    ]
    return JsonResponse({"airports": data})


def search_redirect(request):
    """Handles the hero/booking-card search form (GET) and forwards to the results page."""
    form = FlightSearchForm(request.GET or None)
    if request.GET and form.is_valid():
        params = request.GET.copy()
        params["origin"] = form.cleaned_data["origin"].code
        params["destination"] = form.cleaned_data["destination"].code
        return redirect(f"{reverse('flights:results')}?{params.urlencode()}")
    if request.GET:
        for error in form.errors.get("__all__", []):
            messages.error(request, error)
    return render(request, "home.html", {"search_form_errors": form.errors if request.GET else None})


def results(request):
    origin_code = request.GET.get("origin")
    destination_code = request.GET.get("destination")
    departure_str = request.GET.get("departure_date")
    return_str = request.GET.get("return_date")
    cabin_class = request.GET.get("cabin_class", "economy")
    trip_type = request.GET.get("trip_type", "one_way")
    adults = int(request.GET.get("adults", 1) or 1)
    children = int(request.GET.get("children", 0) or 0)
    infants = int(request.GET.get("infants", 0) or 0)
    leg = request.GET.get("leg", "outbound")  # outbound | return

    context = {
        "cabin_class": cabin_class,
        "trip_type": trip_type,
        "adults": adults,
        "children": children,
        "infants": infants,
        "leg": leg,
        "departure_date": departure_str,
        "return_date": return_str,
    }

    if not (origin_code and destination_code and departure_str):
        context["error"] = "Please provide an origin, destination, and departure date."
        return render(request, "flights/search_results.html", context)

    origin = Airport.objects.filter(code=origin_code).first()
    destination = Airport.objects.filter(code=destination_code).first()

    if leg == "return":
        # swap direction, use the return date
        origin, destination = destination, origin
        date_str = return_str
    else:
        date_str = departure_str

    if not (origin and destination and date_str):
        context["error"] = "We couldn't understand that search. Please try again."
        return render(request, "flights/search_results.html", context)

    try:
        search_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        context["error"] = "That date didn't look right — please search again."
        return render(request, "flights/search_results.html", context)

    flights = search_flights(
        origin=origin,
        destination=destination,
        departure_date=search_date,
        cabin_class=cabin_class,
        request_params=request.GET,
    )

    context.update(
        {
            "origin": origin,
            "destination": destination,
            "search_date": search_date,
            "flights": flights,
            "result_count": len(flights),
            "available_airlines": available_airlines_for(flights),
            "sort": request.GET.get("sort", "best"),
            "query_string": request.GET.urlencode(),
        }
    )
    return render(request, "flights/search_results.html", context)


def flight_detail(request, flight_id):
    flight = get_object_or_404(
        Flight.objects.select_related("airline", "aircraft", "origin", "destination"), pk=flight_id
    )
    cabin_class = request.GET.get("cabin_class", "economy")
    fare = flight.fare_for(cabin_class)
    context = {
        "flight": flight,
        "fare": fare,
        "cabin_class": cabin_class,
        "query_string": request.GET.urlencode(),
    }
    return render(request, "flights/detail.html", context)
