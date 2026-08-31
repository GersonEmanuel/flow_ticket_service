from django.urls import path

from .views import create_ticket_view, ticket_list

app_name = "tickets"

urlpatterns = [
    path("", ticket_list, name="tickets_list"),
    path("create/", create_ticket_view, name='create_ticket'),
]
