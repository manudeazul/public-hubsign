import os
import io
import json
import base64
import traceback
from typing import List, Dict, Any, Optional

import requests
from flask import Flask, request, jsonify, redirect

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet

from gerar_pdf import gerar_formulario_seedz_atlas


# ============================================================
# CONFIG – variáveis de ambiente
# ============================================================

HUBSPOT_CLIENT_ID = os.getenv("HUBSPOT_CLIENT_ID","95694fac-867c-4e5c-bfa3-74cad2b8d366")
HUBSPOT_CLIENT_SECRET = os.getenv("HUBSPOT_CLIENT_SECRET","1e580d79-f98d-46f2-9bf5-0dccc74a66f7")
HUBSPOT_REDIRECT_URI = os.getenv("HUBSPOT_REDIRECT_URI", "http://localhost:8000/hubspot/oauth/callback")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "c9fb9f0f70cb256f6610aed54132b112")

CLICKSIGN_TOKEN = os.getenv("CLICKSIGN_TOKEN","9c44749b-f945-4218-a85a-f8ed1bb34d82")

HUBSPOT_TOKENS_FILE = "hubspot_tokens.json"

HUBSPOT_BASE_URL = "https://api.hubapi.com"
#CLICKSIGN_BASE_URL = "https://api.clicksign.com/api/v3"
CLICKSIGN_BASE_URL = "https://sandbox.clicksign.com/api/v3"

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
    "hs_recurring_billing_period", #prazo
    "amount",
    "hs_recurring_billing_start_date", #data_inicio
    "data_termino", #data termino
    "prazo_assinatura",
    "numero_hectares", #quantidade
    "numero_de_usuarios", #quantidade
    "hs_line_item_currency_code", #moeda
    "recurringbillingfrequency", #frequencia de pagamento
    "prazo_de_contrato", #Prazo de Pagamento
]


app = Flask(__name__)


# ============================================================
# ARMAZENAMENTO LOCAL DOS TOKENS (para teste)
# ============================================================

def save_tokens(token_data: Dict[str, str]):
    with open(HUBSPOT_TOKENS_FILE, "w") as f:
        json.dump(token_data, f)


def load_tokens() -> Dict[str, str]:
    if not os.path.exists(HUBSPOT_TOKENS_FILE):
        return {}
    with open(HUBSPOT_TOKENS_FILE, "r") as f:
        return json.load(f)


# ============================================================
# OAUTH – INSTALAÇÃO DO APP
# ============================================================

@app.route("/hubspot/oauth/install")
def hubspot_install():
    """
    Envia o usuário para a tela de autorização do HubSpot.
    """
    scopes = [
        "crm.objects.deals.read",
        "crm.objects.deals.write",
        "crm.objects.contacts.read",
        "crm.objects.contacts.write",
        "crm.objects.line_items.read",
        "crm.objects.companies.read",
        "crm.schemas.companies.read",
        "crm.objects.owners.read",
        "oauth",
    ]
    auth_url = (
        "https://app.hubspot.com/oauth/authorize"
        f"?client_id={HUBSPOT_CLIENT_ID}"
        f"&redirect_uri={HUBSPOT_REDIRECT_URI}"
        f"&scope={' '.join(scopes)}"
    )
    return redirect(auth_url)


# ============================================================
# OAUTH – CALLBACK DO HUBSPOT
# ============================================================

@app.route("/hubspot/oauth/callback")
def hubspot_callback():
    code = request.args.get("code")
    if not code:
        return "Erro: não veio 'code' no callback", 400

    token_url = "https://api.hubapi.com/oauth/v1/token"

    data = {
        "grant_type": "authorization_code",
        "client_id": HUBSPOT_CLIENT_ID,
        "client_secret": HUBSPOT_CLIENT_SECRET,
        "redirect_uri": HUBSPOT_REDIRECT_URI,
        "code": code,
    }

    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    resp = requests.post(token_url, data=data, headers=headers)
    if not resp.ok:
        return f"Erro ao trocar code por token: {resp.text}", resp.status_code

    tokens = resp.json()

    # Salvamos access_token + refresh_token em arquivo local
    save_tokens(tokens)

    return jsonify({
        "message": "Autorização concluída com sucesso!",
        "tokens_salvos": True,
        "tokens": tokens
    })


# ============================================================
# RENOVAÇÃO DO ACCESS TOKEN
# ============================================================

def refresh_access_token():
    tokens = load_tokens()
    refresh_token = tokens.get("refresh_token")

    if not refresh_token:
        raise Exception("Nenhum refresh_token salvo. Instale o app novamente.")

    token_url = "https://api.hubapi.com/oauth/v1/token"

    data = {
        "grant_type": "refresh_token",
        "client_id": HUBSPOT_CLIENT_ID,
        "client_secret": HUBSPOT_CLIENT_SECRET,
        "refresh_token": refresh_token,
    }

    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    resp = requests.post(token_url, data=data, headers=headers)
    if not resp.ok:
        raise Exception(f"Erro ao renovar token: {resp.text}")

    new_tokens = resp.json()
    save_tokens(new_tokens)
    return new_tokens["access_token"]


# ============================================================
# HEADER DINÂMICO 
# ============================================================

def hubspot_headers():
    tokens = load_tokens()
    access_token = tokens.get("access_token")

    if not access_token:
        raise Exception("Nenhum access_token encontrado. Instale o app.")

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    return headers

