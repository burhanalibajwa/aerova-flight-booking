from django.conf import settings


def site_meta(request):
    """Global template variables available on every page (brand, currency, etc.)."""
    return {
        "SITE_NAME": settings.SITE_NAME,
        "SITE_TAGLINE": "Your Journey Begins Above the Clouds.",
        "DEFAULT_CURRENCY": settings.DEFAULT_CURRENCY,
    }
