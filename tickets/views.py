from django.shortcuts import render

from .models import Ticket

# Create your views here.

def ticket_list(request):
    tickets = Ticket.objects.all()
    return render(request, "tickets/detalhe_ticket", tickets)