def clicksign_headers():
    if not CLICKSIGN_TOKEN:
        raise Exception("CLICKSIGN_TOKEN não definido nas variáveis de ambiente.")
    return {
        "Authorization": "9c44749b-f945-4218-a85a-f8ed1bb34d82", #TODO VOLTAR A SER A VARAIVEL DE AMBIENTE
        "Content-Type": "application/vnd.api+json",
        "accept": "application/json",
    }
# ============================================================
# FUNÇÕES HUBSPOT (COM AUTO-REFRESH)
# ============================================================

def hs_get(url: str):
    """
    GET com auto-renovação de token se der 401/403.
    """
    resp = requests.get(url, headers=hubspot_headers())
    if resp.status_code in (401, 403):
        refresh_access_token()
        resp = requests.get(url, headers=hubspot_headers())
    return resp


def hs_patch(url: str, body: dict):
    resp = requests.patch(url, json=body, headers=hubspot_headers())
    if resp.status_code in (401, 403):
        refresh_access_token()
        resp = requests.patch(url, json=body, headers=hubspot_headers())
    return resp


# ============================================================
# BUSCA DE DADOS NO HUBSPOT
# ============================================================

def get_deal(deal_id: str):
    url = (
        f"{HUBSPOT_BASE_URL}/crm/v3/objects/deals/{deal_id}"
        f"?properties={','.join(DEAL_PROPERTIES)}"
        "&associations=contacts,line_items,companies"
    )
    resp = hs_get(url)
    resp.raise_for_status()
    return resp.json()

def get_company(company_id: str):
    # Use CRM v3 objects endpoint instead of legacy Companies v2 to avoid scope issues.
    # v3 endpoint requires the same OAuth token used for other CRM objects.
    url = (
        f"{HUBSPOT_BASE_URL}/crm/v3/objects/companies/{company_id}"
        f"?properties={','.join(COMPANY_PROPERTIES)}"
    )

    resp = hs_get(url)
    # If still forbidden, surface a clearer error with suggestion about scopes
    if resp.status_code == 403:
        raise Exception(
            "403 Forbidden when fetching company. Token may lack 'crm.objects.companies.read' scope. "
            "Reinstall the app with the correct scopes or verify the access token. "
            f"HubSpot response: {resp.status_code} - {resp.text}"
        )

    resp.raise_for_status()
    return resp.json()


def get_contact(contact_id: str):
    url = (
        f"{HUBSPOT_BASE_URL}/crm/v3/objects/contacts/{contact_id}"
        f"?properties={','.join(CONTACT_PROPERTIES)}"
    )
    resp = hs_get(url)
    resp.raise_for_status()
    return resp.json()


def get_owner(owner_id: str):
    """
    Busca dados do owner (usuário proprietário do registro) via CRM Owners API (v3).

    Retorna o JSON completo do owner. Se der 403/404, a exceção será propagada.
    """
    url = f"{HUBSPOT_BASE_URL}/crm/v3/owners/{owner_id}"
    resp = hs_get(url)
    if resp.status_code == 403:
        raise Exception(
            resp.json()
        )
    resp.raise_for_status()
    return resp.json()


def get_line_item(li_id: str):
    url = (
        f"{HUBSPOT_BASE_URL}/crm/v3/objects/line_items/{li_id}"
        f"?properties={','.join(LINE_ITEM_PROPERTIES)}"
    )
    resp = hs_get(url)
    resp.raise_for_status()
    return resp.json()


def get_primary_contact_id(deal_data):
    assoc = deal_data.get("associations", {}).get("contacts", {}).get("results", [])
    if not assoc:
        return None
    return assoc[0]["id"]


def get_line_item_ids(deal_data):
    assoc = deal_data.get("associations", {}).get("line items", {}).get("results", [])
    return [x["id"] for x in assoc]

def get_companies_item_ids(deal_data):
    assoc = deal_data.get("associations", {}).get("companies", {}).get("results", [])
    return [x["id"] for x in assoc]

def update_deal_clicksign_metadata(
    deal_id: str,
    envelope_id: str,
    envelope_status: str,
    document_id: str | None = None,
    signer_id: str | None = None,
    requirements_ids: list[str] | None = None,
    signed: bool = False,
    signed_at: str | None = None,
):
    """
    Atualiza o negócio no HubSpot com as props da Clicksign.

    ⚠️ Ajuste os nomes das propriedades (keys do dict 'properties')
    para bater com os internal names que você criou no HubSpot.
    """
    now_iso = datetime.now(timezone.utc).isoformat()

    properties: dict[str, str] = {
        # Troque esses nomes pelo internal name das suas props:
        "envelope_id": envelope_id,
        "envelope_status": envelope_status,
        "status_integracao": "true" if signed else "false",
        "clicksign_last_sync": now_iso,
    }

    if document_id:
        properties["document_id"] = document_id

    # if signer_id:
    #     properties["clicksign_signer_id"] = signer_id

    # if requirements_ids:
    #     properties["clicksign_requirements_ids"] = ",".join(requirements_ids)

    if signed_at:
        properties["clicksign_signed_at"] = signed_at

    url = f"{HUBSPOT_BASE_URL}/crm/v3/objects/deals/{deal_id}"
    body = {"properties": properties}
    headers = hubspot_headers()  # mesma função que você usa no hs_get/hs_patch

    print(">>> Atualizando Deal no HubSpot")
    print("URL:", url)
    print("BODY:", json.dumps(body, indent=2)[:2000])

    resp = requests.patch(url, headers=headers, json=body, timeout=30)

    print("HubSpot update status:", resp.status_code)
    print("HubSpot update body:", resp.text)

    if resp.status_code >= 400:
        raise Exception(
            f"Erro ao atualizar Deal no HubSpot: {resp.status_code} - {resp.text}"
        )



