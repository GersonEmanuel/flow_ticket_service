# Functional and Non-Functional Requirements

This document describes the requirements for **Flow Ticket Service** based on the
current Django implementation in `accounts/`, `tickets/`, and `ticket_service/`.
Requirement IDs are intended to support traceability from business behavior to
routes, services, models, and tests.

## Scope and actors

- **Requester / resident**: authenticated user who creates and follows their own
  support tickets and maintains their profile.
- **Administrator / attendant**: authenticated user with `is_staff=True` or
  `is_superuser=True`; manages the operational queue and ticket lifecycle.
- **HTTP/API client**: an external consumer of the JSON ticket endpoints.
- **Authentication provider**: Django authentication and django-allauth, including
  the configured Google provider.

## Functional requirements

### Identity and profile management

| ID | Requirement | Acceptance criteria | Implementation evidence |
| :--- | :--- | :--- | :--- |
| FR-01 | The system shall require authentication for ticket and profile web pages. | Anonymous access is redirected to login by `login_required`. | `tickets/views.py`, `accounts/views.py` |
| FR-02 | The system shall support Django account authentication and the configured allauth providers. | Users can authenticate through the configured authentication backends. | `ticket_service/settings.py`, `ticket_service/urls.py` |
| FR-03 | The system shall create a profile for a newly created user. | A new user receives one `Profile` record through the post-save signal. | `accounts/signals.py`, `accounts/models.py` |
| FR-04 | A user shall be able to view and edit profile location, lot, area, and floor data. | Valid profile data is persisted and the user is redirected to the profile detail page. | `accounts/forms.py`, `accounts/views.py` |

### Ticket creation and requester portal

| ID | Requirement | Acceptance criteria | Implementation evidence |
| :--- | :--- | :--- | :--- |
| FR-05 | An authenticated user shall be able to create a ticket with title, category, priority, and description. | Valid submission creates a ticket owned by the authenticated user and redirects to its detail page. | `tickets/forms.py`, `tickets/views.py` |
| FR-06 | New tickets shall start in `PENDING` status. | A ticket created without an explicit status has `PENDING` status and is actionable. | `tickets/models.py`, `tickets/tests.py` |
| FR-07 | A regular user shall see only tickets they created in the default ticket list. | Tickets belonging to other users are not included in the regular user's list. | `tickets/views.py`, `tickets/tests.py` |
| FR-08 | A requester shall be able to view the detail of their own ticket. | The requester receives the ticket detail page and lifecycle data. | `tickets/views.py` |
| FR-09 | A regular user shall not view or modify another user's ticket. | Unauthorized detail and lifecycle actions return HTTP 403. | `tickets/views.py`, `tickets/tests.py` |

### Administrative triage and lifecycle

| ID | Requirement | Acceptance criteria | Implementation evidence |
| :--- | :--- | :--- | :--- |
| FR-10 | Administrators shall access a dedicated ticket queue. | Staff or superusers can access `/queue/`; non-administrators receive HTTP 403. | `tickets/urls.py`, `tickets/views.py` |
| FR-11 | The queue shall provide operational metrics. | The queue exposes total, actionable, pending, in-progress, resolved, and closed counts. | `tickets/services.py`, `tickets/views.py` |
| FR-12 | Administrators shall filter the queue by queue preset, status, priority, category, assignee, and text search. | Supported filters constrain the returned queryset without exposing invalid choices. | `tickets/services.py`, `tickets/forms.py` |
| FR-13 | Administrators shall sort and paginate queue results. | Unsupported ordering falls back to newest-first; page size is bounded from 1 to 100. | `tickets/services.py` |
| FR-14 | Administrators shall assign tickets to an attendant. | Assignment is persisted and a pending ticket becomes `IN_PROGRESS`. | `tickets/services.py` |
| FR-15 | Administrators shall resolve tickets with optional resolution notes. | The ticket becomes `RESOLVED`, records `resolved_by` and `resolved_at`, and preserves notes. | `tickets/services.py` |
| FR-16 | Administrators shall close tickets with optional closing notes. | The ticket becomes `CLOSED`, records `closed_at`, and sets resolution metadata when absent. | `tickets/services.py` |
| FR-17 | Administrators shall reopen resolved or closed tickets. | The ticket returns to `PENDING`, resolution and closure timestamps are cleared, and the reason is retained in notes. | `tickets/services.py` |
| FR-18 | Only administrators shall execute assignment and lifecycle actions. | Non-administrative users receive `PermissionDenied` or HTTP 403 for web and API actions. | `tickets/services.py`, `tickets/views.py`, `tickets/api_views.py` |

### API integration

| ID | Requirement | Acceptance criteria | Implementation evidence |
| :--- | :--- | :--- | :--- |
| FR-19 | The system shall expose a paginated administrative ticket endpoint. | `GET /tickets/api/admin/tickets/` returns counts, page metadata, and serialized results for administrators. | `tickets/api_views.py`, `tickets/urls.py` |
| FR-20 | The system shall expose a permission-controlled ticket detail endpoint. | `GET /tickets/api/tickets/<id>/` is available only to the requester or an administrator. | `tickets/api_views.py` |
| FR-21 | The system shall expose API actions to resolve, close, and reopen tickets. | The POST endpoints apply the same service-layer rules as the web actions and return the updated serialized ticket. | `tickets/api_views.py`, `tickets/urls.py` |
| FR-22 | API responses shall include ticket state and actor metadata. | Serialization includes status, priority, requester, assignee, resolver, notes, timestamps, and lifecycle capability flags. | `tickets/api_views.py` |

