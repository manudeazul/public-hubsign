import requests
from flask import Blueprint, request, jsonify

from src.integrations.hubspot import (
    get_deal,
    get_primary_contact_id,
    get_companies_item_ids,
    get_contact,
    get_company,
    get_owner,
    update_deal_clicksign_metadata,
    hubspot_headers,
)
from src.integrations.clicksign import (
    clicksign_create_envelope,
    clicksign_add_document,
    clicksign_add_signer,
    clicksign_add_requirement,
    clicksign_add_auth_requirement_token_email,
    clicksign_activate_envelope,
    clicksign_notify_envelope,
)

b2b_contracts_bp = Blueprint("b2b_contracts", __name__)


def download_file_from_hubspot(file_url: str) -> bytes | None:
    """
    Faz download de um arquivo do HubSpot usando a URL armazenada na propriedade.

    O HubSpot armazena arquivos como URLs que podem ser:
    - URLs públicas diretas
    - URLs do HubSpot Files (requerem autenticação OAuth)
    """
    if not file_url:
        return None

    print(f"Baixando arquivo do HubSpot: {file_url}")

    # Primeiro, tenta sem autenticação (URLs públicas)
    try:
        resp = requests.get(file_url, timeout=60)
        if resp.status_code == 200 and len(resp.content) > 0:
            print(f"Arquivo baixado (público): {len(resp.content)} bytes")
            return resp.content
    except Exception as e:
        print(f"Falha ao baixar sem auth: {e}")

    # Se falhar, tenta com autenticação OAuth do HubSpot
    try:
        headers = hubspot_headers()
        resp = requests.get(file_url, headers=headers, timeout=60)
        if resp.status_code == 200 and len(resp.content) > 0:
            print(f"Arquivo baixado (com auth): {len(resp.content)} bytes")
            return resp.content
    except Exception as e:
        print(f"Falha ao baixar com auth: {e}")

    print(f"Não foi possível baixar o arquivo: {file_url}")
    return None


