from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, render

from .models import BoardingPass, Ticket


def _can_view(request, booking):
    if request.user.is_authenticated and booking.user_id == request.user.id:
        return True
    return request.session.get(f"managed_{booking.pnr}", False)


@login_required
def ticket_detail(request, ticket_number):
    ticket = get_object_or_404(Ticket, ticket_number=ticket_number)
    if not _can_view(request, ticket.booking):
        raise Http404
    return render(
        request,
        "tickets/ticket.html",
        {"ticket": ticket, "booking": ticket.booking, "legs": ticket.booking.all_legs},
    )


@login_required
def ticket_download(request, ticket_number):
    ticket = get_object_or_404(Ticket, ticket_number=ticket_number)
    if not _can_view(request, ticket.booking) or not ticket.pdf_file:
        raise Http404
    return FileResponse(ticket.pdf_file.open("rb"), as_attachment=True, filename=f"AEROVA-{ticket.ticket_number}.pdf")


def boarding_pass_detail(request, pk):
    bp = get_object_or_404(BoardingPass, pk=pk)
    if not _can_view(request, bp.ticket.booking):
        raise Http404
    return render(request, "tickets/boarding_pass.html", {"boarding_pass": bp})


def boarding_pass_download(request, pk):
    bp = get_object_or_404(BoardingPass, pk=pk)
    if not _can_view(request, bp.ticket.booking) or not bp.pdf_file:
        raise Http404
    return FileResponse(
        bp.pdf_file.open("rb"),
        as_attachment=True,
        filename=f"AEROVA-boardingpass-{bp.ticket.ticket_number}.pdf",
    )
