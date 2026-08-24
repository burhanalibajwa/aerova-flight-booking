from django.urls import path

from . import views

app_name = "bookings"

urlpatterns = [
    path("select/<int:flight_id>/", views.select_flight, name="select_flight"),
    path("passengers/", views.passenger_info, name="passenger_info"),
    path("seats/", views.seat_selection, name="seat_selection"),
    path("seats/map/<int:flight_id>/", views.seat_map_json, name="seat_map_json"),
    path("seats/reserve/", views.reserve_seat_ajax, name="reserve_seat"),
    path("addons/", views.addons, name="addons"),
    path("review/", views.review, name="review"),
    path("confirmation/<str:pnr>/", views.confirmation, name="confirmation"),
    path("manage/", views.manage_lookup, name="manage_lookup"),
    path("manage/<str:pnr>/", views.manage_detail, name="manage_detail"),
    path("manage/<str:pnr>/cancel/", views.cancel_booking, name="cancel_booking"),
    path("checkin/", views.checkin_lookup, name="checkin_lookup"),
    path("checkin/<str:pnr>/", views.checkin_detail, name="checkin_detail"),
]
