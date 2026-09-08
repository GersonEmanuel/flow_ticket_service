from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import Profile

User = get_user_model()


class ProfileTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testresident", password="password123")
        self.profile = self.user.profile
        self.profile.location = "Bloco A"
        self.profile.lote = 12
        self.profile.area = "Residencial"
        self.profile.andar = 3
        self.profile.save()

    def test_profile_str(self):
        self.assertEqual(str(self.profile), "testresident")

    def test_my_profile_redirect(self):
        self.client.login(username="testresident", password="password123")
        response = self.client.get(reverse("accounts:my_profile"))
        self.assertRedirects(response, reverse("accounts:profile_detail", kwargs={"pk": self.profile.pk}))

    def test_profile_detail_view(self):
        self.client.login(username="testresident", password="password123")
        response = self.client.get(reverse("accounts:profile_detail", kwargs={"pk": self.profile.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "testresident")
        self.assertContains(response, "Bloco A")

    def test_edit_profile_view(self):
        self.client.login(username="testresident", password="password123")
        response = self.client.post(
            reverse("accounts:edit_profile", kwargs={"pk": self.profile.pk}),
            {
                "location": "Bloco B",
                "lote": 14,
                "area": "Comercial",
                "andar": 5,
            },
        )
        self.assertRedirects(response, reverse("accounts:profile_detail", kwargs={"pk": self.profile.pk}))
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.location, "Bloco B")
        self.assertEqual(self.profile.lote, 14)
