# HubSign API

API de integração entre **HubSpot** e **Clicksign v3.0** para automação de contratos.

## Funcionalidades

- Criação automática de contratos PDF a partir de deals do HubSpot
- Envio de quotes (orçamentos) do HubSpot para assinatura no Clicksign
- Envio de documentos para assinatura via Clicksign
- Webhooks para receber notificações de assinatura
- Atualização automática do status no HubSpot

## Estrutura do Projeto

```
hubsign/
├── app.py                      # Aplicação principal (Flask)
├── main.py                     # Aplicação original (monolito - mantido para compatibilidade)
├── gerar_pdf.py                # Gerador de PDF original (mantido para compatibilidade)
├── requirements.txt            # Dependências
├── .env.example                # Exemplo de variáveis de ambiente
├── hubspot_tokens.json         # Tokens OAuth do HubSpot (gerado automaticamente)
└── src/
    ├── __init__.py
    ├── config/                 # Configurações e variáveis de ambiente
    │   ├── __init__.py
    │   └── settings.py
    ├── integrations/           # Integrações com APIs externas
    │   ├── __init__.py
    │   ├── hubspot/            # Módulo HubSpot
    │   │   ├── __init__.py
    │   │   ├── client.py       # Cliente HTTP e autenticação
    │   │   ├── deals.py        # Operações com deals
    │   │   ├── contacts.py     # Operações com contatos
    │   │   ├── companies.py    # Operações com empresas
    │   │   ├── owners.py       # Operações com owners
    │   │   ├── line_items.py   # Operações com itens de linha
    │   │   └── quotes.py       # Operações com quotes (orçamentos)
    │   └── clicksign/          # Módulo Clicksign
    │       ├── __init__.py
    │       ├── client.py       # Cliente HTTP e autenticação
    │       ├── envelopes.py    # Operações com envelopes
    │       ├── documents.py    # Operações com documentos
    │       ├── signers.py      # Operações com signatários
    │       ├── requirements.py # Requisitos de assinatura
    │       └── webhooks.py     # Processamento de webhooks
    ├── services/               # Serviços de negócio
    │   ├── __init__.py
    │   ├── pdf_generator.py    # Geração de PDF
    │   └── contract_formatter.py # Formatação de dados do contrato
    ├── routes/                 # Endpoints da API
    │   ├── __init__.py
    │   ├── hubspot_oauth.py    # Rotas de OAuth do HubSpot
    │   ├── contracts.py        # Rota de criação de contrato
    │   ├── quotes.py           # Rota de envio de quotes para Clicksign
    │   ├── b2b_contracts.py    # Rota de envio de contratos B2B
    │   └── webhooks.py         # Webhooks do Clicksign
    └── utils/                  # Utilitários
        ├── __init__.py
        └── formatters.py       # Formatadores de data e moeda
```

## Pré-requisitos

- Python 3.11+
- Conta no HubSpot com app privado configurado
- Conta no Clicksign (sandbox ou produção)

## Instalação

### 1. Clone o repositório

```bash
git clone <seu-repositorio>
cd hubsign
```

### 2. Crie e ative o ambiente virtual

```bash
# Windows
python -m venv .venv311
.venv311\Scripts\activate

# Linux/Mac
python3 -m venv .venv311
source .venv311/bin/activate
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Configure as variáveis de ambiente

Copie o arquivo de exemplo e configure suas credenciais:

```bash
cp .env.example .env
```

Edite o arquivo `.env` com suas credenciais reais.

## Configuração

### HubSpot

1. Acesse o HubSpot e crie um **app privado**
2. Configure os escopos OAuth necessários:
   - `crm.objects.deals.read`
   - `crm.objects.deals.write`
   - `crm.objects.contacts.read`
   - `crm.objects.contacts.write`
   - `crm.objects.line_items.read`
   - `crm.objects.companies.read`
   - `crm.schemas.companies.read`
   - `crm.objects.owners.read`
   - `crm.objects.quotes.read` (para usar quotes)
   - `oauth`
3. Copie o `Client ID` e `Client Secret` para o arquivo `.env`

### Clicksign

1. Acesse sua conta Clicksign (sandbox ou produção)
2. Vá em **Configurações → API**
3. Defina o e-mail do usuário da API
4. Gere um **Access Token**
5. Copie o token para o arquivo `.env`

### Propriedades Customizadas no HubSpot

Crie as seguintes propriedades customizadas nos **Deals** do HubSpot:

| Nome Interno | Tipo | Descrição |
|--------------|------|-----------|
| `envelope_id` | Texto | ID do envelope no Clicksign |
| `envelope_status` | Texto | Status do envelope |
| `document_id` | Texto | ID do documento |
| `status_integracao` | Texto | Status da integração |
| `clicksign_last_sync` | Data/Hora | Última sincronização |
| `clicksign_signed_at` | Data/Hora | Data da assinatura |
| `clicksign_url` | Texto | URL de assinatura |

## Executando a Aplicação

### Modo Desenvolvimento

```bash
# Usando a nova estrutura modular
python app.py

