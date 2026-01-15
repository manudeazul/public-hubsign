import json
import os
import requests

from .client import clicksign_headers


def get_clicksign_base_url():
    return os.getenv("CLICKSIGN_BASE_URL", "https://app.clicksign.com/api/v3")


def clicksign_create_envelope(name: str, metadata: dict | None = None) -> str:
    """
    Cria um envelope no Clicksign v3 e retorna o envelope_id.
    """
    url = f"{get_clicksign_base_url()}/envelopes"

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


def clicksign_activate_envelope(envelope_id: str) -> dict:
    """
    Ativa o envelope (status=running).
    """
    url = f"{get_clicksign_base_url()}/envelopes/{envelope_id}"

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
