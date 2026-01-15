from flask import Blueprint, request, jsonify

from src.integrations.hubspot import (
    get_contact,
    get_company,
    get_owner,
    get_line_item,
    get_deal,
    update_deal_clicksign_metadata,
)
from src.integrations.hubspot.quotes import (
    get_quote,
    download_quote_pdf,
    get_quote_associated_contact_id,
    get_quote_associated_deal_id,
    get_quote_associated_company_ids,
    get_quote_associated_line_item_ids,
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

quotes_bp = Blueprint("quotes", __name__)


@quotes_bp.route("/send-quote-to-clicksign", methods=["POST"])
def send_quote_to_clicksign():
    """
    Endpoint para enviar um Quote do HubSpot para assinatura no Clicksign.

    O quote deve estar com status "PUBLISHED" para ter o PDF disponível.

    Request Body:
        {
            "quoteId": "123456789"  (obrigatório)
        }

    Response (201):
        {
            "status": "sucesso",
            "quoteId": "123456789",
            "dealId": "987654321",
            "envelope_id": "uuid",
            "document_id": "uuid",
            "signer_id": "uuid",
            "second_signer_id": "uuid" (opcional),
            "requirement_ids": ["uuid-1", "uuid-2"],
            "envelope_status": "running"
        }

    Errors:
        400 - quoteId não fornecido ou quote sem PDF
        404 - Quote não encontrado
        500 - Erro interno
    """
    data = request.get_json() or {}
    quote_id = data.get("quoteId")

    if not quote_id:
        return jsonify({"error": "quoteId obrigatório"}), 400

    # 1) Buscar quote do HubSpot
    try:
        quote = get_quote(quote_id)
    except Exception as e:
        return jsonify({"error": f"Erro ao buscar quote: {str(e)}"}), 404

    quote_props = quote.get("properties", {})
    quote_title = quote_props.get("hs_title", f"Quote {quote_id}")
    quote_status = quote_props.get("hs_status", "")

    print(f"Quote encontrado: {quote_title} (status: {quote_status})")

    # 2) Baixar PDF do quote
    pdf_bytes = download_quote_pdf(quote_id)

    if not pdf_bytes:
        return jsonify({
            "error": "Quote não possui PDF disponível. Verifique se o quote está publicado (status PUBLISHED).",
            "quote_status": quote_status,
        }), 400

    # 3) Buscar contato associado ao quote
    contact_id = get_quote_associated_contact_id(quote)
    if not contact_id:
        return jsonify({"error": "Quote sem contato associado"}), 400

    contact = get_contact(contact_id)
    contact_props = contact.get("properties", {})

    # 4) Buscar deal associado (para metadados)
    deal_id = get_quote_associated_deal_id(quote)
    deal = None
    deal_props = {}
    owner = None

    if deal_id:
        try:
            deal = get_deal(deal_id)
            deal_props = deal.get("properties", {})
            owner_id = deal_props.get("hubspot_owner_id")
            if owner_id:
                owner = get_owner(owner_id)
        except Exception as e:
            print(f"Aviso: Não foi possível buscar deal {deal_id}: {e}")

    # 5) Buscar companies associadas (opcional)
    company_ids = get_quote_associated_company_ids(quote)
    company = None
    if company_ids:
        try:
            company = get_company(company_ids[0])
        except Exception as e:
            print(f"Aviso: Não foi possível buscar company: {e}")

    # 6) Criar envelope no Clicksign
    envelope_name = f"Quote - {quote_title}"
    envelope_metadata = {
        "hubspot_quote_id": quote_id,
        "hubspot_deal_id": deal_id or "",
    }
    envelope_id = clicksign_create_envelope(envelope_name, metadata=envelope_metadata)

    # 7) Adicionar documento (upload do PDF do quote)
    filename = f"quote_{quote_id}.pdf"
    document_id = clicksign_add_document(
        envelope_id, pdf_bytes, filename, deal_id=deal_id or quote_id
    )

    # 8) Criar signatário principal (contato do quote)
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

    # 9) Adicionar segundo signatário (owner do deal, se disponível)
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

    # 10) Criar requisitos de assinatura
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

    # 11) Criar requisitos de autenticação por e-mail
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

    # 12) Ativar envelope
    envelope_data = clicksign_activate_envelope(envelope_id)
    envelope_status = envelope_data["data"]["attributes"].get("status", "running")

    # 13) Notificar signatários
    try:
        clicksign_notify_envelope(envelope_id, message="Por favor, assine o documento.")
    except Exception as e:
        print("Falha ao notificar signatário:", e)

    # 14) Atualizar deal no HubSpot (se houver deal associado)
    all_requirement_ids = requirement_ids + auth_requirement_ids

    if deal_id:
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
        "quoteId": quote_id,
        "dealId": deal_id,
        "envelope_id": envelope_id,
        "document_id": document_id,
        "signer_id": signer_id,
        "second_signer_id": second_signer_id,
        "requirement_ids": all_requirement_ids,
        "envelope_status": envelope_status,
    }), 201
