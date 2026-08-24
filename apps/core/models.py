from django.db import models


class TimeStampedModel(models.Model):
    """Abstract base carrying created/updated timestamps for every model in the project."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Offer(TimeStampedModel):
    """A promotional fare shown in the 'Special Offers' homepage section."""

    title = models.CharField(max_length=120, help_text="e.g. 'Lahore to Dubai'")
    origin = models.ForeignKey(
        "flights.Airport", related_name="offers_from", on_delete=models.CASCADE
    )
    destination = models.ForeignKey(
        "flights.Airport", related_name="offers_to", on_delete=models.CASCADE
    )
    starting_price = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to="offers/", blank=True, null=True)
    image_url = models.URLField(blank=True, help_text="Used if no local image is uploaded")
    valid_until = models.DateField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "-created_at"]

    def __str__(self):
        return f"{self.origin.code} → {self.destination.code} from {self.starting_price}"

    @property
    def display_image(self):
        if self.image:
            return self.image.url
        return self.image_url


class ContactMessage(TimeStampedModel):
    """Messages submitted through the public contact form."""

    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    is_resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} — {self.subject}"


class NewsletterSubscriber(TimeStampedModel):
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.email
