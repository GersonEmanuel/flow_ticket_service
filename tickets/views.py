from django.shortcuts import render, redirect

from .models import Ticket
from .forms import TicketForms

# Create your views here.

def ticket_list(request):
    tickets = Ticket.objects.all()
    return render(request, "tickets/ticket_list", tickets)


def create_ticket_view(request):
    if request.method == "POST":
        form = TicketForms(request.POST)
        if form.is_valid():
            user_ticket = form.save(commit=False)
            user_ticket.user = request.user
            user_ticket.save()
            return redirect('tickets:tickets_list')

    form = TicketForms()

    return render(request, 'tickets/ticket_list', form)
        
