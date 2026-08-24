from django.db import models
from django.urls import reverse

from apps.core.models import TimeStampedModel


class Destination(TimeStampedModel):
    """A marketing-facing destination page, linked to a real Airport for booking."""

    airport = models.OneToOneField(
        "flights.Airport", related_name="destination_page", on_delete=models.CASCADE
    )
    name = models.CharField(max_length=100, help_text="Display name, e.g. 'Dubai'")
    slug = models.SlugField(max_length=110, unique=True)
    tagline = models.CharField(max_length=200, help_text="e.g. 'Where the future meets the horizon.'")
    description = models.TextField()
    hero_image_url = models.URLField()
    gallery_image_urls = models.JSONField(default=list, blank=True)
    best_time_to_visit = models.CharField(max_length=150, blank=True)
    popular_attractions = models.JSONField(
        default=list, blank=True, help_text='List of strings, e.g. ["Burj Khalifa", "Desert Safari"]'
    )
    starting_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    is_featured = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("destinations:detail", kwargs={"slug": self.slug})
