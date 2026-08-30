from django.urls import path

from .views import (tickets_list_view, create_ticket_view)

app_name = "tickets"

urlpatterns = [

    path("", tickets_list_view, name="tickets_list"),
    path("create/", create_ticket_view, name='create_ticket')
    
]
