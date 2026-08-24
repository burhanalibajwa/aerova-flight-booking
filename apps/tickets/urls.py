from django.urls import path

from . import views

app_name = "tickets"

urlpatterns = [
    path("<str:ticket_number>/", views.ticket_detail, name="detail"),
    path("<str:ticket_number>/download/", views.ticket_download, name="download"),
    path("boarding-pass/<int:pk>/", views.boarding_pass_detail, name="boarding_pass"),
    path("boarding-pass/<int:pk>/download/", views.boarding_pass_download, name="boarding_pass_download"),
]