# ============================================================
# GERAR PDF
# ============================================================

from datetime import date, datetime

def format_date_br(iso_date: str | None) -> str:
    """
    Converte data ISO (YYYY-MM-DD ou datetime do HubSpot) para DD/MM/YYYY.
    """
    if not iso_date:
        return ""
    try:
        # HubSpot costuma mandar '2025-12-21T00:00:00.000Z' ou semelhante
        if "T" in iso_date:
            dt = datetime.fromisoformat(iso_date.replace("Z", "+00:00"))
        else:
            dt = datetime.fromisoformat(iso_date)
        return dt.strftime("%d/%m/%Y")
    except Exception:
        return ""


def money_br(value: str | float | int | None) -> str:
    """
    Converte valor numérico em 'R$ x.xxx,xx'. Se não tiver valor, retorna string vazia.
    """
    if value is None or value == "":
        return ""
    try:
        v = float(value)
        return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return str(value)


def generate_contract_pdf(
    deal: dict,
    company: dict | None,
    contact: dict | None,
    line_items: list[dict],
) -> bytes:
    """
    Monta o JSON no formato esperado pela função gerar_formulario_seedz_atlas
    e retorna o PDF em bytes.
    """

    deal_props = (deal or {}).get("properties", {})

    company_props = (company or {}).get("properties", {}) if company else {}
    contact_props = (contact or {}).get("properties", {}) if contact else {}

    # ============================
    # 1. PARCEIRO
    # ============================
    parceiro_nome = company_props.get("name") or deal_props.get("dealname") or "Parceiro"
    parceiro_cnpj = (
        company_props.get("cnpj")
        or company_props.get("cnpj_numero")
        or company_props.get("cnpj__cpf")
        or ""
    )

    endereco_parts = [
        company_props.get("address"),
        company_props.get("address2"),
        company_props.get("city"),
        company_props.get("state"),
        company_props.get("zip"),
    ]
    parceiro_endereco = ", ".join([p for p in endereco_parts if p])

    # ============================
    # 2. PRODUTOS
    # ============================

    produtos: list[dict] = []

    # Datas de início/término e quantidade podem vir de propriedades do deal ou dos itens.
    # Você pode ajustar os nomes abaixo para as propriedades reais.
    data_inicio_contrato = deal_props.get("data_inicio_contrato") or deal_props.get("closedate")
    data_termino_contrato = deal_props.get("data_termino_contrato")

    for li in line_items:
        li_props = li.get("properties", {})

        nome_produto = (
            li_props.get("name")
            or li_props.get("hs_product_name")
            or "SEEDZ Atlas"
        )

        # Exemplo de como montar quantidade com usuários + hectares
        qtd_usuarios = li_props.get("qtd_usuarios") or li_props.get("usuarios_incluidos")
        qtd_hectares = li_props.get("qtd_hectares") or li_props.get("hectares_incluidos")

        if qtd_usuarios and qtd_hectares:
            quantidade = f"{qtd_usuarios} usuários + {qtd_hectares} hectares"
        elif qtd_usuarios:
            quantidade = f"{qtd_usuarios} usuários"
        elif qtd_hectares:
            quantidade = f"{qtd_hectares} hectares"
        else:
            quantidade = ""

        # Preço mensal: pode vir do line item (hs_recurring_billing_period_amount) ou do deal
        preco_mensal = (
            li_props.get("hs_recurring_billing_period_amount")
            or li_props.get("price")
            or deal_props.get("amount")
        )

        produto_json = {
            "nome_produto": nome_produto,
            "data_inicio": format_date_br(data_inicio_contrato),
            "data_termino": format_date_br(data_termino_contrato),
            "prazo_assinatura": deal_props.get("prazo_assinatura") or "12 meses",
            "quantidade": quantidade,
            "preco_mensal": money_br(preco_mensal),
        }
        produtos.append(produto_json)

    if not produtos:
        # garante ao menos 1 linha, se não veio nada
        produtos.append(
            {
                "nome_produto": "SEEDZ Atlas",
                "data_inicio": "",
                "data_termino": "",
                "prazo_assinatura": "12 meses",
                "quantidade": "",
                "preco_mensal": "",
            }
        )

    # ============================
    # 3. FATURAMENTO
    # ============================

    currency = deal_props.get("deal_currency_code") or "BRL"
    if currency == "BRL":
        moeda = "Real"
    else:
        moeda = currency  # ou mapear se quiser

    forma_pagamento = (
        deal_props.get("forma_pagamento")
        or deal_props.get("billing_payment_method")
        or "Boleto"
    )

    periodicidade_pagamento = (
        deal_props.get("periodicidade_pagamento")
        or deal_props.get("billing_frequency")
        or "Mensal"
    )

    prazo_pagamento_dias = (
        deal_props.get("prazo_pagamento_dias")
        or deal_props.get("payment_terms_days")
    )
    if prazo_pagamento_dias:
        prazo_pagamento = f"{prazo_pagamento_dias} dias"
    else:
        prazo_pagamento = ""

    email_fatura = (
        deal_props.get("email_fatura")
        or company_props.get("email")
        or contact_props.get("email")
        or ""
    )

    faturamento_json = {
        "moeda": moeda,
        "forma_pagamento": forma_pagamento,
        "periodicidade_pagamento": periodicidade_pagamento,
        "prazo_pagamento": prazo_pagamento,
        "email_fatura": email_fatura,
    }

    # ============================
    # 4. DATA EFETIVA
    # ============================

    data_efetiva = (
        deal_props.get("data_efetiva")
        or deal_props.get("data_inicio_contrato")
        or deal_props.get("closedate")
    )
    data_efetiva_br = format_date_br(data_efetiva)

    # ============================
    # 5. ASSINATURAS
    # ============================

    # Seedz pode ficar em branco ou você pode preencher com dados fixos / env
    assinaturas_seedz = {
        "nome": "",
        "cargo": "",
        "data": "",
    }

    # Parceiro: vamos usar o contato principal como assinante
    parceiro_nome_ass = (
        f"{contact_props.get('firstname', '')} {contact_props.get('lastname', '')}".strip()
        or parceiro_nome
    )
    parceiro_cargo = contact_props.get("jobtitle") or ""

    assinaturas_parceiro = {
        "nome": parceiro_nome_ass,
        "cargo": parceiro_cargo,
        "data": "",  # deixe em branco para ser preenchido na assinatura
    }

    testemunhas = [
        {"nome": "", "cpf": ""},
        {"nome": "", "cpf": ""},
    ]

    assinaturas_json = {
        "seedz": assinaturas_seedz,
        "parceiro": assinaturas_parceiro,
        "testemunhas": testemunhas,
    }

    # ============================
    # 6. MONTA O JSON FINAL
    # ============================

    dados = {
        "parceiro": {
            "nome": parceiro_nome,
            "cnpj": parceiro_cnpj,
            "endereco": parceiro_endereco,
        },
        "produtos": produtos,
        "faturamento": faturamento_json,
        "data_efetiva": data_efetiva_br,
        "assinaturas": assinaturas_json,
    }

    # ============================
    # 7. GERAR O PDF COM SUA FUNÇÃO
    # ============================

    # Aqui é a sua função já existente que preenche o PDF e devolve bytes
    pdf_bytes = gerar_formulario_seedz_atlas(dados)

    return pdf_bytes



