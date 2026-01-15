import requests

from src.config import HUBSPOT_BASE_URL
from .client import hs_get, hubspot_headers


# Propriedades importantes de um Quote
QUOTE_PROPERTIES = [
    "hs_title",
    "hs_expiration_date",
    "hs_status",
    "hs_public_url_key",
    "hs_pdf_download_link",
    "hs_quote_amount",
    "hs_currency",
    "hs_sender_firstname",
    "hs_sender_lastname",
    "hs_sender_email",
    "hs_createdate",
    "hs_lastmodifieddate",
]


def get_quote(quote_id: str) -> dict:
    """
    Busca um quote específico no HubSpot pelo ID.
    Retorna o JSON completo do quote com suas propriedades.
    """
    properties_param = ",".join(QUOTE_PROPERTIES)
    url = (
        f"{HUBSPOT_BASE_URL}/crm/v3/objects/quotes/{quote_id}"
        f"?properties={properties_param}"
        "&associations=contacts,deals,line_items,companies"
    )
    resp = hs_get(url)
    resp.raise_for_status()
    return resp.json()


def get_quote_pdf_url(quote_id: str) -> str | None:
    """
    Obtém a URL de download do PDF do quote.
    Retorna None se o quote não tiver PDF disponível.

    IMPORTANTE: A URL do PDF expira após algum tempo.
    Use logo após obter ou armazene o PDF localmente.
    """
    quote = get_quote(quote_id)
    props = quote.get("properties", {})
    return props.get("hs_pdf_download_link")


def download_quote_pdf(quote_id: str) -> bytes | None:
    """
    Faz o download do PDF do quote e retorna os bytes.

    IMPORTANTE: O PDF só está disponível para quotes com status "PUBLISHED".
    A URL de download pode expirar, então baixe o quanto antes.

    Retorna:
        bytes do PDF se disponível, None caso contrário.

    Raises:
        Exception se houver erro no download.
    """
    pdf_url = get_quote_pdf_url(quote_id)

    if not pdf_url:
        print(f"Quote {quote_id} não possui PDF disponível (hs_pdf_download_link vazio)")
        return None

    print(f"Baixando PDF do quote {quote_id}: {pdf_url}")

    # O download do PDF precisa de autenticação OAuth do HubSpot
    headers = hubspot_headers()
    resp = requests.get(pdf_url, headers=headers, timeout=60)

    if resp.status_code == 404:
        print(f"PDF não encontrado (404). O link pode ter expirado ou o quote não está publicado.")
        return None

    if resp.status_code >= 400:
        raise Exception(
            f"Erro ao baixar PDF do quote: {resp.status_code} - {resp.text[:500]}"
        )

    print(f"PDF baixado: {len(resp.content)} bytes")
    return resp.content


def get_quote_associated_contact_id(quote_data: dict) -> str | None:
    """
    Extrai o ID do contato associado ao quote.
    """
    assoc = quote_data.get("associations", {}).get("contacts", {}).get("results", [])
    if not assoc:
        return None
    return assoc[0]["id"]


def get_quote_associated_deal_id(quote_data: dict) -> str | None:
    """
    Extrai o ID do deal associado ao quote.
    """
    assoc = quote_data.get("associations", {}).get("deals", {}).get("results", [])
    if not assoc:
        return None
    return assoc[0]["id"]


def get_quote_associated_company_ids(quote_data: dict) -> list[str]:
    """
    Extrai os IDs das companies associadas ao quote.
    """
    assoc = quote_data.get("associations", {}).get("companies", {}).get("results", [])
    return [x["id"] for x in assoc]


def get_quote_associated_line_item_ids(quote_data: dict) -> list[str]:
    """
    Extrai os IDs dos line items associados ao quote.
    """
    assoc = quote_data.get("associations", {}).get("line items", {}).get("results", [])
    return [x["id"] for x in assoc]


def list_quotes(limit: int = 100, properties: list[str] | None = None) -> list[dict]:
    """
    Lista todos os quotes do HubSpot.

    Args:
        limit: Número máximo de quotes a retornar (default 100)
        properties: Lista de propriedades a incluir (default QUOTE_PROPERTIES)

    Returns:
        Lista de quotes com suas propriedades.
    """
    props = properties or QUOTE_PROPERTIES
    properties_param = ",".join(props)
    url = f"{HUBSPOT_BASE_URL}/crm/v3/objects/quotes?limit={limit}&properties={properties_param}"

    resp = hs_get(url)
    resp.raise_for_status()

    data = resp.json()
    return data.get("results", [])
