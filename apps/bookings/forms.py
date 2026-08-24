from datetime import date

from django import forms
from django.forms import BaseFormSet, formset_factory

from .models import PASSENGER_ADULT, PASSENGER_CHILD, PASSENGER_INFANT


class PassengerForm(forms.Form):
    passenger_type = forms.ChoiceField(
        choices=[(PASSENGER_ADULT, "Adult"), (PASSENGER_CHILD, "Child"), (PASSENGER_INFANT, "Infant")],
        widget=forms.HiddenInput(),
    )
    first_name = forms.CharField(max_length=80)
    last_name = forms.CharField(max_length=80)
    date_of_birth = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    gender = forms.ChoiceField(choices=[("M", "Male"), ("F", "Female"), ("X", "Other / Prefer not to say")])
    nationality = forms.CharField(max_length=80)
    passport_number = forms.CharField(max_length=30)
    passport_expiry = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    email = forms.EmailField(required=False)
    phone = forms.CharField(max_length=30, required=False)
    emergency_contact_name = forms.CharField(max_length=120, required=False)
    emergency_contact_phone = forms.CharField(max_length=30, required=False)

    def clean(self):
        cleaned = super().clean()
        dob = cleaned.get("date_of_birth")
        expiry = cleaned.get("passport_expiry")
        p_type = cleaned.get("passenger_type")

        today = date.today()
        if dob:
            age_days = (today - dob).days
            age_years = age_days / 365.25
            if p_type == PASSENGER_ADULT and age_years < 12:
                raise forms.ValidationError("Adult passengers must be 12 years or older.")
            if p_type == PASSENGER_CHILD and not (2 <= age_years < 12):
                raise forms.ValidationError("Child passengers must be between 2 and 11 years old.")
            if p_type == PASSENGER_INFANT and age_years >= 2:
                raise forms.ValidationError("Infant passengers must be under 2 years old.")
            if dob > today:
                raise forms.ValidationError("Date of birth cannot be in the future.")

        if expiry and expiry < today:
            raise forms.ValidationError("This passport has expired.")

        return cleaned


class BasePassengerFormSet(BaseFormSet):
    def clean(self):
        if any(self.errors):
            return
        passport_numbers = [
            f.cleaned_data.get("passport_number") for f in self.forms if f.cleaned_data
        ]
        duplicates = {p for p in passport_numbers if passport_numbers.count(p) > 1}
        if duplicates:
            raise forms.ValidationError("Each passenger must have a unique passport number.")


PassengerFormSet = formset_factory(PassengerForm, formset=BasePassengerFormSet, extra=0)


class ContactDetailsForm(forms.Form):
    contact_email = forms.EmailField()
    contact_phone = forms.CharField(max_length=30)


class ManageBookingLookupForm(forms.Form):
    pnr = forms.CharField(max_length=8, label="Booking Reference (PNR)")
    last_name = forms.CharField(max_length=80, label="Last Name")

    def clean_pnr(self):
        return self.cleaned_data["pnr"].strip().upper()

    def clean_last_name(self):
        return self.cleaned_data["last_name"].strip()
