from django import forms

from .models import PAYMENT_METHOD_CHOICES


def luhn_valid(card_number):
    digits = [int(d) for d in card_number if d.isdigit()]
    if len(digits) < 12:
        return False
    checksum = 0
    parity = len(digits) % 2
    for i, digit in enumerate(digits):
        if i % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0


class CheckoutForm(forms.Form):
    method = forms.ChoiceField(choices=PAYMENT_METHOD_CHOICES, initial="card")

    cardholder_name = forms.CharField(max_length=120, required=False)
    card_number = forms.CharField(max_length=25, required=False)
    expiry = forms.CharField(max_length=7, required=False, help_text="MM/YY")
    cvv = forms.CharField(max_length=4, required=False)

    billing_address = forms.CharField(max_length=255, required=False)
    billing_city = forms.CharField(max_length=100, required=False)
    billing_country = forms.CharField(max_length=100, required=False)

    def clean(self):
        cleaned = super().clean()
        method = cleaned.get("method")
        if method == "card":
            for field in ["cardholder_name", "card_number", "expiry", "cvv"]:
                if not cleaned.get(field):
                    self.add_error(field, "This field is required for card payments.")
            card_number = cleaned.get("card_number", "")
            if card_number and not luhn_valid(card_number):
                self.add_error("card_number", "That card number doesn't look valid.")
            cvv = cleaned.get("cvv", "")
            if cvv and (not cvv.isdigit() or not (3 <= len(cvv) <= 4)):
                self.add_error("cvv", "Enter a valid 3 or 4 digit security code.")
        return cleaned
