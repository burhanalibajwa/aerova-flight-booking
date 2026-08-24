from django.urls import path

from . import views

app_name = "flights"

urlpatterns = [
    path("search/", views.search_redirect, name="search"),
    path("results/", views.results, name="results"),
    path("airports.json", views.airport_list_json, name="airports_json"),
    path("<int:flight_id>/", views.flight_detail, name="detail"),
]
