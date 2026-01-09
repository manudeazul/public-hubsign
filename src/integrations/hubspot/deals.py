import json
import requests
from datetime import datetime, timezone

from src.config import HUBSPOT_BASE_URL, DEAL_PROPERTIES
from .client import hs_get, hs_patch, hubspot_headers


def get_deal(deal_id: str):
    url = (
        f"{HUBSPOT_BASE_URL}/crm/v3/objects/deals/{deal_id}"
        f"?properties={','.join(DEAL_PROPERTIES)}"
        "&associations=contacts,line_items,companies"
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

    Ajuste os nomes das propriedades (keys do dict 'properties')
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
        properties["clicksign_last_sync"] = signed_at

    url = f"{HUBSPOT_BASE_URL}/crm/v3/objects/deals/{deal_id}"
    body = {"properties": properties}
    headers = hubspot_headers()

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


def update_deal_clicksign_status_and_url(
    deal_id: str,
    envelope_status: str,
    signer_url: str | None = None,
):
    """
    Atualiza o negócio no HubSpot quando o documento for assinado.

    Usa a propriedade clicksign_signed (true/false) para indicar se foi assinado.
    """
    now_iso = datetime.now(timezone.utc).isoformat()

    # Determinar se o documento foi assinado baseado no status
    # Status possíveis: closed, signed, running, pending, etc.
    is_signed = envelope_status in ["closed", "signed", "finished"]

    # Propriedades para atualizar
    properties: dict[str, str] = {
        "status_integracao": str(is_signed).lower(),  # "true" ou "false"
        "hs_lastmodifieddate": now_iso,
    }

    if signer_url:
        # Salvar URL de assinatura se disponível
        properties["clicksign_url"] = signer_url

    url = f"{HUBSPOT_BASE_URL}/crm/v3/objects/deals/{deal_id}"
    body = {"properties": properties}
    headers = hubspot_headers()

    print(">>> Atualizando Deal no HubSpot")
    print(f"Deal ID: {deal_id}")
    print(f"Status Clicksign: {envelope_status}")
    print(f"Documento assinado: {is_signed}")
    print("BODY:", json.dumps(body, indent=2)[:500])

    try:
        resp = requests.patch(url, headers=headers, json=body, timeout=30)

        print("HubSpot update status:", resp.status_code)

        # Se token expirou, tentar renovar e repetir
        if resp.status_code == 401:
            print("⚠️ Token expirado! Tentando renovar...")
            try:
                from .client import refresh_access_token
                refresh_access_token()
                # Tentar novamente com novo token
                headers = hubspot_headers()
                resp = requests.patch(url, headers=headers, json=body, timeout=30)
                print("HubSpot update status (após refresh):", resp.status_code)
            except Exception as refresh_error:
                print(f"❌ Erro ao renovar token: {refresh_error}")
                return

        if resp.status_code >= 400:
            print("HubSpot update error:", resp.text[:500])
            print("⚠️ Verifique se a propriedade 'clicksign_signed' existe no HubSpot")
            print("   Tipo: Single-line text (valores: 'true'/'false')")
        else:
            print(f"✅ Deal {deal_id} atualizado - clicksign_signed={is_signed}")
    except Exception as e:
        print(f"❌ Erro ao atualizar HubSpot: {e}")
        # Não lança exceção para não quebrar o webhook
