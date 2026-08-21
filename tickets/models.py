from django.db import models
from django.contrib.auth get_user_model

# Create your models here.

user = get_user_model()

class Ticket(models.Model):
    nome = models.CharField(max_length=255, verbose_name="Insira um nome para o chamado")
    user = models.OneToOneField(to=user, verbose_name="Usuario", related_name="chamado", on_delete=models.CASCADE,)
    descricao = models.TextField(
            verbose_name="Descreva o motivo do chamado"
     )
    


    def __str__(self):
        return self.nome


    class Meta:
        app_label = 'chamado'
        verbose_name = "Chamado"

