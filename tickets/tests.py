import json
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import Client, TestCase
from django.urls import reverse

from .models import Ticket
from .services import (
    close_ticket,
    get_admin_tickets,
    get_queue_metrics,
    reopen_ticket,
    resolve_ticket,
)

User = get_user_model()


class TicketModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="resident1", password="password123")
        self.admin = User.objects.create_superuser(username="admin1", password="password123", email="admin@example.com")

    def test_ticket_creation_and_defaults(self):
        ticket = Ticket.objects.create(
            nome="Problema no elevador",
            descricao="Elevador travando no 3 andar",
            user=self.user,
            label=Ticket.TicketType.INFRAESTRUTURA,
        )
        self.assertEqual(ticket.status, Ticket.Status.PENDING)
        self.assertEqual(ticket.priority, Ticket.Priority.MEDIUM)
        self.assertTrue(ticket.is_actionable)
        self.assertTrue(ticket.can_be_resolved)
        self.assertTrue(ticket.can_be_closed)
        self.assertIn(ticket.nome, str(ticket))

    def test_status_properties(self):
        ticket = Ticket.objects.create(
            nome="Erro de login",
            descricao="Falha ao autenticar",
            user=self.user,
            status=Ticket.Status.RESOLVED,
        )
        self.assertFalse(ticket.is_actionable)
        self.assertFalse(ticket.can_be_resolved)
        self.assertTrue(ticket.can_be_closed)

        ticket.status = Ticket.Status.CLOSED
        ticket.save()
        self.assertFalse(ticket.is_actionable)
        self.assertFalse(ticket.can_be_closed)


class TicketServicesTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(username="admin_user", password="pwd")
        self.staff = User.objects.create_user(username="staff_user", password="pwd", is_staff=True)
        self.regular = User.objects.create_user(username="regular_user", password="pwd")

        # Create multiple tickets with varied statuses and priorities
        self.t1 = Ticket.objects.create(
            nome="Cabo de rede rompido",
            descricao="Sem rede no bloco B",
            user=self.regular,
            label=Ticket.TicketType.INFRAESTRUTURA,
            status=Ticket.Status.PENDING,
            priority=Ticket.Priority.HIGH,
        )
        self.t2 = Ticket.objects.create(
            nome="Erro no sistema financeiro",
            descricao="Boleto não emitido",
            user=self.regular,
            label=Ticket.TicketType.SISTEMA,
            status=Ticket.Status.IN_PROGRESS,
            priority=Ticket.Priority.URGENT,
        )
        self.t3 = Ticket.objects.create(
            nome="Lampada queimada",
            descricao="Corredor escuro",
            user=self.regular,
            label=Ticket.TicketType.OUTROS,
            status=Ticket.Status.RESOLVED,
            priority=Ticket.Priority.LOW,
        )
        self.t4 = Ticket.objects.create(
            nome="Dúvida sobre cadastro",
            descricao="Como alterar o andar?",
            user=self.regular,
            label=Ticket.TicketType.OUTROS,
            status=Ticket.Status.CLOSED,
            priority=Ticket.Priority.LOW,
        )

    def test_get_admin_tickets_actionable_queue(self):
        page_obj, paginator = get_admin_tickets(filters={"queue": "actionable"})
        results = list(page_obj.object_list)
        self.assertEqual(paginator.count, 2)
        self.assertIn(self.t1, results)
        self.assertIn(self.t2, results)
        self.assertNotIn(self.t3, results)
        self.assertNotIn(self.t4, results)

    def test_get_admin_tickets_filters(self):
        # Filter by priority
        page_obj, paginator = get_admin_tickets(filters={"priority": Ticket.Priority.URGENT})
        self.assertEqual(paginator.count, 1)
        self.assertEqual(page_obj.object_list[0], self.t2)

        # Filter by category/label
        page_obj, paginator = get_admin_tickets(filters={"label": Ticket.TicketType.INFRAESTRUTURA})
        self.assertEqual(paginator.count, 1)
        self.assertEqual(page_obj.object_list[0], self.t1)

        # Keyword search
        page_obj, paginator = get_admin_tickets(filters={"q": "boleto", "queue": "all"})
        self.assertEqual(paginator.count, 1)
        self.assertEqual(page_obj.object_list[0], self.t2)

    def test_get_queue_metrics(self):
        metrics = get_queue_metrics()
        self.assertEqual(metrics["total"], 4)
        self.assertEqual(metrics["actionable"], 2)
        self.assertEqual(metrics["pending"], 1)
        self.assertEqual(metrics["in_progress"], 1)
        self.assertEqual(metrics["resolved"], 1)
        self.assertEqual(metrics["closed"], 1)

    def test_resolve_ticket_service(self):
        # Deny regular user
        with self.assertRaises(PermissionDenied):
            resolve_ticket(self.t1, self.regular, "Tentativa não autorizada")

        # Allow staff / admin
        resolved = resolve_ticket(self.t1, self.staff, "Fibra emendada e testada.")
        self.assertEqual(resolved.status, Ticket.Status.RESOLVED)
        self.assertEqual(resolved.resolved_by, self.staff)
        self.assertIsNotNone(resolved.resolved_at)
        self.assertIn("Fibra emendada", resolved.resolution_notes)

    def test_close_ticket_service(self):
        with self.assertRaises(PermissionDenied):
            close_ticket(self.t2, self.regular, "Tentativa não autorizada")

        closed = close_ticket(self.t2, self.admin, "Encerrado com sucesso.")
        self.assertEqual(closed.status, Ticket.Status.CLOSED)
        self.assertIsNotNone(closed.closed_at)
        self.assertIn("Encerrado com sucesso", closed.resolution_notes)

    def test_reopen_ticket_service(self):
        reopened = reopen_ticket(self.t3, self.admin, reason="Lâmpada voltou a piscar.")
        self.assertEqual(reopened.status, Ticket.Status.PENDING)
        self.assertIsNone(reopened.resolved_at)
        self.assertIn("Lâmpada voltou a piscar", reopened.resolution_notes)


class TicketViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.resident = User.objects.create_user(username="resident", password="password123")
        self.other_resident = User.objects.create_user(username="other", password="password123")
        self.admin = User.objects.create_superuser(username="admin", password="password123")

        self.resident_ticket = Ticket.objects.create(
            nome="Vazamento no banheiro",
            descricao="Cano furado",
            user=self.resident,
            label=Ticket.TicketType.INFRAESTRUTURA,
            status=Ticket.Status.PENDING,
            priority=Ticket.Priority.HIGH,
        )
        self.other_ticket = Ticket.objects.create(
            nome="Outro chamado",
            descricao="Outro problema",
            user=self.other_resident,
            label=Ticket.TicketType.OUTROS,
            status=Ticket.Status.PENDING,
        )

    def test_ticket_list_shows_only_user_tickets_for_regular_user(self):
        self.client.login(username="resident", password="password123")
        response = self.client.get(reverse("tickets:tickets_list"))
        self.assertEqual(response.status_code, 200)
        tickets = list(response.context["tickets"])
        self.assertIn(self.resident_ticket, tickets)
        self.assertNotIn(self.other_ticket, tickets)

    def test_create_ticket_view(self):
        self.client.login(username="resident", password="password123")
        response = self.client.post(
            reverse("tickets:create_ticket"),
            {
                "nome": "Novo chamado de teste",
                "descricao": "Descrição detalhada do chamado",
                "label": Ticket.TicketType.SISTEMA,
                "priority": Ticket.Priority.URGENT,
            },
        )
        new_ticket = Ticket.objects.filter(nome="Novo chamado de teste").first()
        self.assertIsNotNone(new_ticket)
        self.assertEqual(new_ticket.user, self.resident)
        self.assertEqual(new_ticket.priority, Ticket.Priority.URGENT)
        self.assertRedirects(response, reverse("tickets:ticket_detail", kwargs={"pk": new_ticket.pk}))

    def test_ticket_detail_permissions(self):
        # Requester can access own ticket
        self.client.login(username="resident", password="password123")
        response = self.client.get(reverse("tickets:ticket_detail", kwargs={"pk": self.resident_ticket.pk}))
        self.assertEqual(response.status_code, 200)

        # Other resident CANNOT access stranger's ticket -> 403 Forbidden
        response_forbidden = self.client.get(reverse("tickets:ticket_detail", kwargs={"pk": self.other_ticket.pk}))
        self.assertEqual(response_forbidden.status_code, 403)

        # Admin CAN access any ticket
        self.client.login(username="admin", password="password123")
        response_admin = self.client.get(reverse("tickets:ticket_detail", kwargs={"pk": self.resident_ticket.pk}))
        self.assertEqual(response_admin.status_code, 200)

    def test_admin_queue_permissions(self):
        # Non-admin gets 403 Forbidden
        self.client.login(username="resident", password="password123")
        response = self.client.get(reverse("tickets:admin_ticket_queue"))
        self.assertEqual(response.status_code, 403)

        # Admin gets 200 OK
        self.client.login(username="admin", password="password123")
        response_admin = self.client.get(reverse("tickets:admin_ticket_queue"))
        self.assertEqual(response_admin.status_code, 200)
        self.assertIn("page_obj", response_admin.context)
        self.assertIn("metrics", response_admin.context)

    def test_admin_resolve_and_close_views(self):
        # Non-admin attempting to resolve returns 403
        self.client.login(username="resident", password="password123")
        forbidden_res = self.client.post(
            reverse("tickets:resolve_ticket", kwargs={"pk": self.resident_ticket.pk}),
            {"resolution_notes": "Tentativa de fechar"},
        )
        self.assertEqual(forbidden_res.status_code, 403)

        # Admin can resolve
        self.client.login(username="admin", password="password123")
        resolve_res = self.client.post(
            reverse("tickets:resolve_ticket", kwargs={"pk": self.resident_ticket.pk}),
            {"resolution_notes": "Trocada a vedação da conexão."},
        )
        self.resident_ticket.refresh_from_db()
        self.assertEqual(self.resident_ticket.status, Ticket.Status.RESOLVED)
        self.assertIn("Trocada a vedação", self.resident_ticket.resolution_notes)

        # Admin can close
        close_res = self.client.post(
            reverse("tickets:close_ticket", kwargs={"pk": self.resident_ticket.pk}),
            {"resolution_notes": "Validação com morador OK."},
        )
        self.resident_ticket.refresh_from_db()
        self.assertEqual(self.resident_ticket.status, Ticket.Status.CLOSED)
        self.assertIsNotNone(self.resident_ticket.closed_at)

        # Admin can reopen
        reopen_res = self.client.post(
            reverse("tickets:reopen_ticket", kwargs={"pk": self.resident_ticket.pk}),
            {"reason": "Vazamento persistiu"},
        )
        self.resident_ticket.refresh_from_db()
        self.assertEqual(self.resident_ticket.status, Ticket.Status.PENDING)