# Ou usando o arquivo original (monolito)
python main.py
```

A API estará disponível em `http://localhost:8000`

### Modo Produção (com Gunicorn)

```bash
gunicorn app:app --bind 0.0.0.0:8000
```

## Endpoints da API

### OAuth HubSpot

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | `/hubspot/oauth/install` | Inicia o fluxo de autorização OAuth |
| GET | `/hubspot/oauth/callback` | Callback do OAuth (recebe o code) |

### Contratos

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| POST | `/create-contract` | Cria um contrato a partir de um deal |

**Payload:**
```json
{
  "dealId": "123456789"
}
```

**Resposta de Sucesso (201):**
```json
{
  "status": "sucesso",
  "dealId": "123456789",
  "envelope_id": "uuid-envelope",
  "document_id": "uuid-document",
  "signer_id": "uuid-signer",
  "second_signer_id": "uuid-signer-2",
  "requirement_ids": ["uuid-req-1", "uuid-req-2"],
  "envelope_status": "running"
}
```

### Quotes (Orçamentos)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| POST | `/send-quote-to-clicksign` | Envia um quote do HubSpot para assinatura no Clicksign |

Este endpoint pega o PDF do quote gerado pelo HubSpot e envia diretamente para o Clicksign para coleta de assinaturas.

**Pré-requisitos:**
- O quote deve estar com status **PUBLISHED** no HubSpot (para ter o PDF disponível)
- O quote deve ter um contato associado
- O app deve ter o escopo `crm.objects.quotes.read`

**Payload:**
```json
{
  "quoteId": "123456789"
}
```

**Resposta de Sucesso (201):**
```json
{
  "status": "sucesso",
  "quoteId": "123456789",
  "dealId": "987654321",
  "envelope_id": "uuid-envelope",
  "document_id": "uuid-document",
  "signer_id": "uuid-signer",
  "second_signer_id": "uuid-signer-2",
  "requirement_ids": ["uuid-req-1", "uuid-req-2"],
  "envelope_status": "running"
}
```

**Possíveis Erros:**

| Status | Erro | Descrição |
|--------|------|-----------|
| 400 | `quoteId obrigatório` | O campo quoteId não foi enviado no body |
| 400 | `Quote não possui PDF disponível` | O quote não está publicado ou o PDF não foi gerado |
| 400 | `Quote sem contato associado` | O quote não tem um contato vinculado |
| 404 | `Erro ao buscar quote` | O quote com o ID informado não existe |

**Fluxo de Funcionamento:**

1. Busca o quote no HubSpot pelo ID
2. Faz download do PDF do quote (via `hs_pdf_download_link`)
3. Busca o contato associado ao quote
4. Opcionalmente busca o deal e owner associados
5. Cria um envelope no Clicksign
6. Faz upload do PDF do quote para o envelope
7. Cria os signatários (contato + owner se disponível)
8. Cria os requisitos de assinatura e autenticação
9. Ativa o envelope e notifica os signatários
10. Atualiza o deal no HubSpot com os metadados do Clicksign (se houver deal)

**Observações Importantes:**

- A URL do PDF do quote (`hs_pdf_download_link`) **expira após algum tempo**. O endpoint faz o download imediatamente para evitar problemas.
- Se o quote tiver um deal associado, os metadados do Clicksign serão salvos no deal.
- O segundo signatário (owner) é opcional e só será adicionado se o deal tiver um owner com e-mail configurado.

### Contratos B2B

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| POST | `/send-b2b-contract-to-clicksign` | Envia um contrato B2B final do HubSpot para assinatura no Clicksign |

Este endpoint pega o arquivo PDF armazenado na propriedade `contrato_final` do deal e envia para o Clicksign.

**Pré-requisitos:**
- O deal deve ter um arquivo na propriedade `contrato_final` (URL do arquivo)
- O deal deve ter um contato associado

**Propriedades do Deal necessárias:**
- `contrato_final` - URL do arquivo PDF do contrato

**Payload:**
```json
{
  "dealId": "123456789"
}
```

