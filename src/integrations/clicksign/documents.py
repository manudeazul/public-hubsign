import base64
import os
import requests

from .client import clicksign_headers


def get_clicksign_base_url():
    return os.getenv("CLICKSIGN_BASE_URL", "https://app.clicksign.com/api/v3")


def clicksign_add_document(
    envelope_id: str, pdf_bytes: bytes, filename: str = "contrato.pdf", deal_id: str = ""
) -> str:
    """
    Cria um documento dentro de um envelope a partir de um PDF em bytes.
    Retorna o document_id.
    """
    url = f"{get_clicksign_base_url()}/envelopes/{envelope_id}/documents"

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


def clicksign_get_envelope_from_document(document_id: str) -> dict:
    """
    Busca o documento na Clicksign v3 e retorna o JSON completo.
    Ajusta automaticamente se o CLICKSIGN_BASE_URL tem /api/v3 ou não.
    """
    base = get_clicksign_base_url().rstrip("/")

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
