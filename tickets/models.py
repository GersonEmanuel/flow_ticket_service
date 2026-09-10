import uuid

from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone

User = get_user_model()

class TicketManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().select_related("user", "assigned_to", "resolved_by")

    def get_ticket_by_public_id(self, public_id):
        return self.get_queryset().get(public_id=public_id)

class Ticket(models.Model):

    objects = TicketManager()

    
    class TicketType(models.TextChoices):
        INFRAESTRUTURA = "Infraestrutura", "Infraestrutura"
        SISTEMA = "Sistema", "Sistema"
        OUTROS = "Outros", "Outros"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pendente"
        IN_PROGRESS = "IN_PROGRESS", "Em Andamento"
        RESOLVED = "RESOLVED", "Resolvido"
        CLOSED = "CLOSED", "Fechado"

    class Priority(models.TextChoices):
        LOW = "LOW", "Baixa"
        MEDIUM = "MEDIUM", "Média"
        HIGH = "HIGH", "Alta"
        URGENT = "URGENT", "Urgente"


    TICKET_TYPE_CHOICES = TicketType.choices

    public_id = models.UUIDField(
        default=uuid.uuid4, 
        editable=False, 
        unique=True, 
        verbose_name="ID Público"
    )

    label = models.CharField(
        max_length=20,
        choices=TicketType.choices,
        verbose_name="Tipo de chamado",
        null=False,
        blank=False,
        default=TicketType.OUTROS,
    )
    nome = models.CharField(max_length=255, verbose_name="Insira um nome para o chamado")
    user = models.ForeignKey(
        to=User,
        on_delete=models.CASCADE,
        related_name="tickets",
        verbose_name="Solicitante",
    )
    descricao = models.TextField(verbose_name="Descreva o motivo do chamado")

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
        verbose_name="Status",
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        db_index=True,
        verbose_name="Prioridade",
    )

    assigned_to = models.ForeignKey(
        to=User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_tickets",
        verbose_name="Atribuído a",
    )
    resolved_by = models.ForeignKey(
        to=User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="resolved_tickets",
        verbose_name="Resolvido por",
    )
    resolution_notes = models.TextField(
        blank=True,
        default="",
        verbose_name="Notas de Resolução",
    )

    created_at = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        verbose_name="Criado em",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Atualizado em",
    )
    resolved_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Resolvido em",
    )
    closed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Fechado em",
    )

    def __str__(self):
        return f"#{self.pk} - {self.nome} ({self.get_status_display()})"

    @property
    def is_actionable(self):
        return self.status in [self.Status.PENDING, self.Status.IN_PROGRESS]

    @property
    def can_be_resolved(self):
        return self.status in [self.Status.PENDING, self.Status.IN_PROGRESS]

    @property
    def can_be_closed(self):
        return self.status != self.Status.CLOSED

    class Meta:
        verbose_name = "Chamado"
        verbose_name_plural = "Chamados"
        ordering = ["-created_at"]