**Resposta de Sucesso (201):**
```json
{
  "status": "sucesso",
  "dealId": "123456789",
  "envelope_id": "uuid-envelope",
  "document_id": "uuid-document",
  "signer_id": "uuid-signer",
  "second_signer_id": "uuid-signer-2",
  "requirement_ids": ["uuid-req-1", "uuid-req-2"],
  "envelope_status": "running"
}
```

**Possíveis Erros:**

| Status | Erro | Descrição |
|--------|------|-----------|
| 400 | `dealId obrigatório` | O campo dealId não foi enviado no body |
| 400 | `Deal não possui arquivo na propriedade 'contrato_final'` | A propriedade contrato_final está vazia |
| 400 | `Não foi possível baixar o arquivo do contrato_final` | Erro ao fazer download do arquivo |
| 400 | `Deal sem contato associado` | O deal não tem um contato vinculado |
| 404 | `Erro ao buscar deal` | O deal com o ID informado não existe |

**Fluxo de Funcionamento:**

1. Busca o deal no HubSpot pelo ID
2. Obtém a URL do arquivo na propriedade `contrato_final`
3. Faz download do PDF
4. Busca o contato associado ao deal
5. Cria um envelope no Clicksign com nome `contrato_b2b_{dealId}`
6. Faz upload do PDF para o envelope
7. Cria os signatários (contato + owner se disponível)
8. Cria os requisitos de assinatura e autenticação
9. Ativa o envelope e notifica os signatários
10. Atualiza o deal no HubSpot com os metadados do Clicksign

**Webhook de Assinatura:**

Quando o documento for assinado, o Clicksign enviará um webhook para `/webhooks/clicksign`. O sistema automaticamente:
- Identifica o deal pelo `hubspot_deal_id` na metadata
- Atualiza o status de assinatura no deal (`status_integracao`)
- Salva a URL de assinatura se disponível

**Observações Importantes:**

- O arquivo na propriedade `contrato_final` deve ser uma URL válida (pública ou do HubSpot Files)
- O nome do envelope no Clicksign será: `contrato_b2b_{dealId}`
- O segundo signatário (owner) é opcional

### Webhooks

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| POST | `/webhooks/clicksign?secret=<secret>` | Recebe eventos do Clicksign |

**Eventos processados:**
- `sign` - Assinatura individual realizada
- `close` - Documento fechado (todas assinaturas coletadas)
- `auto_close` - Documento fechado automaticamente
- `finished` - Processo de assinatura finalizado

**Ações executadas:**
1. Atualiza o status de assinatura no Deal (`status_integracao`)
2. Salva a URL de assinatura no Deal (se disponível)
3. **Quando finalizado** (`close`/`auto_close`/`finished`):
   - Cria registro na Central de Operações
   - Obtém link do documento assinado
   - Associa ao Deal original

## Fluxo de Funcionamento

1. **Instalação do App HubSpot**
   - Usuário acessa `/hubspot/oauth/install`
   - Autoriza o app no HubSpot
   - Tokens são salvos em `hubspot_tokens.json`

2. **Criação de Contrato**
   - Sistema chama `POST /create-contract` com o `dealId`
   - API busca dados do deal, contato, empresa e itens de linha
   - PDF do contrato é gerado automaticamente
   - Envelope é criado no Clicksign
   - Documento é enviado para assinatura
   - HubSpot é atualizado com os IDs do Clicksign

3. **Assinatura do Documento**
   - Signatário recebe e-mail/SMS/WhatsApp
   - Assina o documento no Clicksign
   - Webhook é disparado para `/webhooks/clicksign`
   - HubSpot é atualizado com o status de assinatura
   - **Quando finalizado**: Registro criado na Central de Operações (objeto personalizado)

## Central de Operações (Objeto Personalizado)

Quando um contrato é **completamente assinado** (eventos: `close`, `auto_close`, `finished`), o sistema automaticamente:

1. Cria um registro no objeto personalizado "Central de Operações"
2. Preenche as propriedades:
   - `nome`: Nome do envelope/contrato
   - `resumo`: Informações do deal, data de assinatura e link do documento
3. Associa o registro ao Deal original
4. Coloca no pipeline "contrato" → stage "vigentes"

### Configuração

Adicione a variável de ambiente com o ID do objeto personalizado:

```bash
HUBSPOT_CENTRAL_OPERACOES_OBJECT_ID="2-44771184"
```

O ID pode ser encontrado na URL do HubSpot:
`https://app.hubspot.com/object-type-settings/{portalId}/object/{objectTypeId}`

## Ambientes

Por padrão, a aplicação usa **produção** do Clicksign:

```bash
CLICKSIGN_BASE_URL="https://app.clicksign.com/api/v3"
```

Para sandbox (desenvolvimento), configure:

