import json
from datetime import datetime, timezone

from src.integrations.hubspot import (
    update_deal_clicksign_status_and_url,
    create_central_operacoes_record,
    get_deal,
)
from .documents import clicksign_get_signed_document_url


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

    # Eventos que indicam que o documento foi completamente assinado
    eventos_finalizacao = ["close", "auto_close", "finished"]

    if event_name in eventos_importantes:
        print(f">> Evento '{event_name}' detectado! Atualizando HubSpot...")

        update_deal_clicksign_status_and_url(
            deal_id=deal_id,
            envelope_status=status,
            signer_url=signer_url
        )

        print(f"Deal {deal_id} atualizado com sucesso.")

        # Se o documento foi finalizado, criar registro na Central de Operações
        if event_name in eventos_finalizacao:
            print(f">> Documento finalizado! Criando registro na Central de Operações...")

            try:
                _create_central_operacoes_from_webhook(
                    deal_id=deal_id,
                    payload=payload,
                    metadata=metadata,
                )
            except Exception as e:
                print(f"Erro ao criar registro na Central de Operações: {e}")
    else:
        print(f"Evento '{event_name}' não requer atualização no HubSpot — ignorando.")


def _create_central_operacoes_from_webhook(
    deal_id: str,
    payload: dict,
    metadata: dict,
):
    """
    Cria um registro na Central de Operações do HubSpot quando um contrato é assinado.
    """
    # Extrair informações do envelope
    envelope = payload.get("envelope") or {}
    envelope_id = envelope.get("id") or envelope.get("key")
    envelope_name = envelope.get("name", "")

    document = payload.get("document") or {}
    document_name = document.get("filename") or document.get("name", "")

    # Tentar obter URL do documento assinado
    signed_url = None
    if envelope_id:
        try:
            signed_url = clicksign_get_signed_document_url(envelope_id)
        except Exception as e:
            print(f"Aviso: Não foi possível obter URL do documento assinado: {e}")

    # Buscar informações do deal
    deal_name = ""
    try:
        deal = get_deal(deal_id)
        deal_props = deal.get("properties", {})
        deal_name = deal_props.get("dealname", "")
    except Exception as e:
        print(f"Aviso: Não foi possível buscar deal: {e}")

    # Montar nome e resumo para o registro
    nome = f"Contrato Assinado - {deal_name or deal_id}"
    if envelope_name:
        nome = f"{envelope_name}"

    # Montar resumo com informações relevantes
    data_assinatura = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M")
    resumo_parts = [
        f"Deal: {deal_name or deal_id}",
        f"Data de assinatura: {data_assinatura}",
    ]

    if signed_url:
        resumo_parts.append(f"Link do contrato: {signed_url}")

    if document_name:
        resumo_parts.append(f"Documento: {document_name}")

    resumo = "\n".join(resumo_parts)

    # Propriedades extras (se houver campos adicionais no objeto)
    extra_properties = {}

    # Adicionar link do contrato se existir campo específico
    if signed_url:
        extra_properties["link_contrato"] = signed_url

    # Criar registro na Central de Operações
    try:
        result = create_central_operacoes_record(
            nome=nome,
            resumo=resumo,
            deal_id=deal_id,
            pipeline_stage="vigentes",  # Stage "vigentes" do pipeline "contrato"
            extra_properties=extra_properties if extra_properties else None,
        )
        record_id = result.get("id")
        print(f"✅ Registro criado na Central de Operações: {record_id}")
        return result
    except Exception as e:
        print(f"❌ Erro ao criar registro na Central de Operações: {e}")
        raise
