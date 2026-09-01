from django.db import models
from django.contrib.auth import get_user_model

# Create your models here.

user = get_user_model()

class Ticket(models.Model):
    TICKET_TYPE_CHOICES = [
        ("Infraestrutura", "infraestrutura"),
        ("Sistema", "sistema"),
        ("Outros", "outros"),
    ]

    label = models.CharField(
        max_length=20, choices=TICKET_TYPE_CHOICES, verbose_name="Tipo de chamado",
        null=False, blank=False, default="Outros"
    )
    nome = models.CharField(max_length=255, verbose_name="Insira um nome para o chamado")
    user = models.ForeignKey(to=user, unique=False, on_delete=models.CASCADE)
    descricao = models.TextField(
            verbose_name="Descreva o motivo do chamado"
    )
    

    def __str__(self):
        return self.nome


    class Meta:
        verbose_name = "Chamado"

