from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("apps.core.urls")),
    path("flights/", include("apps.flights.urls")),
    path("destinations/", include("apps.destinations.urls")),
    path("booking/", include("apps.bookings.urls")),
    path("payment/", include("apps.payments.urls")),
    path("ticket/", include("apps.tickets.urls")),
    path("account/", include("apps.accounts.urls")),
    path("api/", include("apps.api.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])

handler404 = "apps.core.views.custom_404"
handler500 = "apps.core.views.custom_500"
