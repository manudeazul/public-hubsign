import json
import os
import requests

from .client import hubspot_headers

# ID do objeto personalizado "Central de Operações"
# Obtido da URL: https://app.hubspot.com/object-type-settings/24421280/object/2-44771184
CENTRAL_OPERACOES_OBJECT_TYPE = os.getenv("HUBSPOT_CENTRAL_OPERACOES_OBJECT_ID", "2-44771184")

HUBSPOT_BASE_URL = "https://api.hubapi.com"


def create_central_operacoes_record(
    nome: str,
    resumo: str | None = None,
    deal_id: str | None = None,
    pipeline: str = "default",
    pipeline_stage: str | None = None,
    extra_properties: dict | None = None,
) -> dict:
    """
    Cria um registro no objeto personalizado "Central de Operações" do HubSpot.

    Args:
        nome: Nome do registro (propriedade obrigatória)
        resumo: Resumo/descrição do registro
        deal_id: ID do deal para associar (opcional)
        pipeline: Nome do pipeline (default: "default")
        pipeline_stage: Stage do pipeline (ex: "vigentes")
        extra_properties: Propriedades adicionais

    Returns:
        dict com os dados do registro criado
    """
    url = f"{HUBSPOT_BASE_URL}/crm/v3/objects/{CENTRAL_OPERACOES_OBJECT_TYPE}"

    properties = {
        "nome": nome,
    }

    if resumo:
        properties["resumo"] = resumo

    if pipeline_stage:
        properties["hs_pipeline_stage"] = pipeline_stage

    if extra_properties:
        properties.update(extra_properties)

    payload = {
        "properties": properties,
    }

    # Se tiver deal_id, adicionar associação
    if deal_id:
        payload["associations"] = [
            {
                "to": {"id": deal_id},
                "types": [
                    {
                        "associationCategory": "USER_DEFINED",
                        "associationTypeId": 1,  # Associação padrão
                    }
                ],
            }
        ]

    headers = hubspot_headers()

    print(">>> Criando registro na Central de Operações")
    print("URL:", url)
    print("Payload:", json.dumps(payload, indent=2)[:1000])

    resp = requests.post(url, headers=headers, json=payload, timeout=30)

    print("Status:", resp.status_code)
    print("Response:", resp.text[:500])

    if resp.status_code >= 400:
        raise Exception(
            f"Erro ao criar registro na Central de Operações: {resp.status_code} - {resp.text}"
        )

    return resp.json()


def get_central_operacoes_pipelines() -> list:
    """
    Lista os pipelines disponíveis no objeto Central de Operações.
    Útil para descobrir os IDs dos pipelines e stages.
    """
    url = f"{HUBSPOT_BASE_URL}/crm/v3/pipelines/{CENTRAL_OPERACOES_OBJECT_TYPE}"

    headers = hubspot_headers()
    resp = requests.get(url, headers=headers, timeout=30)

    if resp.status_code >= 400:
        print(f"Erro ao buscar pipelines: {resp.status_code} - {resp.text}")
        return []

    data = resp.json()
    return data.get("results", [])


def associate_record_to_deal(record_id: str, deal_id: str) -> bool:
    """
    Associa um registro da Central de Operações a um Deal.
    """
    # Endpoint de associações v4
    url = (
        f"{HUBSPOT_BASE_URL}/crm/v4/objects/{CENTRAL_OPERACOES_OBJECT_TYPE}/{record_id}"
        f"/associations/deals/{deal_id}"
    )

    headers = hubspot_headers()

    # Payload para associação
    payload = [
        {
            "associationCategory": "USER_DEFINED",
            "associationTypeId": 1,
        }
    ]

    resp = requests.put(url, headers=headers, json=payload, timeout=30)

    print(f"Associação Central de Operações -> Deal: {resp.status_code}")

    if resp.status_code >= 400:
        print(f"Erro na associação: {resp.text[:500]}")
        return False

    return True