# ============================================================
# CLICKsign – enviar arquivo + criar envelope
# ============================================================

def clicksign_add_document(
    envelope_id: str, pdf_bytes: bytes, filename: str = "contrato.pdf", deal_id: str = ""
) -> str:
    """
    Cria um documento dentro de um envelope a partir de um PDF em bytes.
    Retorna o document_id.
    """
    url = f"{CLICKSIGN_BASE_URL}/envelopes/{envelope_id}/documents"

    raw_b64 = base64.b64encode(pdf_bytes).decode("ascii")
    content_b64 = f"data:application/pdf;base64,{raw_b64}"

    payload = {
        "data": {
            "type": "documents",
            "attributes": {
                "filename": filename,
                "metadata": {"hubspot_deal_id": deal_id},
                "content_base64": content_b64,
            },
        }
    }

    resp = requests.post(url, headers=clicksign_headers(), json=payload, timeout=60)

    if resp.status_code >= 400:
        raise Exception(
            f"Erro ao criar documento no Clicksign: {resp.status_code} - {resp.text}"
        )

    body = resp.json()
    document_id = body["data"]["id"]
    return document_id

def clicksign_create_envelope(name: str, metadata: dict | None = None) -> str:
    """
    Cria um envelope no Clicksign v3 e retorna o envelope_id.
    """
    url = f"{CLICKSIGN_BASE_URL}/envelopes"

    payload = {
        "data": {
            "type": "envelopes",
            "attributes": {
                "name": name,
                "locale": "pt-BR"
            }
        }
    }

    if metadata:
        payload["data"]["attributes"]["metadata"] = metadata

    resp = requests.post(url, headers=clicksign_headers(), json=payload, timeout=30)

    if resp.status_code >= 400:
        raise Exception(f"Erro ao criar envelope Clicksign: {resp.status_code} - {resp.text}")

    body = resp.json()
    envelope_id = body["data"]["id"]
    return envelope_id

def clicksign_add_signer(
    envelope_id: str,
    name: str,
    email: str,
    phone_number: str | None = None,
    cpf: str | None = None,
    has_documentation: bool = True,
    group: int = 1,
    birthday: str = "",
    location_required_enabled: bool = False,
    signature_request: str = "email",   # email, sms, whatsapp, none
    signature_reminder: str = "email",  # email, none
    document_signed: str = "email",     # email, whatsapp
) -> str:
    """
    Cria um signatário no envelope Clicksign v3.

    - has_documentation=True -> Clicksign vai pedir CPF + data de nascimento
    - documentation (CPF) é enviada em 'documentation'
    - phone_number é enviado em 'phone_number'
    - communicate_events define como esse signer será notificado
    """
    url = f"{CLICKSIGN_BASE_URL}/envelopes/{envelope_id}/signers"

    attributes: dict[str, Any] = {
        "name": name,
        "email": email,
        "has_documentation": has_documentation,
        "group": group,
        "location_required_enabled": location_required_enabled,
        "communicate_events": {
            "signature_request": signature_request,
            "signature_reminder": signature_reminder,
            "document_signed": document_signed,
        },
    }

    if phone_number:
        attributes["phone_number"] = phone_number
        
    if birthday:
        attributes["birthday"] = birthday

    if cpf:
        attributes["documentation"] = cpf  # CPF do signatário

    payload = {
        "data": {
            "type": "signers",
            "attributes": attributes,
        }
    }

    print("Signer payload:")
    print(json.dumps(payload, indent=2)[:2000])

    resp = requests.post(url, headers=clicksign_headers(), json=payload, timeout=30)
    print("Signer status:", resp.status_code, resp.text)

    if resp.status_code >= 400:
        raise Exception(
            f"Erro ao criar signatário no Clicksign: {resp.status_code} - {resp.text}"
        )

    body = resp.json()
    signer_id = body["data"]["id"]
    return signer_id

