from django.db import models
from django.contrib.auth import get_user_model

# Create your models here.

user = get_user_model()

class Ticket(models.Model):
    nome = models.CharField(max_length=255, verbose_name="Insira um nome para o chamado")
    user = models.ForeignKey(to=user, unique=False, on_delete=models.CASCADE)
    descricao = models.TextField(
            verbose_name="Descreva o motivo do chamado"
    )
    

    def __str__(self):
        return self.nome


    class Meta:
        verbose_name = "Chamado"

