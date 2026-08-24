from django import forms

from .models import CABIN_CLASS_CHOICES, Airport
from apps.bookings.models import TRIP_TYPE_CHOICES


class FlightSearchForm(forms.Form):
    trip_type = forms.ChoiceField(choices=TRIP_TYPE_CHOICES, initial="round_trip")
    origin = forms.ModelChoiceField(queryset=Airport.objects.all(), to_field_name="code")
    destination = forms.ModelChoiceField(queryset=Airport.objects.all(), to_field_name="code")
    departure_date = forms.DateField(required=True)
    return_date = forms.DateField(required=False)
    adults = forms.IntegerField(min_value=1, max_value=9, initial=1)
    children = forms.IntegerField(min_value=0, max_value=8, initial=0, required=False)
    infants = forms.IntegerField(min_value=0, max_value=8, initial=0, required=False)
    cabin_class = forms.ChoiceField(choices=CABIN_CLASS_CHOICES, initial="economy")

    def clean(self):
        cleaned = super().clean()
        origin = cleaned.get("origin")
        destination = cleaned.get("destination")
        if origin and destination and origin == destination:
            raise forms.ValidationError("Origin and destination cannot be the same airport.")

        trip_type = cleaned.get("trip_type")
        return_date = cleaned.get("return_date")
        departure_date = cleaned.get("departure_date")
        if trip_type == "round_trip":
            if not return_date:
                raise forms.ValidationError("Please select a return date for a round-trip search.")
            if departure_date and return_date < departure_date:
                raise forms.ValidationError("Return date cannot be before the departure date.")

        adults = cleaned.get("adults") or 1
        children = cleaned.get("children") or 0
        infants = cleaned.get("infants") or 0
        if infants > adults:
            raise forms.ValidationError("Each infant must be accompanied by an adult.")
        if adults + children + infants > 9:
            raise forms.ValidationError("A single booking supports a maximum of 9 passengers.")
        return cleaned
