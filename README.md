# HubSign API

API de integração entre **HubSpot** e **Clicksign** para automação de envio e assinatura de contratos e documentos.

Projeto desenvolvido em curto prazo para automatizar o fluxo de assinaturas digitais de uma operação comercial. A integração é ativada via **webhooks do HubSpot** (workflows) que chamam os endpoints da API, e o **Clicksign** notifica de volta via webhook quando os documentos são assinados.

## Como funciona

```
HubSpot (Deal/Quote)
    │ webhook (workflow)
    ▼
HubSign API
    │ busca dados no HubSpot (deal, contato, empresa, itens)
    │ gera PDF do contrato ou baixa PDF existente
    │ cria envelope no Clicksign com signatários
    ▼
Clicksign (envio para assinatura)
    │ signatário assina
    │ webhook de volta
    ▼
HubSign API
    │ atualiza status no HubSpot
    │ cria registro na Central de Operações
    ▼
HubSpot (deal atualizado)
```

## Funcionalidades

- **Contratos a partir de deals** — gera PDF automaticamente com dados do deal e envia para assinatura
- **Quotes para assinatura** — pega o PDF do quote publicado no HubSpot e envia para o Clicksign
- **Contratos B2B** — envia um PDF já existente (armazenado no deal) para assinatura
- **Webhooks do Clicksign** — recebe eventos de assinatura e atualiza o HubSpot em tempo real
- **Central de Operações** — cria registro automático no objeto personalizado do HubSpot quando o contrato é finalizado
- **OAuth com HubSpot** — fluxo completo de autenticação com refresh automático de tokens

## Tech stack

- **Python 3.11+** / **Flask**
- **Clicksign API v3.0** (assinatura digital)
- **HubSpot API** (CRM — deals, contacts, companies, quotes, custom objects)
- **ReportLab** (geração de PDF)
- **Gunicorn** (produção)
- Deploy em **Render**

## Estrutura do projeto

```
hubsign/
├── app.py                          # Entry point Flask
├── requirements.txt
├── render.yaml                     # Config de deploy (Render)
├── .env.example
└── src/
    ├── config/
    │   └── settings.py             # Variáveis de ambiente
    ├── integrations/
    │   ├── hubspot/                # Cliente HubSpot (OAuth, deals, contacts, companies, etc.)
    │   └── clicksign/              # Cliente Clicksign (envelopes, documentos, signatários, webhooks)
    ├── services/
    │   ├── pdf_generator.py        # Geração de PDF (Formulário de Pedido)
    │   └── contract_formatter.py   # Formatação de dados para o contrato
    ├── routes/
    │   ├── hubspot_oauth.py        # OAuth flow
    │   ├── contracts.py            # POST /create-contract
    │   ├── quotes.py               # POST /send-quote-to-clicksign
    │   ├── b2b_contracts.py        # POST /send-b2b-contract-to-clicksign
    │   └── webhooks.py             # POST /webhooks/clicksign
    └── utils/
        └── formatters.py           # Formatadores de data e moeda
```

## Endpoints

| Metodo | Endpoint | Descricao |
|--------|----------|-----------|
| GET | `/hubspot/oauth/install` | Inicia fluxo OAuth com HubSpot |
| GET | `/hubspot/oauth/callback` | Callback do OAuth |
| POST | `/create-contract` | Cria contrato a partir de um deal (`{ "dealId": "123" }`) |
| POST | `/send-quote-to-clicksign` | Envia quote para assinatura (`{ "quoteId": "123" }`) |
| POST | `/send-b2b-contract-to-clicksign` | Envia contrato B2B para assinatura (`{ "dealId": "123" }`) |
| POST | `/webhooks/clicksign?secret=<secret>` | Recebe eventos do Clicksign (`sign`, `close`, `auto_close`, `finished`) |

## Setup

### 1. Instale as dependencias

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure as variaveis de ambiente

```bash
cp .env.example .env
```

Preencha o `.env` com suas credenciais do HubSpot e Clicksign.

### 3. Instale o OAuth do HubSpot

Acesse `/hubspot/oauth/install` para autorizar o app. Os escopos necessarios:

- `crm.objects.deals.read/write`
- `crm.objects.contacts.read/write`
- `crm.objects.companies.read`
- `crm.objects.line_items.read`
- `crm.objects.owners.read`
- `crm.objects.quotes.read`
- `crm.schemas.companies.read`

### 4. Execute

```bash
# Desenvolvimento
python app.py

# Producao
gunicorn app:app --bind 0.0.0.0:8000 --workers 2
```

### 5. Configure os webhooks

No **HubSpot**: crie workflows que chamem os endpoints da API quando deals mudarem de stage.

No **Clicksign**: configure o webhook para `https://sua-url/webhooks/clicksign?secret=SEU_SECRET` com os eventos `sign`, `close`, `auto_close`, `finished`.

## Propriedades customizadas no HubSpot (Deals)

| Propriedade | Descricao |
|-------------|-----------|
| `envelope_id` | ID do envelope no Clicksign |
| `envelope_status` | Status do envelope |
| `document_id` | ID do documento |
| `status_integracao` | Status da integracao |
| `clicksign_last_sync` | Ultima sincronizacao |
| `clicksign_signed_at` | Data da assinatura |
| `clicksign_url` | URL de assinatura |
| `contrato_final` | URL do PDF para contratos B2B |

## Licenca

MIT
