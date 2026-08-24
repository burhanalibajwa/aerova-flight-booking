from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("flights", views.FlightViewSet, basename="api-flights")
router.register("destinations", views.DestinationViewSet, basename="api-destinations")
router.register("bookings", views.BookingViewSet, basename="api-bookings")

app_name = "api"

urlpatterns = [
    path("", include(router.urls)),
    path("tickets/<int:pk>/", views.TicketDetailAPIView.as_view(), name="ticket-detail"),
    path("payment/", views.PaymentAPIView.as_view(), name="payment"),
    path("check-in/", views.CheckInAPIView.as_view(), name="check-in"),
]