class TicketAPITest(TestCase):
    def setUp(self):
        self.client = Client()
        self.resident = User.objects.create_user(username="resident_api", password="password123", email="res@test.com")
        self.admin = User.objects.create_superuser(username="admin_api", password="password123", email="adm@test.com")

        self.ticket = Ticket.objects.create(
            nome="API Test Ticket",
            descricao="Test description for API",
            user=self.resident,
            label=Ticket.TicketType.SISTEMA,
            status=Ticket.Status.PENDING,
            priority=Ticket.Priority.HIGH,
        )

    def test_api_admin_tickets_authorization(self):
        # Unauthenticated -> 403
        res = self.client.get(reverse("tickets:api_admin_tickets"))
        self.assertEqual(res.status_code, 403)

        # Regular user -> 403
        self.client.login(username="resident_api", password="password123")
        res = self.client.get(reverse("tickets:api_admin_tickets"))
        self.assertEqual(res.status_code, 403)

        # Admin user -> 200 with structured JSON
        self.client.login(username="admin_api", password="password123")
        res = self.client.get(reverse("tickets:api_admin_tickets") + "?queue=actionable")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["results"][0]["id"], self.ticket.id)
        self.assertEqual(data["results"][0]["requester"]["username"], "resident_api")

    def test_api_ticket_detail_permissions(self):
        # Requester can view
        self.client.login(username="resident_api", password="password123")
        res = self.client.get(reverse("tickets:api_ticket_detail", kwargs={"pk": self.ticket.pk}))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["nome"], "API Test Ticket")

        # Admin can view
        self.client.login(username="admin_api", password="password123")
        res = self.client.get(reverse("tickets:api_ticket_detail", kwargs={"pk": self.ticket.pk}))
        self.assertEqual(res.status_code, 200)

    def test_api_resolve_and_close(self):
        # Non-admin denied
        self.client.login(username="resident_api", password="password123")
        res_deny = self.client.post(
            reverse("tickets:api_resolve_ticket", kwargs={"pk": self.ticket.pk}),
            json.dumps({"resolution_notes": "Attempt"}),
            content_type="application/json",
        )
        self.assertEqual(res_deny.status_code, 403)

        # Admin resolve
        self.client.login(username="admin_api", password="password123")
        res_resolve = self.client.post(
            reverse("tickets:api_resolve_ticket", kwargs={"pk": self.ticket.pk}),
            json.dumps({"resolution_notes": "Resolved via API"}),
            content_type="application/json",
        )
        self.assertEqual(res_resolve.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.RESOLVED)

        # Admin close
        res_close = self.client.post(
            reverse("tickets:api_close_ticket", kwargs={"pk": self.ticket.pk}),
            json.dumps({"resolution_notes": "Closed via API"}),
            content_type="application/json",
        )
        self.assertEqual(res_close.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.CLOSED)
