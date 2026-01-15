import json
import os
import re
import requests
from typing import Any

from .client import clicksign_headers


def get_clicksign_base_url():
    return os.getenv("CLICKSIGN_BASE_URL", "https://app.clicksign.com/api/v3")


def format_phone_number(phone: str | None) -> str | None:
    """
    Formata o número de telefone para o padrão aceito pelo Clicksign.

    O HubSpot às vezes retorna números em notação científica (ex: 5.53197E+12)
    ou com caracteres especiais. Esta função normaliza para apenas dígitos.

    Formato esperado pelo Clicksign: apenas dígitos, ex: 5531999999999
    """
    if not phone:
        return None

    # Converter para string caso venha como número
    phone_str = str(phone)

    # Se estiver em notação científica, converter para inteiro
    if 'E' in phone_str.upper() or 'e' in phone_str:
        try:
            phone_str = str(int(float(phone_str)))
        except (ValueError, OverflowError):
            pass

    # Remover tudo que não é dígito
    digits_only = re.sub(r'\D', '', phone_str)

    # Retornar None se ficou vazio
    if not digits_only:
        return None

    return digits_only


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
    url = f"{get_clicksign_base_url()}/envelopes/{envelope_id}/signers"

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
        formatted_phone = format_phone_number(phone_number)
        if formatted_phone:
            attributes["phone_number"] = formatted_phone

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
