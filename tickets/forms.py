from django import forms
from .models import Ticket


class TicketForms(forms.ModelForm):
    nome = forms.CharField(
        max_length=255,
        label="Título do chamado",
        widget=forms.TextInput(attrs={"placeholder": "Ex: Queda de conexão na sala 102", "class": "form-control"}),
    )
    label = forms.ChoiceField(
        choices=Ticket.TicketType.choices,
        initial=Ticket.TicketType.OUTROS,
        label="Tipo de chamado",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    priority = forms.ChoiceField(
        choices=Ticket.Priority.choices,
        initial=Ticket.Priority.MEDIUM,
        label="Prioridade",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    descricao = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "Descreva com o máximo de detalhes o ocorrido...", "class": "form-control"}),
        label="Descrição do problema",
        help_text="Informe o motivo, local e gravidade do chamado.",
    )

    class Meta:
        model = Ticket
        fields = ["nome", "label", "priority", "descricao"]


class TicketResolutionForm(forms.Form):
    resolution_notes = forms.CharField(
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "placeholder": "Descreva os procedimentos realizados ou a justificativa para o encerramento...",
                "class": "form-control",
            }
        ),
        label="Notas de Resolução / Fechamento",
        required=False,
    )


class TicketFilterForm(forms.Form):
    QUEUE_CHOICES = [
        ("actionable", "Fila de Ação (Abertos / Em Andamento)"),
        ("all", "Todos os Chamados"),
        ("pending", "Somente Pendentes"),
        ("in_progress", "Somente Em Andamento"),
        ("resolved", "Somente Resolvidos"),
        ("closed", "Somente Fechados"),
    ]

    ORDERING_CHOICES = [
        ("-created_at", "Mais recentes primeiro"),
        ("created_at", "Mais antigos primeiro"),
        ("-priority", "Prioridade mais alta"),
        ("status", "Status"),
        ("nome", "Nome (A-Z)"),
    ]

    queue = forms.ChoiceField(choices=QUEUE_CHOICES, required=False, initial="actionable")
    priority = forms.ChoiceField(
        choices=[("", "Todas as prioridades")] + list(Ticket.Priority.choices),
        required=False,
    )
    label = forms.ChoiceField(
        choices=[("", "Todas as categorias")] + list(Ticket.TicketType.choices),
        required=False,
    )
    status = forms.ChoiceField(
        choices=[("", "Todos os status")] + list(Ticket.Status.choices),
        required=False,
    )
    q = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={"placeholder": "Buscar chamados..."}))
    ordering = forms.ChoiceField(choices=ORDERING_CHOICES, required=False, initial="-created_at")
