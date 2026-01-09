import json

from src.integrations.hubspot import update_deal_clicksign_status_and_url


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


def process_clicksign_webhook(payload: dict):
    print("\n=== Webhook Clicksign recebido ===")
    print(json.dumps(payload, indent=2)[:2000])

    # Extrair dados do documento diretamente do webhook
    document = payload.get("document") or {}

    if not isinstance(document, dict):
        print("Webhook sem documento válido — ignorando.")
        return

    # Extrair informações do documento
    document_key = document.get("key")
    status = document.get("status")
    metadata = document.get("metadata") or {}

    print("Document Key:", document_key)
    print("Status:", status)
    print("Metadata:", metadata)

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

    # Descobrir o deal_id salvo na metadata
    deal_id = (
        metadata.get("hubspot_deal_id")
        or metadata.get("deal_id")
        or metadata.get("hubspot")
    )

    if not deal_id:
        print("Nenhum deal_id na metadata — não atualizando HubSpot.")
        return

    # Eventos que devem atualizar o HubSpot
    eventos_importantes = ["sign", "close", "auto_close", "finished"]

    if event_name in eventos_importantes:
        print(f">> Evento '{event_name}' detectado! Atualizando HubSpot...")

        update_deal_clicksign_status_and_url(
            deal_id=deal_id,
            envelope_status=status,
            signer_url=signer_url
        )

        print(f"Deal {deal_id} atualizado com sucesso.")
    else:
        print(f"Evento '{event_name}' não requer atualização no HubSpot — ignorando.")