def clicksign_add_requirement(
    envelope_id: str,
    document_id: str,
    signer_id: str | list,
    action: str = "agree",
    role: str = "sign",
) -> str | list:
    """
    Cria um requisito de assinatura (requirement) no envelope,
    ligando um signer e um document, com a ação (ex: 'agree').

    Retorna requirement_id.
    """
    url = f"{CLICKSIGN_BASE_URL}/envelopes/{envelope_id}/requirements"

    created_ids: list[str] = []

    # Allow passing a single signer id (str) or a list of signer ids.
    signer_ids = signer_id if isinstance(signer_id, list) else [signer_id]

    for sid in signer_ids:
        payload = {
            "data": {
                "type": "requirements",
                "attributes": {
                    "action": action,
                    "role": role,
                },
                "relationships": {
                    "document": {
                        "data": {
                            "type": "documents",
                            "id": document_id,
                        }
                    },
                    "signer": {
                        "data": {
                            "type": "signers",
                            "id": sid,
                        }
                    },
                },
            }
        }

        print("Requirement payload:")
        print(json.dumps(payload, indent=2)[:2000])

        resp = requests.post(url, headers=clicksign_headers(), json=payload, timeout=30)
        print("Requirement status:", resp.status_code, resp.text)

        if resp.status_code >= 400:
            raise Exception(
                f"Erro ao criar requirement no Clicksign: {resp.status_code} - {resp.text}"
            )

        body = resp.json()
        requirement_id = body["data"]["id"]
        created_ids.append(requirement_id)

    # Return single id if only one was created, else list of ids
    return created_ids[0] if len(created_ids) == 1 else created_ids

def clicksign_activate_envelope(envelope_id: str) -> dict:
    """
    Ativa o envelope (status=running).
    """
    url = f"{CLICKSIGN_BASE_URL}/envelopes/{envelope_id}"

    payload = {
        "data": {
            "type": "envelopes",
            "id": envelope_id,
            "attributes": {
                "status": "running",
            },
        }
    }

    resp = requests.patch(url, headers=clicksign_headers(), json=payload, timeout=30)

    print("Activate status:", resp.status_code, resp.text)

    if resp.status_code >= 400:
        raise Exception(
            f"Erro ao ativar envelope: {resp.status_code} - {resp.text}"
        )

    return resp.json()

def clicksign_add_auth_requirement_token_email(
    envelope_id: str,
    document_id: str,
    signer_id: str,
) -> str:
    """
    Cria um requisito de AUTENTICAÇÃO (token por e-mail)
    para o signatário nesse documento.
    """
    url = f"{CLICKSIGN_BASE_URL}/envelopes/{envelope_id}/requirements"

    # Pela doc: Tipo = Token, Atributo = email
    # Usamos isso como action/role
    payload = {
        "data": {
            "type": "requirements",
            "attributes": {
                "action": "provide_evidence",  
                "auth": "email",     # atributo (token via e-mail)
            },
            "relationships": {
                "document": {
                    "data": {
                        "type": "documents",
                        "id": document_id,
                    }
                },
                "signer": {
                    "data": {
                        "type": "signers",
                        "id": signer_id,
                    }
                },
            },
        }
    }

    print("Requirement payload (autenticação):")
    print(json.dumps(payload, indent=2)[:2000])

    resp = requests.post(url, headers=clicksign_headers(), json=payload, timeout=30)
    print("Auth requirement status:", resp.status_code, resp.text)

    if resp.status_code >= 400:
        raise Exception(
            f"Erro ao criar requirement de autenticação no Clicksign: "
            f"{resp.status_code} - {resp.text}"
        )

    body = resp.json()
    requirement_id = body["data"]["id"]
    return requirement_id

def clicksign_notify_envelope(envelope_id: str, message: str | None = None) -> None:
    """
    Dispara notificação de solicitação de assinatura para os signatários do envelope,
    usando o canal configurado em communicate_events.signature_request.

    Se message for None, a Clicksign usa a mensagem padrão.
    """
    url = f"{CLICKSIGN_BASE_URL}/envelopes/{envelope_id}/notifications"

    payload = {
        "data": {
            "type": "notifications",
            "attributes": {
                "message": message  # pode ser None (vira null no JSON)
            }
        }
    }

    print("Notify payload:")
    print(json.dumps(payload, indent=2)[:2000])

    resp = requests.post(url, headers=clicksign_headers(), json=payload, timeout=30)
    print("Notify status:", resp.status_code, resp.text)

    if resp.status_code >= 400:
        raise Exception(
            f"Erro ao notificar signatários no Clicksign: {resp.status_code} - {resp.text}"
        )

# ============================================================
# ATUALIZAR NEGÓCIO NO HUBSPOT
# ============================================================

def update_deal(deal_id, envelope_id, sign_url):
    url = f"{HUBSPOT_BASE_URL}/crm/v3/objects/deals/{deal_id}"
    body = {
        "properties": {
            "clicksign_envelope_id": envelope_id,
            "clicksign_url": sign_url,
            "clicksign_status": "enviado_para_assinatura"
        }
    }
    resp = hs_patch(url, body)
    resp.raise_for_status()
    return True


from datetime import datetime, timezone

