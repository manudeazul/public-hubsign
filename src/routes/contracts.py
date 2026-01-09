from flask import Blueprint, request, jsonify

from src.integrations.hubspot import (
    get_deal,
    get_primary_contact_id,
    get_line_item_ids,
    get_companies_item_ids,
    get_contact,
    get_company,
    get_owner,
    get_line_item,
    update_deal_clicksign_metadata,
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
from src.services import gerar_formulario_seedz_atlas, format_contract_data

contracts_bp = Blueprint("contracts", __name__)


# ============================================================
# ENDPOINT PRINCIPAL - chamado pelo botão do HubSpot
# ============================================================

@contracts_bp.route("/create-contract", methods=["POST"])
def create_contract():
    data = request.get_json() or {}
    deal_id = data.get("dealId")

    if not deal_id:
        return jsonify({"error": "dealId obrigatório"}), 400

    # 1) Buscar deal
    deal = get_deal(deal_id)
    deal_props = deal["properties"]

    # 2) Buscar contato
    contact_id = get_primary_contact_id(deal)
    if not contact_id:
        return jsonify({"error": "Deal sem contato"}), 400

    contact = get_contact(contact_id)
    contact_props = contact["properties"]

    # 3) Itens de linha
    li_ids = get_line_item_ids(deal)
    line_items = [get_line_item(i) for i in li_ids]

    # 3.1) Company
    company_ids = get_companies_item_ids(deal)
    companies = [get_company(i) for i in company_ids]
    company = companies[0] if companies else None

    # 3.2) Get owners
    owner = get_owner(deal_props.get("hubspot_owner_id", ""))

    # 4) Gerar PDF
    # Monta lista de produtos a partir dos line_items do HubSpot

    dados = format_contract_data(
        deal=deal_props,
        company=company.get("properties", {}) if company else {},
        contact=contact_props,
        line_items=line_items,
        owner=owner,
    )

    # gerar_formulario_seedz_atlas devolve os bytes do PDF
    pdf_bytes = gerar_formulario_seedz_atlas(dados, "formulario_seedz_atlas.pdf", logo_path="https://seedz.ag/_next/static/media/logo.b2940fc1.svg")

    print(f"PDF gerado: {len(pdf_bytes)} bytes")
    filename = f"contrato_{deal_id}.pdf"

    # 5) Criar envelope no Clicksign
    envelope_name = f"Contrato Deal Final {deal_id}"
    envelope_metadata = {
        "hubspot_deal_id": deal_id,
    }
    envelope_id = clicksign_create_envelope(envelope_name, metadata=envelope_metadata)

    # 6) Adicionar documento (upload do PDF)
    document_id = clicksign_add_document(envelope_id, pdf_bytes, filename, deal_id=deal_id)

    # 7) Criar signatário (a partir do contato do HubSpot)
    full_name = f"{contact_props.get('firstname', '')} {contact_props.get('lastname', '')}".strip()
    signer_email = contact_props.get("email")
    signer_doc = contact_props.get("cpf")
    birthday = contact_props.get("date_of_birth")

    signer_id = clicksign_add_signer(
        envelope_id=envelope_id,
        name=full_name or "Cliente",
        email=signer_email,
        has_documentation=True,
        cpf=signer_doc,
        birthday=birthday,
        phone_number=contact_props.get("phone"),
    )

    # 7.1) Adicionar um SEGUNDO signatário (ex: owner / representante Seedz)
    # NOTA: `owner` vem do endpoint /crm/v3/owners/{id} e não é um Contact -
    # não devemos chamar get_contact() com esse ID (isso gerou 404).
    second_signer_id = None
    requirement2_id = None

    # Extract owner information robustly. HubSpot owners API may return
    # fields at top-level or under a `properties` object depending on client.
    owner_email = None
    owner_cpf = None
    owner_birthday = None
    owner_phone = None
    owner_name = None

    if isinstance(owner, dict):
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
                group=2,  # garante que signatários possam ser agrupados diferente do cliente
            )
            print("Segundo signatário criado:", second_signer_id)
        except Exception as e:
            print("Falha ao criar segundo signatário:", e)
    else:
        print("Nenhum email disponível para segundo signatário; pulando criação.")

    # 8) Criar requisito(s) de assinatura para todos os signatários presentes
    signer_list = [signer_id]
    if second_signer_id:
        signer_list.append(second_signer_id)

    created_requirements = clicksign_add_requirement(
        envelope_id=envelope_id,
        signer_id=signer_list,
        document_id=document_id,
    )

    # `created_requirements` pode ser uma string (se 1) ou lista (se >1)
    if isinstance(created_requirements, list):
        requirement_ids = created_requirements
    else:
        requirement_ids = [created_requirements]

    # Criar requisito(s) de autenticação por e-mail para cada signer (se desejar)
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

    print("Requisitos de autenticação criados:", auth_requirement_ids)

    # 9) Ativar envelope (entra em "running" / aguardando assinatura)
    envelope_data = clicksign_activate_envelope(envelope_id)
    envelope_status = envelope_data["data"]["attributes"].get("status", "running")

    # 10) Notificar signatário (disparar e-mail/sms/whatsapp)
    try:
        clicksign_notify_envelope(envelope_id, message="Por favor, assine o contrato.")
    except Exception as e:
        print("Falha ao notificar signatário:", e)

    # 11) Atualizar negócio no HubSpot com informações do Clicksign
    # Ajuste o nome das propriedades para o que você criou no portal
    # consolida todos os requirement ids
    requirements_ids = []
    requirements_ids.extend(requirement_ids)
    requirements_ids.extend(auth_requirement_ids)

    try:
        update_deal_clicksign_metadata(
            deal_id=deal_id,
            envelope_id=envelope_id,
            envelope_status=envelope_status,  # 'running' depois de ativar
            document_id=document_id,
            signer_id=signer_id,
            requirements_ids=requirements_ids,
            signed=False,
            signed_at=None,
        )
    except Exception as e:
        print("Falha ao atualizar Deal no HubSpot com dados da Clicksign:", e)

    return jsonify({
        "status": "sucesso",
        "dealId": deal_id,
        "envelope_id": envelope_id,
        "document_id": document_id,
        "signer_id": signer_id,
        "second_signer_id": second_signer_id,
        "requirement_ids": requirements_ids,
        "envelope_status": envelope_status,
    }), 201
