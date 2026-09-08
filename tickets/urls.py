from django.urls import path

from .api_views import (
    api_admin_tickets,
    api_close_ticket,
    api_reopen_ticket,
    api_resolve_ticket,
    api_ticket_detail,
)
from .views import (
    admin_ticket_queue,
    close_ticket_view,
    create_ticket_view,
    reopen_ticket_view,
    resolve_ticket_view,
    ticket_detail,
    ticket_list,
)

app_name = "tickets"

urlpatterns = [
    # Web UI views
    path("", ticket_list, name="tickets_list"),
    path("create/", create_ticket_view, name="create_ticket"),
    path("queue/", admin_ticket_queue, name="admin_ticket_queue"),
    path("<int:pk>/", ticket_detail, name="ticket_detail"),
    path("<int:pk>/resolve/", resolve_ticket_view, name="resolve_ticket"),
    path("<int:pk>/close/", close_ticket_view, name="close_ticket"),
    path("<int:pk>/reopen/", reopen_ticket_view, name="reopen_ticket"),
    
    # REST API endpoints
    path("api/admin/tickets/", api_admin_tickets, name="api_admin_tickets"),
    path("api/tickets/<int:pk>/", api_ticket_detail, name="api_ticket_detail"),
    path("api/tickets/<int:pk>/resolve/", api_resolve_ticket, name="api_resolve_ticket"),
    path("api/tickets/<int:pk>/close/", api_close_ticket, name="api_close_ticket"),
    path("api/tickets/<int:pk>/reopen/", api_reopen_ticket, name="api_reopen_ticket"),
]