@b2b_contracts_bp.route("/send-b2b-contract-to-clicksign", methods=["POST"])
def send_b2b_contract_to_clicksign():
    """
    Endpoint para enviar um contrato B2B final do HubSpot para assinatura no Clicksign.

    O contrato deve estar armazenado na propriedade 'contrato_final' do deal.
    O nome do envelope será: contrato_b2b_{num_contrato}

    Request Body:
        {
            "dealId": "123456789"  (obrigatório)
        }

    Response (201):
        {
            "status": "sucesso",
            "dealId": "123456789",
            "envelope_id": "uuid",
            "document_id": "uuid",
            "signer_id": "uuid",
            "second_signer_id": "uuid" (opcional),
            "requirement_ids": ["uuid-1", "uuid-2"],
            "envelope_status": "running"
        }

    Errors:
        400 - dealId não fornecido ou contrato_final vazio
        404 - Deal não encontrado
        500 - Erro interno
    """
    data = request.get_json() or {}
    deal_id = data.get("dealId")

    if not deal_id:
        return jsonify({"error": "dealId obrigatório"}), 400

    # 1) Buscar deal
    try:
        deal = get_deal(deal_id)
    except Exception as e:
        return jsonify({"error": f"Erro ao buscar deal: {str(e)}"}), 404

    deal_props = deal.get("properties", {})

    # 2) Verificar se tem o arquivo contrato_final
    contrato_final_url = deal_props.get("contrato_final")
    if not contrato_final_url:
        return jsonify({
            "error": "Deal não possui arquivo na propriedade 'contrato_final'",
            "deal_id": deal_id,
        }), 400

    # 3) Usar deal_id como número do contrato
    deal_name = deal_props.get("dealname", "")

    print(f"Contrato B2B encontrado: {deal_name} (deal_id: {deal_id})")

    # 4) Baixar o arquivo do contrato
    pdf_bytes = download_file_from_hubspot(contrato_final_url)

    if not pdf_bytes:
        return jsonify({
            "error": "Não foi possível baixar o arquivo do contrato_final",
            "contrato_final_url": contrato_final_url,
        }), 400

    # 5) Buscar contato associado ao deal
    contact_id = get_primary_contact_id(deal)
    if not contact_id:
        return jsonify({"error": "Deal sem contato associado"}), 400

    contact = get_contact(contact_id)
    contact_props = contact.get("properties", {})

    # 6) Buscar company (opcional)
    company_ids = get_companies_item_ids(deal)
    company = None
    if company_ids:
        try:
            company = get_company(company_ids[0])
        except Exception as e:
            print(f"Aviso: Não foi possível buscar company: {e}")

    # 7) Buscar owner do deal (segundo signatário)
    owner = None
    owner_id = deal_props.get("hubspot_owner_id")
    if owner_id:
        try:
            owner = get_owner(owner_id)
        except Exception as e:
            print(f"Aviso: Não foi possível buscar owner: {e}")

    # 8) Criar envelope no Clicksign
    envelope_name = f"contrato_b2b_{deal_id}"
    envelope_metadata = {
        "hubspot_deal_id": deal_id,
        "tipo": "b2b",
    }
    envelope_id = clicksign_create_envelope(envelope_name, metadata=envelope_metadata)

    # 9) Adicionar documento (upload do PDF)
    filename = f"contrato_b2b_{deal_id}.pdf"
    document_id = clicksign_add_document(envelope_id, pdf_bytes, filename, deal_id=deal_id)

    # 10) Criar signatário principal (contato do deal)
    full_name = f"{contact_props.get('firstname', '')} {contact_props.get('lastname', '')}".strip()
    signer_email = contact_props.get("email")
    signer_doc = contact_props.get("cpf")
    birthday = contact_props.get("date_of_birth")

    signer_id = clicksign_add_signer(
        envelope_id=envelope_id,
        name=full_name or "Cliente",
        email=signer_email,
        has_documentation=bool(signer_doc),
        cpf=signer_doc,
        birthday=birthday,
        phone_number=contact_props.get("phone"),
    )

    # 11) Adicionar segundo signatário (owner do deal, se disponível)
    second_signer_id = None

    if owner and isinstance(owner, dict):
        props = owner.get("properties") if isinstance(owner.get("properties"), dict) else owner
        owner_email = props.get("email") or owner.get("email") or owner.get("emailAddress")
        owner_cpf = props.get("cpf") or props.get("document")
        owner_birthday = (
            props.get("date_of_birth")
            or props.get("dateOfBirth")
            or props.get("birthday")
            or owner.get("date_of_birth")
        )
        owner_phone = props.get("phone") or owner.get("phone")
        first = props.get("firstName") or props.get("firstname") or owner.get("firstName") or ""
        last = props.get("lastName") or props.get("lastname") or owner.get("lastName") or ""
        owner_name = f"{first} {last}".strip()

        if owner_email:
            try:
                second_signer_id = clicksign_add_signer(
                    envelope_id=envelope_id,
                    name=owner_name,
                    email=owner_email,
                    has_documentation=False,
                    cpf=owner_cpf,
                    birthday=owner_birthday,
                    phone_number=owner_phone,
                    group=2,
                )
                print("Segundo signatário criado:", second_signer_id)
            except Exception as e:
                print("Falha ao criar segundo signatário:", e)

    # 12) Criar requisitos de assinatura
    signer_list = [signer_id]
    if second_signer_id:
        signer_list.append(second_signer_id)

    created_requirements = clicksign_add_requirement(
        envelope_id=envelope_id,
        signer_id=signer_list,
        document_id=document_id,
    )

    if isinstance(created_requirements, list):
        requirement_ids = created_requirements
    else:
        requirement_ids = [created_requirements]

    # 13) Criar requisitos de autenticação por e-mail
    auth_requirement_ids = []
    try:
        auth1 = clicksign_add_auth_requirement_token_email(
            envelope_id=envelope_id,
            document_id=document_id,
            signer_id=signer_id,
        )
        auth_requirement_ids.append(auth1)

        if second_signer_id:
            auth2 = clicksign_add_auth_requirement_token_email(
                envelope_id=envelope_id,
                document_id=document_id,
                signer_id=second_signer_id,
            )
            auth_requirement_ids.append(auth2)
    except Exception as e:
        print("Falha ao criar requirement(s) de autenticação:", e)

    # 14) Ativar envelope
    envelope_data = clicksign_activate_envelope(envelope_id)
    envelope_status = envelope_data["data"]["attributes"].get("status", "running")

    # 15) Notificar signatários
    try:
        clicksign_notify_envelope(envelope_id, message="Por favor, assine o contrato B2B.")
    except Exception as e:
        print("Falha ao notificar signatário:", e)

    # 16) Atualizar deal no HubSpot com metadados do Clicksign
    all_requirement_ids = requirement_ids + auth_requirement_ids

    try:
        update_deal_clicksign_metadata(
            deal_id=deal_id,
            envelope_id=envelope_id,
            envelope_status=envelope_status,
            document_id=document_id,
            signer_id=signer_id,
            requirements_ids=all_requirement_ids,
            signed=False,
            signed_at=None,
        )
    except Exception as e:
        print("Falha ao atualizar Deal no HubSpot:", e)

    return jsonify({
        "status": "sucesso",
        "dealId": deal_id,
        "envelope_id": envelope_id,
        "document_id": document_id,
        "signer_id": signer_id,
        "second_signer_id": second_signer_id,
        "requirement_ids": all_requirement_ids,
        "envelope_status": envelope_status,
    }), 201
