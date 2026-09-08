from django.core.exceptions import PermissionDenied
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import Q
from django.utils import timezone

from .models import Ticket

ALLOWED_ORDERING = {
    "created_at",
    "-created_at",
    "priority",
    "-priority",
    "status",
    "-status",
    "nome",
    "-nome",
    "updated_at",
    "-updated_at",
}


def is_admin_user(user):
    """Check if the user has administrative privileges (staff or superuser)."""
    return bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))


def get_queue_metrics():
    """Returns metric counters for actionable queues and resolution triage."""
    qs = Ticket.objects.all()
    return {
        "total": qs.count(),
        "actionable": qs.filter(status__in=[Ticket.Status.PENDING, Ticket.Status.IN_PROGRESS]).count(),
        "pending": qs.filter(status=Ticket.Status.PENDING).count(),
        "in_progress": qs.filter(status=Ticket.Status.IN_PROGRESS).count(),
        "resolved": qs.filter(status=Ticket.Status.RESOLVED).count(),
        "closed": qs.filter(status=Ticket.Status.CLOSED).count(),
    }


def get_admin_tickets(filters=None, ordering="-created_at", page=1, page_size=10):
    """
    Retrieve tickets intended for resolution workflows with filtering, sorting,
    and pagination.
    
    Filters supported:
      - queue: 'actionable' (default: PENDING & IN_PROGRESS), 'resolved', 'closed', 'all'
      - status: PENDING, IN_PROGRESS, RESOLVED, CLOSED
      - priority: LOW, MEDIUM, HIGH, URGENT
      - label: Infraestrutura, Sistema, Outros
      - q: search substring in title, description, or requester username/email
      - assigned_to: user id, 'unassigned', or 'me' (if user passed)
    """
    filters = filters or {}
    queryset = Ticket.objects.select_related("user", "assigned_to", "resolved_by")

    # Queue presets vs explicit status
    status_filter = filters.get("status")
    queue_filter = filters.get("queue", "actionable")

    if status_filter and status_filter in Ticket.Status.values:
        queryset = queryset.filter(status=status_filter)
    elif queue_filter == "actionable":
        queryset = queryset.filter(status__in=[Ticket.Status.PENDING, Ticket.Status.IN_PROGRESS])
    elif queue_filter == "pending":
        queryset = queryset.filter(status=Ticket.Status.PENDING)
    elif queue_filter == "in_progress":
        queryset = queryset.filter(status=Ticket.Status.IN_PROGRESS)
    elif queue_filter == "resolved":
        queryset = queryset.filter(status=Ticket.Status.RESOLVED)
    elif queue_filter == "closed":
        queryset = queryset.filter(status=Ticket.Status.CLOSED)
    elif queue_filter == "all":
        pass  # no status filter applied

    # Priority filter
    priority_filter = filters.get("priority")
    if priority_filter and priority_filter in Ticket.Priority.values:
        queryset = queryset.filter(priority=priority_filter)

    # Category / Label filter
    label_filter = filters.get("label")
    if label_filter and label_filter in Ticket.TicketType.values:
        queryset = queryset.filter(label=label_filter)

    # Keyword search
    search_query = filters.get("q")
    if search_query:
        search_query = search_query.strip()
        queryset = queryset.filter(
            Q(nome__icontains=search_query)
            | Q(descricao__icontains=search_query)
            | Q(user__username__icontains=search_query)
            | Q(user__email__icontains=search_query)
        )

    # Assigned To filter
    assigned_to = filters.get("assigned_to")
    if assigned_to == "unassigned":
        queryset = queryset.filter(assigned_to__isnull=True)
    elif assigned_to and str(assigned_to).isdigit():
        queryset = queryset.filter(assigned_to_id=int(assigned_to))

    # Ordering / Sorting
    if ordering not in ALLOWED_ORDERING:
        ordering = "-created_at"
    queryset = queryset.order_by(ordering)

    # Pagination
    try:
        page_size = max(1, min(int(page_size), 100))
    except (TypeError, ValueError):
        page_size = 10

    paginator = Paginator(queryset, page_size)
    try:
        page_obj = paginator.page(page)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    return page_obj, paginator


def resolve_ticket(ticket, admin_user, resolution_notes=""):
    """
    Resolves a ticket. Requires admin privileges.
    Sets status to RESOLVED, timestamps resolved_at, and records resolved_by.
    """
    if not is_admin_user(admin_user):
        raise PermissionDenied("Only authorized admins can resolve tickets.")

    ticket.status = Ticket.Status.RESOLVED
    ticket.resolved_by = admin_user
    ticket.resolved_at = timezone.now()

    if resolution_notes:
        clean_notes = resolution_notes.strip()
        if ticket.resolution_notes:
            ticket.resolution_notes += f"\n\n[Resolução por @{admin_user.username} em {timezone.now().strftime('%d/%m/%Y %H:%M')}]:\n{clean_notes}"
        else:
            ticket.resolution_notes = clean_notes

    ticket.save(update_fields=["status", "resolved_by", "resolved_at", "resolution_notes", "updated_at"])
    return ticket


def close_ticket(ticket, admin_user, resolution_notes=""):
    """
    Closes a ticket. Requires admin privileges.
    Sets status to CLOSED, timestamps closed_at, and records resolution details.
    """
    if not is_admin_user(admin_user):
        raise PermissionDenied("Only authorized admins can close tickets.")

    now = timezone.now()
    ticket.status = Ticket.Status.CLOSED
    ticket.closed_at = now

    if not ticket.resolved_at:
        ticket.resolved_at = now
        ticket.resolved_by = admin_user

    if resolution_notes:
        clean_notes = resolution_notes.strip()
        if ticket.resolution_notes:
            ticket.resolution_notes += f"\n\n[Fechamento por @{admin_user.username} em {now.strftime('%d/%m/%Y %H:%M')}]:\n{clean_notes}"
        else:
            ticket.resolution_notes = clean_notes

    ticket.save(update_fields=["status", "closed_at", "resolved_at", "resolved_by", "resolution_notes", "updated_at"])
    return ticket


def reopen_ticket(ticket, admin_user, reason=""):
    """
    Reopens a resolved or closed ticket back to PENDING. Requires admin privileges.
    """
    if not is_admin_user(admin_user):
        raise PermissionDenied("Only authorized admins can reopen tickets.")

    now = timezone.now()
    ticket.status = Ticket.Status.PENDING
    ticket.resolved_at = None
    ticket.closed_at = None

    if reason:
        reopen_note = f"\n\n[Reaberto por @{admin_user.username} em {now.strftime('%d/%m/%Y %H:%M')}]:\n{reason.strip()}"
        ticket.resolution_notes = (ticket.resolution_notes + reopen_note) if ticket.resolution_notes else reopen_note.strip()

    ticket.save(update_fields=["status", "resolved_at", "closed_at", "resolution_notes", "updated_at"])
    return ticket


def assign_ticket(ticket, admin_user, assignee):
    """
    Assigns a ticket to a staff member. Requires admin privileges.
    """
    if not is_admin_user(admin_user):
        raise PermissionDenied("Only authorized admins can assign tickets.")

    ticket.assigned_to = assignee
    if ticket.status == Ticket.Status.PENDING:
        ticket.status = Ticket.Status.IN_PROGRESS

    ticket.save(update_fields=["assigned_to", "status", "updated_at"])
    return ticket