def clicksign_get_envelope_from_document(document_id: str) -> dict:
    """
    Busca o documento na Clicksign v3 e retorna o JSON completo.
    Ajusta automaticamente se o CLICKSIGN_BASE_URL tem /api/v3 ou não.
    """
    base = CLICKSIGN_BASE_URL.rstrip("/")

    if "/api/v3" in base:
        # ex: https://sandbox.clicksign.com/api/v3
        url = f"{base}/documents/{document_id}"
    else:
        # ex: https://sandbox.clicksign.com
        url = f"{base}/api/v3/documents/{document_id}"

    print("GET Document URL:", url)

    resp = requests.get(url, headers=clicksign_headers(), timeout=30)
    print("GET Document status:", resp.status_code, resp.text[:500])

    if resp.status_code == 404:
        # Não quebra o webhook — só loga e sai
        raise Exception(f"Documento {document_id} não encontrado na Clicksign (404). Verifique se o ID é v3.")

    if resp.status_code >= 400:
        raise Exception(
            f"Erro ao buscar documento Clicksign: {resp.status_code} - {resp.text}"
        )

    return resp.json()

def clicksign_extract_document_id(payload: dict) -> str | None:
    doc = payload.get("document") or {}
    if not isinstance(doc, dict):
        return None

    # tenta v3 primeiro
    doc_id = doc.get("id")
    if doc_id:
        return doc_id

    # fallback: key (formato antigo)
    return doc.get("key")



def clicksign_extract_signer_id(payload: dict) -> str | None:
    try:
        return payload.get("event", {}).get("data", {}).get("signer", {}).get("key")
    except:
        return None


def clicksign_extract_event_name(payload: dict) -> str | None:
    try:
        return payload.get("event", {}).get("name")
    except:
        return None

def update_deal_clicksign_status_and_url(
    deal_id: str,
    envelope_status: str,
    signer_url: str | None = None,
):
    """
    Atualiza o negócio no HubSpot apenas com:
    - status do envelope
    - link da URL de assinatura (se tiver)
    """

    now_iso = datetime.now(timezone.utc).isoformat()

    properties: dict[str, str] = {
        "clicksign_envelope_status": envelope_status,
        "clicksign_last_sync": now_iso,  # se você quiser manter
    }

    if signer_url:
        # ajuste para o internal name que você criou p/ guardar o link
        properties["clicksign_url"] = signer_url  

    url = f"{HUBSPOT_BASE_URL}/crm/v3/objects/deals/{deal_id}"
    body = {"properties": properties}
    headers = hubspot_headers()

    print(">>> Atualizando Deal no HubSpot (status + URL)")
    print("URL:", url)
    print("BODY:", json.dumps(body, indent=2)[:2000])

    resp = requests.patch(url, headers=headers, json=body, timeout=30)

    print("HubSpot update status:", resp.status_code)
    print("HubSpot update body:", resp.text)

    if resp.status_code >= 400:
        raise Exception(
            f"Erro ao atualizar Deal no HubSpot: {resp.status_code} - {resp.text}"
        )

def process_clicksign_webhook(payload: dict):
    print("\n=== Webhook Clicksign recebido ===")
    print(json.dumps(payload, indent=2)[:2000])

    # DOCUMENTO sempre estará presente
    document_id = clicksign_extract_document_id(payload)

    if not document_id:
        print("Webhook sem documento — ignorando.")
        return

    # EVENTO
    event_name = payload.get("event", {}).get("name")
    event_data = payload.get("event", {}).get("data") or {}

    # SIGNER URL — só existe no evento sign
    signer_url = None
    if isinstance(event_data, dict):
        signer = event_data.get("signer")
        if isinstance(signer, dict):
            signer_url = signer.get("url")

    print("Evento:", event_name)
    print("Signer URL:", signer_url)

    # Buscar documento na Clicksign
    doc_info = clicksign_get_envelope_from_document(document_id)

    data = doc_info.get("data", {})
    attrs = data.get("attributes", {})
    relationships = data.get("relationships", {})

    envelope_id = relationships.get("envelope", {}).get("data", {}).get("id")
    status = attrs.get("status")
    metadata = attrs.get("metadata") or {}

    print("Envelope ID:", envelope_id)
    print("Status:", status)
    print("Metadata:", metadata)

    # Descobrir o deal_id salvo na metadata
    deal_id = (
        metadata.get("hubspot_deal_id")
        or metadata.get("deal_id")
        or metadata.get("hubspot")
    )

    if not deal_id:
        print("Nenhum deal_id na metadata — não atualizando HubSpot.")
        return

    # Quais eventos significam assinatura?
    assinatura_eventos = ["sign"]

    if event_name in assinatura_eventos:
        print(">> Assinatura detectada! Atualizando HubSpot...")

        update_deal_clicksign_status_and_url(
            deal_id=deal_id,
            envelope_status=status,
            signer_url=signer_url
        )

        print(f"Deal {deal_id} atualizado com sucesso.")
    else:
        print("Evento não é de assinatura — ignorando atualização.")

