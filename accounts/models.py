from django.db import models
from django.contrib.auth import get_user_model
from django.urls import reverse

# Create your models here.

user_model = get_user_model()

class Profile(models.Model):
    user = models.OneToOneField(
        user_model, on_delete=models.CASCADE, related_name="profile"
    )
    location = models.CharField(max_length=30, blank=True)
    lote = models.IntegerField(blank=True, null=True)
    area = models.CharField(max_length=30, blank=True)
    andar = models.IntegerField(blank=True, null=True)


    def __str__(self):
        return self.user.username

    def get_absolute_url(self):
        return reverse("accounts:profile_detail", kwargs={"pk": self.pk})