```bash
CLICKSIGN_BASE_URL="https://sandbox.clicksign.com/api/v3"
```

**Importante:** Os tokens de API são diferentes entre sandbox e produção!

## Troubleshooting

### Erro 403 ao buscar Company

Verifique se o app tem o escopo `crm.objects.companies.read` e reinstale o OAuth.

### Erro ao renovar token

O refresh token pode ter expirado. Acesse `/hubspot/oauth/install` para reautorizar.

### Webhook não atualiza HubSpot

Verifique se o `hubspot_deal_id` está sendo salvo na metadata do documento no Clicksign.

## Desenvolvimento

### Executando com script PowerShell

```powershell
./run_hubsign.ps1
```

### Testando localmente

Para testar webhooks localmente, use um serviço como [ngrok](https://ngrok.com/):

```bash
ngrok http 8000
```

Configure a URL do ngrok no painel do Clicksign.

## Deploy no Render

### 1. Prepare o repositório

Certifique-se de que todos os arquivos estão commitados:

```bash
git add .
git commit -m "Preparar para deploy no Render"
git push origin main
```

### 2. Crie o serviço no Render

1. Acesse [Render Dashboard](https://dashboard.render.com/)
2. Clique em **"New +"** → **"Web Service"**
3. Conecte seu repositório GitHub/GitLab
4. Configure o serviço:
   - **Name**: `hubsign-api` (ou o nome que preferir)
   - **Region**: Escolha a região mais próxima
   - **Branch**: `main`
   - **Runtime**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2`

### 3. Configure as Variáveis de Ambiente

No painel do Render, vá em **Environment** e adicione:

| Key | Value |
|-----|-------|
| `PYTHON_VERSION` | `3.11.6` |
| `HUBSPOT_CLIENT_ID` | Seu Client ID do HubSpot |
| `HUBSPOT_CLIENT_SECRET` | Seu Client Secret do HubSpot |
| `HUBSPOT_REDIRECT_URI` | `https://seu-app.onrender.com/hubspot/oauth/callback` |
| `HUBSPOT_CENTRAL_OPERACOES_OBJECT_ID` | ID do objeto personalizado (ex: `2-44771184`) |
| `CLICKSIGN_TOKEN` | Seu token do Clicksign (produção) |
| `CLICKSIGN_BASE_URL` | `https://app.clicksign.com/api/v3` (produção) |
| `WEBHOOK_SECRET` | Uma string aleatória segura |

**Importante**: Substitua `seu-app` pela URL real do seu serviço no Render.

### 4. Deploy

- O Render fará o deploy automaticamente
- Aguarde o build completar (pode levar alguns minutos)
- Sua API estará disponível em `https://seu-app.onrender.com`

### 5. Configurações Pós-Deploy

#### Atualize o Redirect URI no HubSpot

1. Acesse seu app no HubSpot
2. Atualize o **Redirect URL** para: `https://seu-app.onrender.com/hubspot/oauth/callback`

#### Configure o Webhook no Clicksign

1. Acesse o painel do Clicksign
2. Vá em **Configurações → Webhooks**
3. Configure a URL: `https://seu-app.onrender.com/webhooks/clicksign?secret=SEU_WEBHOOK_SECRET`
4. Selecione os eventos: `sign`, `sign_completed`, `document_signed`

#### Instale o OAuth

1. Acesse: `https://seu-app.onrender.com/hubspot/oauth/install`
2. Autorize o app no HubSpot
3. Os tokens serão salvos automaticamente

### 6. Plano Gratuito (Free Tier)

O Render oferece um plano gratuito com limitações:

- **750 horas/mês** de execução
- Serviço **hiberna após 15 minutos** de inatividade
- **Primeira requisição** pode demorar ~30s (cold start)

Para produção, considere upgrade para plano pago.

### 7. Monitoramento

Acesse o painel do Render para:
- Ver logs em tempo real
- Monitorar uso de recursos
- Configurar alertas
- Ver histórico de deploys

### 8. Deploy Automático

Por padrão, o Render faz deploy automático a cada push na branch `main`. Para desabilitar:

1. Vá em **Settings**
2. Desmarque **"Auto-Deploy"**

### Troubleshooting no Render

**Erro de Build:**
- Verifique o `requirements.txt`
- Certifique-se de que `Python 3.11` está especificado

**Erro ao iniciar:**
- Verifique o comando de start: `gunicorn app:app --bind 0.0.0.0:$PORT`
- Confira os logs no painel

**Variáveis de ambiente não funcionam:**
- Verifique se todas as variáveis foram configuradas
- Redeploy após adicionar variáveis

## Licença

Projeto proprietário - Todos os direitos reservados.