def format_contract_data(
    deal: dict,
    company: dict | None,
    contact: dict | None,
    owner: dict | None,
    line_items: list[dict],
) -> dict:
    print(deal, company, contact, line_items)
    """
    Formata os dados do contrato para passar para gerar_formulario_seedz_atlas.
    """
    data_atual = format_date_br(date.today().isoformat())
    
    firstItem = line_items[0] if line_items else {}
    moeda = firstItem.get("properties", {}).get("hs_line_item_currency_code") if line_items else "BRL"
    if moeda == "BRL":
        moeda_str = "Real"
        
    peri_pagamento = firstItem.get("recurringbillingfrequency", "Mensal")
        
    produtos: list[dict] = []
    for li in line_items:
        props = li.get("properties", {}) if isinstance(li, dict) else {}
        nome_produto = props.get("name")

        data_inicio = format_date_br(props.get("hs_recurring_billing_start_date"))
        data_termino = format_date_br(props.get("data_termino"))

        prazo_assinatura = props.get("prazo_assinatura")

        quantidade_user = props.get("numero_de_usuarios") or ""
        quantidade_hecr = props.get("numero_hectares") or ""
        quantidade = f"{quantidade_user} usuários + {quantidade_hecr} hectares" if quantidade_user else ""

        preco_mensal = money_br(props.get("amount") or props.get("price") or deal.get("amount"))

        produtos.append({
            "nome_produto": nome_produto,
            "data_inicio": data_inicio,
            "data_termino": data_termino,
            "prazo_assinatura": prazo_assinatura,
            "quantidade": quantidade,
            "preco_mensal": preco_mensal,
        })

    full_name = contact.get("firstname", "") + " " + contact.get("lastname", "")
    ownerFullName = owner.get("firstName", "") + " " + owner.get("lastName", "")

    dados = {
    "parceiro": {
        "nome": company.get("name", "Nome da Empresa"),
        "cnpj": company.get("cnpj_", "000.000.000/0000-00"),
        "endereco": company.get("address", "Rua X, 123, Bairro Y, Cidade Z - UF, CEP 00.000-000"),
    },
    "produtos": produtos,
    "faturamento": {
            "moeda": moeda_str,
            "forma_pagamento": deal.get("forma_de_pagamento", "Boleto"),
            "periodicidade_pagamento": peri_pagamento,
            "prazo_pagamento": deal.get("prazo_de_pagamento", "-"),
            "email_fatura": contact.get("email", "example@exaple.com"),
    },
    "data_efetiva": data_atual,
    "assinaturas": {
        "seedz": {"nome": ownerFullName, "cargo": "Membro da seedz", "data": data_atual},
        "parceiro": {"nome": full_name, "cargo": contact.get("jobtitle", "-"), "data": data_atual},
        "testemunhas": [
                {"nome": deal.get("nome_testemunha_1", "Testemunha 1"), "cpf": deal.get("cpf_testemunha_1", "CPF 1")}, 
                {"nome": deal.get("nome_testemunha_2", "Testemunha 2"), "cpf":  deal.get("cpf_testemunha_2", "CPF 2")}, 
            ],
    },
    "link_termos": deal.get("link_termos", ""),
}

    return dados

# ============================================================
# ENDPOINT PRINCIPAL – chamado pelo botão do HubSpot
# ============================================================

