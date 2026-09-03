from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import TicketForms
from .models import Ticket


@login_required
def ticket_list(request):
    tickets = Ticket.objects.all()
    return render(request, "tickets/ticket_list.html", {"tickets": tickets})


@login_required
def create_ticket_view(request):
    if request.method == "POST":
        form = TicketForms(request.POST)
        if form.is_valid():
            user_ticket = form.save(commit=False)
            user_ticket.user = request.user
            user_ticket.save()
            return redirect("tickets:tickets_list")
    else:
        form = TicketForms()

    return render(request, "tickets/ticket_form.html", {"form": form})

