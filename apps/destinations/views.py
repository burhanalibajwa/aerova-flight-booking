from django.shortcuts import get_object_or_404, render

from .models import Destination


def destination_list(request):
    destinations = Destination.objects.all()
    return render(request, "destinations/list.html", {"destinations": destinations})


def destination_detail(request, slug):
    destination = get_object_or_404(Destination, slug=slug)
    related = Destination.objects.exclude(pk=destination.pk)[:3]
    return render(
        request,
        "destinations/detail.html",
        {"destination": destination, "related": related},
    )