@app.route("/create-contract", methods=["POST"])
def create_contract():
    data = request.get_json() or {}
    deal_id = data.get("dealId")

    if not deal_id:
        return jsonify({"error": "dealId obrigatório"}), 400

    # 1) Buscar deal
    deal = get_deal(deal_id)
    deal_props = deal["properties"]


    # 2) Buscar contato
    contact_id = get_primary_contact_id(deal)
    if not contact_id:
        return jsonify({"error": "Deal sem contato"}), 400

    contact = get_contact(contact_id)
    contact_props = contact["properties"]

    # 3) Itens de linha
    li_ids = get_line_item_ids(deal)
    line_items = [get_line_item(i) for i in li_ids]
    
    # 3.1) Company
    company_ids = get_companies_item_ids(deal)
    companies = [get_company(i) for i in company_ids]
    company = companies[0] if companies else None
    
    # 3.2) Get owners
    owner = get_owner(deal_props.get("hubspot_owner_id", ""))

    # return jsonify({   
    #     "deal": deal,
    #     "contact": contact,
    #     "line_items": line_items,
    #     "companies": companies,
    #     "owner": owner,
    # }), 200

    # 4) Gerar PDF
    # Monta lista de produtos a partir dos line_items do HubSpot
    
    dados = format_contract_data(
        deal=deal_props,  
        company=company.get("properties", {}) if company else {},
        contact=contact_props,
        line_items=line_items,   
        owner=owner,
    )
    
    # gerar_formulario_seedz_atlas devolve os bytes do PDF
    pdf_bytes = gerar_formulario_seedz_atlas(dados, "formulario_seedz_atlas.pdf", logo_path="https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcS4w64TJB9QbjhTw18k8xGkkfZsvtGOkbeucQ&s")

    print(f"PDF gerado: {len(pdf_bytes)} bytes")
    filename = f"contrato_{deal_id}.pdf"

    # with open(f"debug_contrato_{deal_id}.pdf", "wb") as f:
    #     f.write(pdf_bytes)
        
    # return jsonify({"message": "PDF gerado com sucesso", "pdf_size_bytes": len(pdf_bytes)})
    # 5) Criar envelope no Clicksign
    envelope_name = f"Contrato Deal Final {deal_id}"
    envelope_metadata = {
        "hubspot_deal_id": deal_id,
    }
    envelope_id = clicksign_create_envelope(envelope_name, metadata=envelope_metadata)

    # 6) Adicionar documento (upload do PDF)
    document_id = clicksign_add_document(envelope_id, pdf_bytes, filename, deal_id=deal_id)

    # 7) Criar signatário (a partir do contato do HubSpot)
    full_name = f"{contact_props.get('firstname', '')} {contact_props.get('lastname', '')}".strip()
    signer_email = contact_props.get("email")
    signer_doc = contact_props.get("cpf")  
    birthday = contact_props.get("date_of_birth")

    signer_id = clicksign_add_signer(
        envelope_id=envelope_id,
        name=full_name or "Cliente",
        email=signer_email,
        has_documentation=True,
        cpf=signer_doc,
        birthday=birthday,
        phone_number=contact_props.get("phone"),
    
    )

    # 7.1) Adicionar um SEGUNDO signatário (ex: owner / representante Seedz)
    # NOTA: `owner` vem do endpoint /crm/v3/owners/{id} e não é um Contact —
    # não devemos chamar get_contact() com esse ID (isso gerou 404).
    second_signer_id = None
    requirement2_id = None

    # Extract owner information robustly. HubSpot owners API may return
    # fields at top-level or under a `properties` object depending on client.
    owner_email = None
    owner_cpf = None
    owner_birthday = None
    owner_phone = None
    owner_name = None

    if isinstance(owner, dict):
        props = owner.get("properties") if isinstance(owner.get("properties"), dict) else owner
        owner_email = props.get("email") or owner.get("email") or owner.get("emailAddress")
        owner_cpf = props.get("cpf") or props.get("document")
        owner_birthday = (
            props.get("date_of_birth")
            or props.get("dateOfBirth")
            or props.get("birthday")
            or owner.get("date_of_birth")
        )
        owner_phone = props.get("phone") or owner.get("phone")
        first = props.get("firstName") or props.get("firstname") or owner.get("firstName") or ""
        last = props.get("lastName") or props.get("lastname") or owner.get("lastName") or ""
        owner_name = f"{first} {last}".strip()

    if owner_email:
        try:
            second_signer_id = clicksign_add_signer(
                envelope_id=envelope_id,
                name= owner_name,
                email=owner_email,
                has_documentation=False,
                cpf=owner_cpf,
                birthday=owner_birthday,
                phone_number=owner_phone,
                group=2,  # garante que signatários possam ser agrupados diferente do cliente
            )
            print("Segundo signatário criado:", second_signer_id)
        except Exception as e:
            print("Falha ao criar segundo signatário:", e)
    else:
        print("Nenhum email disponível para segundo signatário; pulando criação.")

    # 8) Criar requisito(s) de assinatura para todos os signatários presentes
    signer_list = [signer_id]
    if second_signer_id:
        signer_list.append(second_signer_id)

    created_requirements = clicksign_add_requirement(
        envelope_id=envelope_id,
        signer_id=signer_list,
        document_id=document_id,
    )

    # `created_requirements` pode ser uma string (se 1) ou lista (se >1)
    if isinstance(created_requirements, list):
        requirement_ids = created_requirements
    else:
        requirement_ids = [created_requirements]

    # Criar requisito(s) de autenticação por e-mail para cada signer (se desejar)
    auth_requirement_ids = []
    try:
        auth1 = clicksign_add_auth_requirement_token_email(
            envelope_id=envelope_id,
            document_id=document_id,
            signer_id=signer_id,
        )
        auth_requirement_ids.append(auth1)
        if second_signer_id:
            auth2 = clicksign_add_auth_requirement_token_email(
                envelope_id=envelope_id,
                document_id=document_id,
                signer_id=second_signer_id,
            )
            auth_requirement_ids.append(auth2)
    except Exception as e:
        print("Falha ao criar requirement(s) de autenticação:", e)

    print("Requisitos de autenticação criados:", auth_requirement_ids)

    # 9) Ativar envelope (entra em "running" / aguardando assinatura)
    envelope_data = clicksign_activate_envelope(envelope_id)
    envelope_status = envelope_data["data"]["attributes"].get("status", "running")

    # 10) Notificar signatário (disparar e-mail/sms/whatsapp)
    try:
        clicksign_notify_envelope(envelope_id, message="Por favor, assine o contrato.")
    except Exception as e:
        print("Falha ao notificar signatário:", e)
    
    # 11) Atualizar negócio no HubSpot com informações do Clicksign
    # Ajuste o nome das propriedades para o que você criou no portal
    # consolida todos os requirement ids
    requirements_ids = []
    requirements_ids.extend(requirement_ids)
    requirements_ids.extend(auth_requirement_ids)
    
    try:
        update_deal_clicksign_metadata(
            deal_id=deal_id,
            envelope_id=envelope_id,
            envelope_status=envelope_status,  # 'running' depois de ativar
            document_id=document_id,
            signer_id=signer_id,
            requirements_ids=requirements_ids,
            signed=False,
            signed_at=None,
        )
    except Exception as e:
        print("Falha ao atualizar Deal no HubSpot com dados da Clicksign:", e)

    return jsonify({
        "status": "sucesso",
        "dealId": deal_id,
        "envelope_id": envelope_id,
        "document_id": document_id,
        "signer_id": signer_id,
        "second_signer_id": second_signer_id,
        "requirement_ids": requirements_ids,
        "envelope_status": envelope_status,
    }), 201

@app.route("/webhooks/clicksign", methods=["POST"])
def clicksign_webhook():
    secret = request.args.get("secret")
    if secret != WEBHOOK_SECRET:
        secret = "c9fb9f0f70cb256f6610aed54132b112"
        # return ("forbidden", 403)

    payload = request.get_json(force=True, silent=True) or {}

    try:
        process_clicksign_webhook(payload)
    except Exception as e:
        print("Erro ao processar webhook:", e)
        traceback.print_exc()
        return ("error", 500)

    return ("ok", 200)


# ============================================================
# RODAR
# ============================================================

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
    #print(requests.get("https://sandbox.clicksign.com/api/v3/envelopes?access_token=9c44749b-f945-4218-a85a-f8ed1bb34d82"))
