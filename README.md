# Flow Ticket Service

Um sistema completo e robusto de gerenciamento de chamados de suporte, atendimento e triagem técnica para condomínios e organizações, desenvolvido com **Django**, arquitetura em camadas e controle de acesso baseado em papéis (**RBAC**).

---

## 📋 Sumário

- [Visão Geral](#-visão-geral)
- [Fluxo do Ciclo de Vida do Chamado](#-fluxo-do-ciclo-de-vida-do-chamado)
- [Funcionalidades Principais](#-funcionalidades-principais)
  - [1. Fila de Resolução do Administrador (Issue #6)](#1-fila-de-resolução-do-administrador-issue-6)
  - [2. Visualização Detalhada & Fluxo de Resolução e Fechamento](#2-visualização-detalhada--fluxo-de-resolução-e-fechamento)
  - [3. Portal do Solicitante / Morador](#3-portal-do-solicitante--morador)
  - [4. Segurança & Controle de Acesso (RBAC)](#4-segurança--controle-de-acesso-rbac)
- [Endpoints da API REST](#-endpoints-da-api-rest)
- [Arquitetura do Projeto](#-arquitetura-do-projeto)
- [Diagramas da Arquitetura](#-diagramas-da-arquitetura)
- [Requisitos Funcionais e Não Funcionais](#-requisitos-funcionais-e-não-funcionais)
- [Guia de Instalação e Execução](#-guia-de-instalação-e-execução)
- [Executando os Testes Automatizados](#-executando-os-testes-automatizados)
- [Licença](#-licença)

---

## 🌟 Visão Geral

O **Flow Ticket Service** organiza e agiliza o atendimento de demandas operacionais e de infraestrutura. Moradores e usuários autenticados registram chamados especificando título, categoria, prioridade e descrição. Administradores e atendentes técnicos contam com uma central unificada de triagem operacional com métricas em tempo real, filtros por filas acionáveis, paginação, busca textual e ferramentas para resolução e encerramento com registro formal de apontamentos técnicos.

---

## 🔄 Fluxo do Ciclo de Vida do Chamado

```mermaid
flowchart TD
    A[👤 Usuário/Morador cria o Chamado] -->|Status inicial: PENDENTE| B(📥 Fila de Ação do Administrador)
    B -->|Admin inicia atendimento| C[🔧 Status: EM ANDAMENTO]
    B -->|Admin aplica correção direta| D[✅ Status: RESOLVIDO]
    C -->|Admin registra apontamento técnico| D
    D -->|Validação concluída| E[🔒 Status: FECHADO]
    D -->|Problema persiste / reabertura| F[↺ Status: PENDENTE]
    E -->|Necessidade de reabertura| F
    F --> B
```

### Matriz de Papéis e Permissões (RBAC)

| Ação / Endpoint | Usuário Comum (Morador) | Administrador (`is_staff` / `is_superuser`) |
| :--- | :---: | :---: |
| **Criar novo chamado** | ✅ Sim | ✅ Sim |
| **Ver lista de chamados** | ✅ Somente os próprios | ✅ Próprios ou Todos |
| **Visualizar detalhes do chamado** | ✅ Somente se for o criador | ✅ Qualquer chamado |
| **Acessar Fila de Resolução (Queue)** | ❌ Proibido (HTTP 403) | ✅ Acesso completo |
| **Resolver chamado (`resolve`)** | ❌ Proibido (HTTP 403) | ✅ Sim, com notas de resolução |
| **Fechar chamado (`close`)** | ❌ Proibido (HTTP 403) | ✅ Sim, com notas de encerramento |
| **Reabrir chamado (`reopen`)** | ❌ Proibido (HTTP 403) | ✅ Sim, com justificativa |
| **API de Triagem do Admin** | ❌ Proibido (HTTP 403) | ✅ Sim, com paginação e filtros |

---

## 🚀 Funcionalidades Principais

### 1. Fila de Resolução do Administrador (Issue #6)
Interface e serviço dedicados para a equipe técnica e administrativa processar chamados em escala:
- **Métricas Operacionais em Tempo Real**: contadores para chamados acionáveis, pendentes, em andamento, resolvidos, fechados e total.
- **Filas Acionáveis Rápidas**:
  - *Fila de Ação*: reúne automaticamente chamados `PENDING` e `IN_PROGRESS` que demandam intervenção imediata.
  - *Abas de Navegação*: chamados pendentes, resolvidos, fechados ou visão geral.
- **Filtros Combinados**:
  - Busca textual em títulos, descrições, nome de usuário e e-mail.
  - Filtro por **Status** (`Pendente`, `Em Andamento`, `Resolvido`, `Fechado`).
  - Filtro por **Prioridade** (`Baixa`, `Média`, `Alta`, `Urgente`).
  - Filtro por **Categoria** (`Infraestrutura`, `Sistema`, `Outros`).
- **Ordenação Flexível**: mais recentes, mais antigos, prioridade decrescente, status ou alfabética.
- **Paginação Completa**: navegação com preservação automática de parâmetros de consulta nas URLs.

### 2. Visualização Detalhada & Fluxo de Resolução e Fechamento
Página dedicada para cada chamado (`/tickets/<id>/`):
- **Identificação e Badges**: exibição visual de categoria, prioridade colorida e status.
- **Dados do Solicitante**: informações completas do usuário e integração com o perfil do morador (Lote, Andar, Área e Localização).
- **Linha do Tempo (Lifecycle)**: histórico de timestamps (abertura, última alteração, resolução e fechamento com indicação de quem resolveu).
- **Painel de Gestão para Administradores**:
  - Formulário para registrar notas técnicas e marcar como **Resolvido**.
  - Ação de **Fechar** o chamado em definitivo.
  - Ação de **Reabrir** caso a demanda precise de nova intervenção técnica.
- **Histórico de Apontamentos**: histórico cumulativo das notas registradas pelos técnicos com identificação de autor e data/hora.

### 3. Portal do Solicitante / Morador
- Formulário intuitivo para abertura de chamado (`/tickets/create/`).
- Painel "Meus Chamados" exibindo apenas as solicitações do próprio usuário.
- Acompanhamento em tempo real do status do chamado e das notas de resolução deixadas pela equipe de suporte.
- Bloqueio de acesso indevido: um usuário não consegue visualizar nem modificar chamados de outros moradores.

### 4. Notificações e Feedback Visual
- Mensagens de confirmação e alerta integradas ao framework de `messages` do Django.
- Badges estilizados de prioridade e status para rápida identificação visual.
- Layout responsivo pronto para dispositivos móveis e desktops.

---

## 🌐 Endpoints da API REST

O sistema fornece endpoints JSON para integrações externas e automações:

### 1. Fila de Chamados do Administrador
```http
GET /tickets/api/admin/tickets/?queue=actionable&priority=HIGH&page=1
```
*Requer autenticação como administrador (`is_staff=True` ou `is_superuser=True`). Retorna HTTP 403 para usuários comuns.*

**Resposta de Exemplo (HTTP 200 OK):**
```json
{
  "count": 1,
  "num_pages": 1,
  "current_page": 1,
  "page_size": 10,
  "has_next": false,
  "has_previous": false,
  "results": [
    {
      "id": 1,
      "nome": "Cabo de rede rompido",
      "descricao": "Sem rede no bloco B",
      "label": "Infraestrutura",
      "status": "PENDING",
      "status_display": "Pendente",
      "priority": "HIGH",
      "priority_display": "Alta",
      "requester": {
        "id": 2,
        "username": "morador1",
        "email": "morador1@exemplo.com",
        "full_name": "Morador Um"
      },
      "assigned_to": null,
      "resolved_by": null,
      "resolution_notes": "",
      "created_at": "2026-09-07T15:30:00Z",
      "updated_at": "2026-09-07T15:30:00Z",
      "resolved_at": null,
      "closed_at": null,
      "is_actionable": true,
      "can_be_resolved": true,
      "can_be_closed": true
    }
  ]
}
```

### 2. Detalhes de um Chamado
```http
GET /tickets/api/tickets/<id>/
```
*Acessível pelo criador do chamado ou por administradores.*

### 3. Resolver Chamado (Admin)
```http
POST /tickets/api/tickets/<id>/resolve/
Content-Type: application/json

{
  "resolution_notes": "Conector substituído e sinal restabelecido com sucesso."
}
```

### 4. Fechar Chamado (Admin)
```http
POST /tickets/api/tickets/<id>/close/
Content-Type: application/json

{
  "resolution_notes": "Atendimento validado junto ao solicitante."
}
```

### 5. Reabrir Chamado (Admin)
```http
POST /tickets/api/tickets/<id>/reopen/
Content-Type: application/json

{
  "reason": "Morador reportou nova instabilidade."
}
```

---

## 🏗️ Arquitetura do Projeto

```
flow_ticket_service/
├── accounts/                    # App de Usuários e Perfis de Moradores
│   ├── models.py                # Modelo Profile (lote, andar, área, localização)
│   ├── signals.py               # Criação automática de perfil no cadastro do usuário
│   ├── views.py                 # Perfil do usuário e edição de dados
│   └── tests.py                 # Testes de perfil e redirecionamento
├── tickets/                     # App Principal de Chamados
│   ├── models.py                # Modelo Ticket (status, prioridade, timestamps, notas)
│   ├── services.py              # Camada de Serviço (triage, filtros, métricas, resolução)
│   ├── forms.py                 # Formulários de Chamado, Resolução e Filtros
│   ├── views.py                 # Views Web (lista, criação, detalhes, fila admin, ações)
│   ├── api_views.py             # Views REST JSON da API
│   ├── urls.py                  # Rotas Web e rotas da API
│   ├── admin.py                 # Customização do Django Admin
│   ├── templates/tickets/
│   │   ├── ticket_list.html     # Portal de chamados do morador
│   │   ├── ticket_form.html     # Formulário de abertura de chamado
│   │   ├── ticket_detail.html   # Visão detalhada com timeline e painel de resolução
│   │   └── admin_queue.html     # Dashboard da Fila de Atendimento do Administrador
│   └── tests.py                 # Suíte completa de testes automatizados
├── templates/base/              # Templates base
│   ├── base.html                # Base HTML com suporte a mensagens de alerta
│   ├── navbar.html              # Barra de navegação com atalhos de admin
│   └── footer.html
├── static/css/
│   └── styles.css               # Estilização completa (badges, métricas, tabelas, forms)
├── ticket_service/              # Configurações do Projeto Django
│   ├── settings.py              # Configurações globais, allauth, bancos, etc.
│   └── urls.py                  # Inclusão dos apps e allauth
├── manage.py
└── requirements.txt
```

## 📐 Diagramas da Arquitetura

Os diagramas abaixo foram derivados dos modelos, serviços, views e rotas atuais do projeto. Os arquivos `.puml` são as fontes PlantUML editáveis:

| Diagrama | Fonte PlantUML | Objetivo |
| :--- | :--- | :--- |
| **Casos de uso** | [`use-case.puml`](docs/diagrams/use-case.puml) | Interações de moradores, administradores e integrações |
| **Pacotes** | [`package.puml`](docs/diagrams/package.puml) | Organização dos apps Django e dependências entre camadas |
| **Sequência** | [`sequence-ticket-lifecycle.puml`](docs/diagrams/sequence-ticket-lifecycle.puml) | Abertura, triagem, resolução, fechamento e reabertura |
| **Classes** | [`class.puml`](docs/diagrams/class.puml) | Entidades de domínio e serviços principais |
| **Entidade-Relacionamento** | [`entity-relationship.puml`](docs/diagrams/entity-relationship.puml) | Relacionamentos persistidos entre usuários, perfis e chamados |
| **Atividades** | [`activity-ticket-lifecycle.puml`](docs/diagrams/activity-ticket-lifecycle.puml) | Fluxo decisório do ciclo de vida de um chamado |

### Renderização dos arquivos PlantUML

Com o PlantUML instalado, gere PNGs ou SVGs a partir da raiz do projeto:

```bash
plantuml -tpng docs/diagrams/*.puml
plantuml -tsvg docs/diagrams/*.puml
```

Também é possível colar qualquer arquivo `.puml` em uma instância do PlantUML ou em uma extensão PlantUML para VS Code.

## 📋 Requisitos Funcionais e Não Funcionais

A especificação de requisitos derivada da implementação atual está em
[`docs/requirements.md`](docs/requirements.md). Ela documenta os atores,
requisitos funcionais, requisitos não funcionais, modelo de estados do chamado e
a rastreabilidade para os módulos e testes do projeto.

---

## 🛠️ Guia de Instalação e Execução

### Pré-requisitos
- Python 3.10 ou superior
- Pip e virtualenv

### 1. Clonar o repositório
```bash
git clone https://github.com/GersonEmanuel/flow_ticket_service.git
cd flow_ticket_service
```

### 2. Criar e ativar o ambiente virtual
```bash
python -m venv venv
source venv/bin/activate  # No Windows: venv\Scripts\activate
```

### 3. Instalar dependências
```bash
pip install -r requirements.txt
```

### 4. Configurar variáveis de ambiente
Crie um arquivo `.env` na raiz do projeto (caso necessário):
```env
DEBUG=True
SECRET_KEY=sua-chave-secreta-aqui
ALLOWED_HOSTS=localhost,127.0.0.1
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

Em ambientes que não sejam de desenvolvimento, defina `DEBUG=False`,
`SECRET_KEY` e `ALLOWED_HOSTS` explicitamente. A aplicação falha ao iniciar
quando essas configurações obrigatórias não estão presentes.

### 5. Aplicar as migrações do banco de dados
```bash
python manage.py migrate
```

### 6. Criar um usuário administrador
```bash
python manage.py createsuperuser
```

### 7. Iniciar o servidor de desenvolvimento
```bash
python manage.py runserver
```
O serviço estará acessível em: `http://127.0.0.1:8000/`

---

## 🧪 Executando os Testes Automatizados

A suíte de testes cobre modelos, regras de negócio na camada de serviço, permissões de acesso (RBAC), views web e endpoints da API REST.

Para rodar todos os testes:
```bash
python manage.py test
```

Para rodar apenas os testes do app de chamados:
```bash
python manage.py test tickets
```

Para rodar os testes do app de contas/perfis:
```bash
python manage.py test accounts
```

---

## 📄 Licença

Este projeto é desenvolvido para fins educacionais e de gestão de chamados sob os termos da licença padrão do repositório.