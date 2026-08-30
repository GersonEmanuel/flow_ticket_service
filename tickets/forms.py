from django import forms

from .models import Ticket

class TicketForms(forms.ModelForm):
    nome = forms.CharField(
        max_lenght=255
    )
    
    descricao = forms.CharField(
        widget=forms.Textarea,
        help_text="Informe uma descrição do problema"
    )


    class Meta:
        model = Ticket   