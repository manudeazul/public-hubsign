import json
import os
import requests

from .client import clicksign_headers


def get_clicksign_base_url():
    return os.getenv("CLICKSIGN_BASE_URL", "https://app.clicksign.com/api/v3")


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
    url = f"{get_clicksign_base_url()}/envelopes/{envelope_id}/requirements"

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


def clicksign_add_auth_requirement_token_email(
    envelope_id: str,
    document_id: str,
    signer_id: str,
) -> str:
    """
    Cria um requisito de AUTENTICAÇÃO (token por e-mail)
    para o signatário nesse documento.
    """
    url = f"{get_clicksign_base_url()}/envelopes/{envelope_id}/requirements"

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
