import os

# ============================================================
# CONFIG - Variáveis de ambiente
# ============================================================

HUBSPOT_CLIENT_ID = os.getenv("HUBSPOT_CLIENT_ID", "")
HUBSPOT_CLIENT_SECRET = os.getenv("HUBSPOT_CLIENT_SECRET", "")
HUBSPOT_REDIRECT_URI = os.getenv("HUBSPOT_REDIRECT_URI", "http://localhost:8000/hubspot/oauth/callback")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")

CLICKSIGN_TOKEN = os.getenv("CLICKSIGN_TOKEN", "")

HUBSPOT_TOKENS_FILE = "hubspot_tokens.json"

HUBSPOT_BASE_URL = "https://api.hubapi.com"
CLICKSIGN_BASE_URL = os.getenv("CLICKSIGN_BASE_URL", "https://app.clicksign.com/api/v3")

# ============================================================
# Propriedades que buscamos do HubSpot
# ============================================================

DEAL_PROPERTIES = [
    "dealname",
    "amount",
    "data_inicio_contrato",
    "data_termino_contrato",
    "prazo_assinatura_meses",
    "hubspot_owner_id",
    "nome_testemunha_1",
    "cpf_testemunha_1",
    "nome_testemunha_2",
    "cpf_testemunha_2",
    "forma_de_pagamento",
    "prazo_de_pagemnto",
    "link_termos",
    "contrato_final",
]

COMPANY_PROPERTIES = [
    "name",
    "cnpj_",
    "address",
]

CONTACT_PROPERTIES = [
    "firstname",
    "lastname",
    "email",
    "phone",
    "cpf",
    "email",
    "jobtitle",
    "date_of_birth",
]

LINE_ITEM_PROPERTIES = [
    "name",
    "quantity",
    "hs_recurring_billing_period",  # prazo
    "amount",
    "hs_recurring_billing_start_date",  # data_inicio
    "data_termino",  # data termino
    "prazo_assinatura",
    "numero_hectares",  # quantidade
    "numero_de_usuarios",  # quantidade
    "hs_line_item_currency_code",  # moeda
    "recurringbillingfrequency",  # frequencia de pagamento
    "prazo_de_contrato",  # Prazo de Pagamento
]
