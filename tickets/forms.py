from django import forms

from .models import Ticket


class TicketForms(forms.ModelForm):
    nome = forms.CharField(max_length=255)
    descricao = forms.CharField(
        widget=forms.Textarea,
        help_text="Informe uma descrição do problema",
    )

    class Meta:
        model = Ticket
        fields = ["nome", "descricao"]
