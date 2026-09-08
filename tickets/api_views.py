import json
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import Ticket
from .services import (
    close_ticket,
    get_admin_tickets,
    is_admin_user,
    reopen_ticket,
    resolve_ticket,
)


def serialize_ticket(ticket):
    """Serialize a Ticket instance into a JSON-compatible dictionary."""
    requester_data = {
        "id": ticket.user.id,
        "username": ticket.user.username,
        "email": ticket.user.email,
        "full_name": ticket.user.get_full_name() or ticket.user.username,
    }

    assigned_data = None
    if ticket.assigned_to:
        assigned_data = {
            "id": ticket.assigned_to.id,
            "username": ticket.assigned_to.username,
        }

    resolved_by_data = None
    if ticket.resolved_by:
        resolved_by_data = {
            "id": ticket.resolved_by.id,
            "username": ticket.resolved_by.username,
        }

    return {
        "id": ticket.id,
        "nome": ticket.nome,
        "descricao": ticket.descricao,
        "label": ticket.label,
        "status": ticket.status,
        "status_display": ticket.get_status_display(),
        "priority": ticket.priority,
        "priority_display": ticket.get_priority_display(),
        "requester": requester_data,
        "assigned_to": assigned_data,
        "resolved_by": resolved_by_data,
        "resolution_notes": ticket.resolution_notes,
        "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
        "updated_at": ticket.updated_at.isoformat() if ticket.updated_at else None,
        "resolved_at": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
        "closed_at": ticket.closed_at.isoformat() if ticket.closed_at else None,
        "is_actionable": ticket.is_actionable,
        "can_be_resolved": ticket.can_be_resolved,
        "can_be_closed": ticket.can_be_closed,
    }


def parse_json_body(request):
    """Safely parse request body as JSON."""
    if not request.body:
        return {}
    try:
        return json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return {}


@require_http_methods(["GET"])
def api_admin_tickets(request):
    """
    API endpoint for admins to retrieve tickets intended for resolution workflows.
    Supports filtering by queue, status, priority, label, keyword search,
    sorting, and pagination.
    """
    if not is_admin_user(request.user):
        return JsonResponse(
            {"error": "Forbidden", "detail": "Admin access required."},
            status=403,
        )

    filters = {
        "queue": request.GET.get("queue", "actionable"),
        "status": request.GET.get("status"),
        "priority": request.GET.get("priority"),
        "label": request.GET.get("label"),
        "q": request.GET.get("q"),
        "assigned_to": request.GET.get("assigned_to"),
    }
    ordering = request.GET.get("ordering", "-created_at")
    page = request.GET.get("page", 1)
    page_size = request.GET.get("page_size", 10)

    page_obj, paginator = get_admin_tickets(
        filters=filters,
        ordering=ordering,
        page=page,
        page_size=page_size,
    )

    data = {
        "count": paginator.count,
        "num_pages": paginator.num_pages,
        "current_page": page_obj.number,
        "page_size": paginator.per_page,
        "has_next": page_obj.has_next(),
        "has_previous": page_obj.has_previous(),
        "results": [serialize_ticket(t) for t in page_obj.object_list],
    }
    return JsonResponse(data)


@require_http_methods(["GET"])
def api_ticket_detail(request, pk):
    """
    API endpoint to retrieve detailed information for a single ticket.
    Accessible only to the ticket requester and authorized admins.
    """
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Unauthorized", "detail": "Authentication required."}, status=401)

    ticket = get_object_or_404(Ticket.objects.select_related("user", "assigned_to", "resolved_by"), pk=pk)

    # Permission check: Requester or Admin
    if ticket.user != request.user and not is_admin_user(request.user):
        return JsonResponse(
            {"error": "Forbidden", "detail": "You do not have permission to view this ticket."},
            status=403,
        )

    return JsonResponse(serialize_ticket(ticket))


@require_http_methods(["POST"])
def api_resolve_ticket(request, pk):
    """
    API endpoint for admins to resolve a ticket.
    """
    if not is_admin_user(request.user):
        return JsonResponse(
            {"error": "Forbidden", "detail": "Only authorized admins can resolve tickets."},
            status=403,
        )

    ticket = get_object_or_404(Ticket, pk=pk)
    payload = parse_json_body(request)
    notes = payload.get("resolution_notes") or request.POST.get("resolution_notes", "")

    try:
        resolved = resolve_ticket(ticket, request.user, resolution_notes=notes)
        return JsonResponse({
            "message": "Ticket resolved successfully.",
            "ticket": serialize_ticket(resolved),
        })
    except PermissionDenied as e:
        return JsonResponse({"error": "Forbidden", "detail": str(e)}, status=403)


@require_http_methods(["POST"])
def api_close_ticket(request, pk):
    """
    API endpoint for admins to close a ticket.
    """
    if not is_admin_user(request.user):
        return JsonResponse(
            {"error": "Forbidden", "detail": "Only authorized admins can close tickets."},
            status=403,
        )

    ticket = get_object_or_404(Ticket, pk=pk)
    payload = parse_json_body(request)
    notes = payload.get("resolution_notes") or request.POST.get("resolution_notes", "")

    try:
        closed = close_ticket(ticket, request.user, resolution_notes=notes)
        return JsonResponse({
            "message": "Ticket closed successfully.",
            "ticket": serialize_ticket(closed),
        })
    except PermissionDenied as e:
        return JsonResponse({"error": "Forbidden", "detail": str(e)}, status=403)


@require_http_methods(["POST"])
def api_reopen_ticket(request, pk):
    """
    API endpoint for admins to reopen a ticket.
    """
    if not is_admin_user(request.user):
        return JsonResponse(
            {"error": "Forbidden", "detail": "Only authorized admins can reopen tickets."},
            status=403,
        )

    ticket = get_object_or_404(Ticket, pk=pk)
    payload = parse_json_body(request)
    reason = payload.get("reason") or request.POST.get("reason", "")

    try:
        reopened = reopen_ticket(ticket, request.user, reason=reason)
        return JsonResponse({
            "message": "Ticket reopened successfully.",
            "ticket": serialize_ticket(reopened),
        })
    except PermissionDenied as e:
        return JsonResponse({"error": "Forbidden", "detail": str(e)}, status=403)
