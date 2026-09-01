from django import forms

from .models import Ticket


class TicketForms(forms.ModelForm):
    nome = forms.CharField(max_length=255)
    descricao = forms.CharField(
        widget=forms.Textarea,
        help_text="Informe uma descrição do problema",
    )
    label = forms.ChoiceField(
        choices=Ticket.TICKET_TYPE_CHOICES,
        verbose_name="Tipo de chamado",
        initial="Outros"
    )

    class Meta:
        model = Ticket
        fields = ["nome", "descricao", "label"]
