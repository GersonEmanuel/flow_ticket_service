from django.contrib import admin
from .models import Ticket


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "nome",
        "label",
        "user",
        "status",
        "priority",
        "assigned_to",
        "created_at",
        "resolved_at",
    )
    list_filter = ("status", "priority", "label", "created_at")
    search_fields = ("nome", "descricao", "user__username", "user__email", "resolution_notes")
    list_editable = ("status", "priority")
    readonly_fields = ("created_at", "updated_at", "resolved_at", "closed_at")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