## Non-functional requirements

The following requirements describe quality attributes and operating constraints
for the system. Items marked **baseline** are directly supported by the current
repository; deployment-specific targets should be confirmed before production use.

### Security and access control

| ID | Requirement | Acceptance criteria | Status |
| :--- | :--- | :--- | :--- |
| NFR-01 | Access control shall be enforced server-side for every protected web and API operation. | Authentication and ownership/administrator checks cannot be bypassed through URL or API calls. | Baseline |
| NFR-02 | Administrator privileges shall use a single shared rule. | Staff and superusers are accepted; regular users are rejected consistently by views and services. | Baseline |
| NFR-03 | State-changing web actions shall accept POST requests only. | Resolve, close, and reopen web routes reject other HTTP methods. | Baseline |
| NFR-04 | Secrets and environment-specific settings shall be externalized before production. | `SECRET_KEY`, debug mode, allowed hosts, database, and OAuth credentials are supplied through deployment configuration rather than committed defaults. | Required hardening |
| NFR-05 | Production deployment shall disable debug output and configure trusted hosts, HTTPS, secure cookies, CSRF, and HSTS according to the deployment environment. | Security checks pass with production settings enabled. | Required hardening |

### Correctness and data integrity

| ID | Requirement | Acceptance criteria | Status |
| :--- | :--- | :--- | :--- |
| NFR-06 | Ticket status transitions shall be centralized in the service layer. | Web and API paths produce the same state, timestamps, actor, and note behavior. | Baseline |
| NFR-07 | Ticket ownership and actor relationships shall remain referentially valid. | User deletion cascades tickets where configured; optional assignee and resolver references are set null rather than blocking deletion. | Baseline |
| NFR-08 | All persisted timestamps shall be timezone-aware and consistently stored in UTC. | Ticket timestamps use Django timezone utilities and `USE_TZ=True`. | Baseline |
| NFR-09 | Invalid filters, ordering values, page numbers, and page sizes shall fail safely. | Invalid ordering falls back to `-created_at`; invalid pagination is normalized without an unhandled exception. | Baseline |

### Performance and scalability

| ID | Requirement | Acceptance criteria | Status |
| :--- | :--- | :--- | :--- |
| NFR-10 | Queue queries shall avoid unnecessary related-user queries. | Administrative list queries use `select_related` for requester, assignee, and resolver. | Baseline |
| NFR-11 | Queue responses shall be bounded. | Web and API pagination prevents an unbounded result set; API page size must remain capped at 100. | Baseline |
| NFR-12 | Production deployments shall define measurable response-time and concurrency targets. | A load test documents target latency for ticket creation, detail, queue, and lifecycle actions. | Deployment target |
| NFR-13 | The persistence layer shall support the expected operational ticket volume. | Before production scale-up, evaluate SQLite limitations and migrate to a supported server database if concurrent writes or volume require it. | Deployment target |

### Availability, maintainability, and observability

| ID | Requirement | Acceptance criteria | Status |
| :--- | :--- | :--- | :--- |
| NFR-14 | The application shall expose actionable errors rather than silently accepting failed operations. | Validation errors are shown to users; authorization failures return explicit 403/401 responses. | Baseline |
| NFR-15 | Core business behavior shall be regression-tested. | Automated tests cover models, service transitions, web permissions, and API permissions/actions. | Baseline |
| NFR-16 | Documentation shall remain synchronized with the public routes and lifecycle states. | README and architecture diagrams are updated when routes, actors, entities, or transitions change. | Repository practice |
| NFR-17 | Production operation shall include structured logging, error monitoring, backups, and restore procedures. | Operators can identify failed requests and restore ticket data within an agreed recovery objective. | Deployment target |
| NFR-18 | The service shall be deployable through the documented setup commands. | Dependencies install from `requirements.txt`; migrations and tests run through Django management commands. | Baseline |

## Ticket state model

The supported lifecycle states are:

```text
PENDING -> IN_PROGRESS -> RESOLVED -> CLOSED
    ^          |              |          |
    |          |              +----------+
    +----------+--------------------------  (reopen)
```

- `PENDING`: newly created or reopened ticket awaiting action.
- `IN_PROGRESS`: assigned or actively being handled.
- `RESOLVED`: technical work was recorded as complete.
- `CLOSED`: the ticket was definitively closed.

## Traceability

| Area | Primary source files | Test coverage |
| :--- | :--- | :--- |
| Ticket domain and state | `tickets/models.py`, `tickets/services.py` | `TicketModelTest`, `TicketServicesTest` |
| Web portal and RBAC | `tickets/views.py`, `tickets/urls.py` | `TicketViewsTest` |
| JSON API and RBAC | `tickets/api_views.py`, `tickets/urls.py` | `TicketAPITest` |
| Resident profiles | `accounts/models.py`, `accounts/views.py`, `accounts/signals.py` | `ProfileTests` |
| Runtime configuration | `ticket_service/settings.py`, `ticket_service/urls.py` | Django checks and integration tests |

