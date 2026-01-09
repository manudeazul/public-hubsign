# -*- coding: utf-8 -*-
from datetime import date
from src.utils.formatters import format_date_br, money_br


def format_contract_data(
    deal: dict,
    company: dict | None,
    contact: dict | None,
    owner: dict | None,
    line_items: list[dict],
) -> dict:
    print(deal, company, contact, line_items)
    """
    Formata os dados do contrato para passar para gerar_formulario_seedz_atlas.
    """
    data_atual = format_date_br(date.today().isoformat())

    firstItem = line_items[0] if line_items else {}
    moeda = firstItem.get("properties", {}).get("hs_line_item_currency_code") if line_items else "BRL"
    if moeda == "BRL":
        moeda_str = "Real"

    peri_pagamento = firstItem.get("recurringbillingfrequency", "Mensal")

    produtos: list[dict] = []
    for li in line_items:
        props = li.get("properties", {}) if isinstance(li, dict) else {}
        nome_produto = props.get("name")

        data_inicio = format_date_br(props.get("hs_recurring_billing_start_date"))
        data_termino = format_date_br(props.get("data_termino"))

        prazo_assinatura = props.get("prazo_assinatura")

        quantidade_user = props.get("numero_de_usuarios") or ""
        quantidade_hecr = props.get("numero_hectares") or ""
        quantidade = f"{quantidade_user} usuários + {quantidade_hecr} hectares" if quantidade_user else ""

        preco_mensal = money_br(props.get("amount") or props.get("price") or deal.get("amount"))

        produtos.append({
            "nome_produto": nome_produto,
            "data_inicio": data_inicio,
            "data_termino": data_termino,
            "prazo_assinatura": prazo_assinatura,
            "quantidade": quantidade,
            "preco_mensal": preco_mensal,
        })

    full_name = contact.get("firstname", "") + " " + contact.get("lastname", "")
    ownerFullName = owner.get("firstName", "") + " " + owner.get("lastName", "")

    dados = {
        "parceiro": {
            "nome": company.get("name", "Nome da Empresa"),
            "cnpj": company.get("cnpj_", "000.000.000/0000-00"),
            "endereco": company.get("address", "Rua X, 123, Bairro Y, Cidade Z - UF, CEP 00.000-000"),
        },
        "produtos": produtos,
        "faturamento": {
            "moeda": moeda_str,
            "forma_pagamento": deal.get("forma_de_pagamento", "Boleto"),
            "periodicidade_pagamento": peri_pagamento,
            "prazo_pagamento": deal.get("prazo_de_pagamento", "-"),
            "email_fatura": contact.get("email", "example@exaple.com"),
        },
        "data_efetiva": data_atual,
        "assinaturas": {
            "seedz": {"nome": ownerFullName, "cargo": "Membro da seedz", "data": data_atual},
            "parceiro": {"nome": full_name, "cargo": contact.get("jobtitle", "-"), "data": data_atual},
            "testemunhas": [
                {"nome": deal.get("nome_testemunha_1", "Testemunha 1"), "cpf": deal.get("cpf_testemunha_1", "CPF 1")},
                {"nome": deal.get("nome_testemunha_2", "Testemunha 2"), "cpf": deal.get("cpf_testemunha_2", "CPF 2")},
            ],
        },
        "link_termos": deal.get("link_termos", ""),
    }

    return dados
