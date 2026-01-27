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


def clicksign_get_envelope(envelope_id: str) -> dict:
    """
    Busca os detalhes de um envelope no Clicksign v3.
    """
    url = f"{get_clicksign_base_url()}/envelopes/{envelope_id}"

    print("GET Envelope URL:", url)

    resp = requests.get(url, headers=clicksign_headers(), timeout=30)

    if resp.status_code >= 400:
        raise Exception(
            f"Erro ao buscar envelope Clicksign: {resp.status_code} - {resp.text}"
        )

    return resp.json()


def clicksign_download_signed_document(envelope_id: str) -> tuple[bytes | None, str | None]:
    """
    Faz download do documento assinado de um envelope finalizado.

    Na API v3 do Clicksign, o download é feito através do endpoint:
    GET /envelopes/{envelope_id}/documents/{document_id}/download

    Ou através da URL de download disponível no envelope.

    Returns:
        tuple: (pdf_bytes, download_url) ou (None, None) se não encontrar
    """
    try:
        # Primeiro, buscar o envelope para obter os documentos
        envelope_data = clicksign_get_envelope(envelope_id)

        # Tentar obter URL de download do envelope
        attributes = envelope_data.get("data", {}).get("attributes", {})

        # Buscar documentos do envelope
        docs_url = f"{get_clicksign_base_url()}/envelopes/{envelope_id}/documents"
        resp = requests.get(docs_url, headers=clicksign_headers(), timeout=30)

        if resp.status_code >= 400:
            print(f"Erro ao buscar documentos do envelope: {resp.status_code}")
            return None, None

        docs_data = resp.json()
        documents = docs_data.get("data", [])

        if not documents:
            print("Nenhum documento encontrado no envelope")
            return None, None

        # Pegar o primeiro documento
        doc = documents[0]
        doc_id = doc.get("id")
        doc_attributes = doc.get("attributes", {})

        # Tentar obter URL de download
        download_url = doc_attributes.get("downloads", {}).get("signed_file_url")

        if not download_url:
            # Tentar endpoint de download direto
            download_url = f"{get_clicksign_base_url()}/envelopes/{envelope_id}/documents/{doc_id}/download"

        print(f"Download URL: {download_url}")

        # Fazer download do arquivo
        headers = clicksign_headers()
        resp = requests.get(download_url, headers=headers, timeout=60)

        if resp.status_code == 200 and len(resp.content) > 0:
            print(f"Documento assinado baixado: {len(resp.content)} bytes")
            return resp.content, download_url
        else:
            print(f"Erro ao baixar documento: {resp.status_code}")
            return None, download_url

    except Exception as e:
        print(f"Erro ao baixar documento assinado: {e}")
        return None, None


def clicksign_get_signed_document_url(envelope_id: str) -> str | None:
    """
    Obtém a URL do documento assinado de um envelope.
    Útil para salvar apenas o link sem baixar o arquivo.
    """
    try:
        docs_url = f"{get_clicksign_base_url()}/envelopes/{envelope_id}/documents"
        resp = requests.get(docs_url, headers=clicksign_headers(), timeout=30)

        if resp.status_code >= 400:
            return None

        docs_data = resp.json()
        documents = docs_data.get("data", [])

        if not documents:
            return None

        doc = documents[0]
        doc_attributes = doc.get("attributes", {})

        # Tentar diferentes campos de URL
        download_url = (
            doc_attributes.get("downloads", {}).get("signed_file_url")
            or doc_attributes.get("signed_file_url")
            or doc_attributes.get("download_url")
        )

        return download_url

    except Exception as e:
        print(f"Erro ao obter URL do documento assinado: {e}")
        return None
