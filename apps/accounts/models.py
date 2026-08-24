from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel

TIER_SILVER = "silver"
TIER_GOLD = "gold"
TIER_PLATINUM = "platinum"

TIER_CHOICES = [
    (TIER_SILVER, "Silver"),
    (TIER_GOLD, "Gold"),
    (TIER_PLATINUM, "Platinum"),
]


class Profile(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, related_name="profile", on_delete=models.CASCADE)
    phone = models.CharField(max_length=30, blank=True)
    date_of_birth = models.DateField(blank=True, null=True)
    nationality = models.CharField(max_length=80, blank=True)
    passport_number = models.CharField(max_length=30, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    frequent_flyer_number = models.CharField(max_length=20, blank=True, unique=True, null=True)
    tier = models.CharField(max_length=10, choices=TIER_CHOICES, default=TIER_SILVER)
    email_notifications = models.BooleanField(default=True)
    sms_notifications = models.BooleanField(default=False)

    def __str__(self):
        return f"Profile — {self.user.get_username()}"


class SavedPassenger(TimeStampedModel):
    """A traveler profile saved to the account for fast re-use during booking."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="saved_passengers", on_delete=models.CASCADE)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=1, choices=[("M", "Male"), ("F", "Female"), ("X", "Other")])
    nationality = models.CharField(max_length=80)
    passport_number = models.CharField(max_length=30)
    passport_expiry = models.DateField()

    class Meta:
        ordering = ["first_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"
