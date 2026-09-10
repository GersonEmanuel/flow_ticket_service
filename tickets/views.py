from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import TicketFilterForm, TicketForms, TicketResolutionForm
from .models import Ticket
from .services import (
    close_ticket,
    get_admin_tickets,
    get_queue_metrics,
    is_admin_user,
    reopen_ticket,
    resolve_ticket,
)


@login_required
def ticket_list(request):
    """
    List tickets view.
    Regular users see tickets created by themselves.
    Admins can also see their tickets and have a direct link to the resolution queue.
    """
    is_admin = is_admin_user(request.user)
    scope = request.GET.get("scope", "mine")

    if is_admin and scope == "all":
        tickets = Ticket.objects.select_related("user").all()
    else:
        tickets = Ticket.objects.filter(user=request.user)

    return render(
        request,
        "tickets/ticket_list.html",
        {
            "tickets": tickets,
            "is_admin": is_admin,
            "scope": scope,
        },
    )


@login_required
def create_ticket_view(request):
    """Create a new support ticket."""
    if request.method == "POST":
        form = TicketForms(request.POST)
        if form.is_valid():
            user_ticket = form.save(commit=False)
            user_ticket.user = request.user
            user_ticket.save()
            messages.success(request, f"Chamado #{user_ticket.public_id} criado com sucesso!")
            return redirect("tickets:ticket_detail", public_id=user_ticket.public_id)
    else:
        form = TicketForms()

    return render(request, "tickets/ticket_form.html", {"form": form})


@login_required
def ticket_detail(request, public_id):
    """
    Detailed view for a single ticket.
    Accessible only to the creator of the ticket and authorized administrators.
    Admins can resolve or close the ticket directly from this view.
    """
    ticket = Ticket.objects.get_ticket_by_public_id(public_id)
    ticket = get_object_or_404(
        Ticket.objects.select_related("user", "assigned_to", "resolved_by"),
        pk=ticket.pk,
    )

    is_admin = is_admin_user(request.user)
    is_owner = ticket.user == request.user

    # Access control: Must be owner or admin
    if not is_owner and not is_admin:
        raise PermissionDenied("Você não tem permissão para visualizar este chamado.")

    # Try to fetch requester profile for resident context
    requester_profile = getattr(ticket.user, "profile", None)

    resolution_form = TicketResolutionForm()

    return render(
        request,
        "tickets/ticket_detail.html",
        {
            "ticket": ticket,
            "is_admin": is_admin,
            "is_owner": is_owner,
            "requester_profile": requester_profile,
            "resolution_form": resolution_form,
        },
    )


@login_required
def admin_ticket_queue(request):
    """
    Dedicated admin triage and resolution queue.
    Only authorized admin users (is_staff or is_superuser) can access.
    Supports filtering by queue, status, priority, category, keyword search,
    sorting, and pagination.
    """
    if not is_admin_user(request.user):
        raise PermissionDenied("Acesso restrito para administradores.")

    filter_form = TicketFilterForm(request.GET or None)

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

    page_obj, paginator = get_admin_tickets(
        filters=filters,
        ordering=ordering,
        page=page,
        page_size=10,
    )

    metrics = get_queue_metrics()

    # Build querystring for pagination links (excluding page)
    query_params = request.GET.copy()
    query_params.pop("page", None)
    preserved_query = query_params.urlencode()

    return render(
        request,
        "tickets/admin_queue.html",
        {
            "page_obj": page_obj,
            "paginator": paginator,
            "tickets": page_obj.object_list,
            "filter_form": filter_form,
            "metrics": metrics,
            "current_queue": filters["queue"],
            "preserved_query": preserved_query,
            "ordering": ordering,
        },
    )


@login_required
@require_POST
def resolve_ticket_view(request, public_id):
    """Admin action to mark a ticket as resolved."""
    if not is_admin_user(request.user):
        raise PermissionDenied("Apenas administradores podem resolver chamados.")

    ticket = get_object_or_404(Ticket, public_id=public_id)
    notes = request.POST.get("resolution_notes", "").strip()

    resolve_ticket(ticket, request.user, resolution_notes=notes)
    messages.success(request, f"Chamado #{ticket.public_id} foi marcado como Resolvido com sucesso!")

    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url:
        return redirect(next_url)
    return redirect("tickets:ticket_detail", public_id=ticket.public_id)


@login_required
@require_POST
def close_ticket_view(request, public_id):
    """Admin action to close a ticket."""
    if not is_admin_user(request.user):
        raise PermissionDenied("Apenas administradores podem fechar chamados.")

    ticket = get_object_or_404(Ticket, public_id=public_id)
    notes = request.POST.get("resolution_notes", "").strip()

    close_ticket(ticket, request.user, resolution_notes=notes)
    messages.success(request, f"Chamado #{ticket.public_id} foi fechado com sucesso!")

    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url:
        return redirect(next_url)
    return redirect("tickets:ticket_detail", public_id=ticket.public_id)


@login_required
@require_POST
def reopen_ticket_view(request, public_id):
    """Admin action to reopen a ticket."""
    if not is_admin_user(request.user):
        raise PermissionDenied("Apenas administradores podem reabrir chamados.")

    ticket = get_object_or_404(Ticket, public_id=public_id)
    reason = request.POST.get("reason", "").strip()

    reopen_ticket(ticket, request.user, reason=reason)
    messages.info(request, f"Chamado #{ticket.public_id} foi reaberto e está com status Pendente.")

    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url:
        return redirect(next_url)
    return redirect("tickets:ticket_detail", public_id=ticket.public_id)
