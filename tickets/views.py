from django.shortcuts import render, redirect

from .models import Ticket
from .forms import TicketForms

# Create your views here.

def ticket_list(request):
    tickets = Ticket.objects.all()
    return render(request, "tickets/detalhe_ticket", tickets)


def create_ticket_view(request):
    if request.method == "POST":
        form = TicketForms(request.POST)
        if form.is_valid()
        user_ticket = form.save(commit=False)
        user_ticket.user = request.user
        user_ticket.user()
        return redirect('tickets:tickets')

    form = TicketForms()

    return render(request, 'tickets/tickets_list', form)
        
