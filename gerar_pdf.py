from reportlab.lib.pagesizes import A4
import io
import base64
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor


def safe_str(value, default=""):
    """Converte valor para string, retornando default se for None."""
    return str(value) if value is not None else default


def gerar_formulario_seedz_atlas(dados: dict, arquivo_saida: str | None = None, logo_path: str | None = None, return_base64: bool = False):
    """
    Gera o 'Formulário de Pedido SEEDZ Atlas' espelhando o DOCX,
    com tabela de produtos dinâmica e toda a parte de formalização
    e assinaturas dentro de tables.
    """

    parceiro = dados.get("parceiro", {})
    produtos = dados.get("produtos", [])
    faturamento = dados.get("faturamento", {})
    data_efetiva = dados.get("data_efetiva", "XX/XX/XXXX")
    assin = dados.get("assinaturas", {})
    seedz_ass = assin.get("seedz", {})
    parceiro_ass = assin.get("parceiro", {})
    testemunhas = assin.get("testemunhas", [])
    link_termos = assin.get("link_termos", [])
    
    print()

    # ---------- Estilos ----------
    styles = getSampleStyleSheet()

    base = styles["Normal"]
    base.fontSize = 9
    base.leading = 11
    base.spaceAfter = 4

    parag = ParagraphStyle(
        "Parag",
        parent=base,
        fontSize=9,
        leading=11,
        spaceAfter=6,
    )

    small = ParagraphStyle(
        "Small",
        parent=base,
        fontSize=8,
        leading=10,
        spaceAfter=4,
    )

    title_style = ParagraphStyle(
        "TitleSeedz",
        parent=styles["Title"],
        alignment=1,
        fontSize=12,
        leading=14,
        spaceAfter=10,
    )

    section_header = ParagraphStyle(
        "SectionHeader",
        parent=base,
        fontSize=9,
        leading=11,
        spaceAfter=4,
    )

    # ---------- Documento ----------
    largura, altura = A4
    left_margin = 1.5 * cm
    right_margin = 1.5 * cm
    top_margin = 1.5 * cm
    bottom_margin = 1.5 * cm

    # Build PDF in memory so we can return bytes or base64 string
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=left_margin,
        rightMargin=right_margin,
        topMargin=top_margin,
        bottomMargin=bottom_margin,
    )

    story = []

    largura_util = largura - left_margin - right_margin

    # ---------- Cabeçalho (borda + logo) ----------
    def desenhar_cabecalho(c: canvas.Canvas, _doc):
        # logo centralizado
        if logo_path:
            logo_alt = 1.5 * cm
            logo_larg = 4 * cm
            x = (largura - logo_larg) / 2
            y = altura - top_margin - logo_alt * 0.3
            try:
                c.drawImage(
                    logo_path,
                    x,
                    y,
                    width=logo_larg,
                    height=logo_alt,
                    preserveAspectRatio=True,
                    mask="auto",
                )
            except Exception:
                pass

    # espaço para o logo
    story.append(Spacer(1, 1.8 * cm))

    # ---------- Título ----------
    story.append(Paragraph("FORMULÁRIO DE PEDIDO", title_style))

    # ---------- Texto introdutório ----------
    p1 = (
        "Este Formulário de Pedido discrimina as Soluções e os Serviços contratados entre as partes abaixo "
        "identificadas (individualmente “Parte” e coletivamente “Partes”) e que serão regidos pelo Contrato "
        "Master das Soluções SEEDZ (“Contrato”) que ficam neste ato incorporados ao presente instrumento "
        "por referência."
    )
    story.append(Paragraph(p1, parag))

    p2 = (
        "Na hipótese de conflito entre o Contrato e este Formulário de Pedido, que se refiram a disposições de "
        "preços, penalizações, indenizações e garantias, prevalecerão as previsões do Contrato. Na hipótese de "
        "conflito entre o Contrato e este Formulário de Pedido que se refiram tão somente a disposições técnicas "
        "e operacionais específicas, prevalecerão as disposições deste Formulário de Pedido."
    )
    story.append(Paragraph(p2, parag))

    p3 = (
        "Quando aplicável, os termos definidos no Contrato terão o mesmo significado neste Formulário de Pedido. "
        "Caso o Parceiro deseje adquirir Serviços adicionais, as Partes poderão firmar somente um Formulário de "
        "Pedido que incorporará os termos do Contrato."
    )
    story.append(Paragraph(p3, parag))

    story.append(Spacer(1, 0.4 * cm))

    # ---------- Bloco SEEDZ x PARCEIRO ----------
    header_seedz_color = HexColor("#009444")
    header_partner_color = HexColor("#1A4E8A")
    header_font_color = colors.white

    tabela_topo_data = [
        [
            Paragraph('<b>SEEDZ MARKETING E FIDELIDADE S/A (“SEEDZ”)</b>', small),
            Paragraph('<b>PARCEIRO (“PARCEIRO”)</b>', small),
        ],
        [
            Paragraph(
                "SEEDZ MARKETING E FIDELIDADE S/A<br/>"
                "CNPJ sob nº 27.152.808/0001-40<br/><br/>"
                "Rua Gonçalves Dias, nº 874, sala 401, Bairro Funcionários<br/>"
                "Belo Horizonte, Minas Gerais<br/>"
                "CEP 30.140-091",
                small,
            ),
            Paragraph(
                f"Nome: {safe_str(parceiro.get('nome'))}<br/>"
                f"CNPJ: {safe_str(parceiro.get('cnpj'))}<br/><br/>"
                f"Endereço: {safe_str(parceiro.get('endereco'))}",
                small,
            ),
        ],
    ]

    tabela_topo = Table(
        tabela_topo_data,
        colWidths=[largura_util / 2.0] * 2,
    )
    tabela_topo.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), header_seedz_color),
                ("BACKGROUND", (1, 0), (1, 0), header_partner_color),
                ("TEXTCOLOR", (0, 0), (-1, 0), header_font_color),
                ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOX", (0, 0), (-1, -1), 1, colors.black),
                ("INNERGRID", (0, 0), (-1, -1), 0.7, colors.black),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(tabela_topo)
    story.append(Spacer(1, 0.5 * cm))

    # ---------- Tabela de Produtos (dinâmica, sem linhas extra) ----------
    header_prod = [
        Paragraph("Nome do Produto", small),
        Paragraph("Data de Início", small),
        Paragraph("Data de Término", small),
        Paragraph("Prazo de Assinatura", small),
        Paragraph("Quantidade", small),
        Paragraph("Preço Mensal em Reais (R$)", small),
    ]

    dados_tabela_produtos = [header_prod]

    for p in produtos:
        dados_tabela_produtos.append(
            [
                Paragraph(safe_str(p.get("nome_produto")), small),
                Paragraph(safe_str(p.get("data_inicio")), small),
                Paragraph(safe_str(p.get("data_termino")), small),
                Paragraph(safe_str(p.get("prazo_assinatura")), small),
                Paragraph(safe_str(p.get("quantidade")), small),
                Paragraph(safe_str(p.get("preco_mensal")), small),
            ]
        )

    # se não tiver produto, só fica o header (tabela vazia)
    # colunas dimensionadas para caber bem o texto
    col_widths = [
        4.5 * cm,  # Nome
        2.6 * cm,  # Início
        2.6 * cm,  # Término
        3.0 * cm,  # Prazo
        3.0 * cm,  # Quantidade
        largura_util - (4.5 + 2.6 + 2.6 + 3.0 + 3.0) * cm,  # Preço
    ]

    tabela_prod = Table(
        dados_tabela_produtos,
        colWidths=col_widths,
        repeatRows=1,
    )
    tabela_prod.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("FONTSIZE", (0, 1), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.7, colors.black),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("ALIGN", (1, 1), (-1, -1), "CENTER"),
                ("ALIGN", (0, 1), (0, -1), "LEFT"),
            ]
        )
    )

    story.append(tabela_prod)
    story.append(Spacer(1, 0.6 * cm))

    # ---------- INFORMAÇÕES DE FATURAMENTO ----------
    header_fat = Table(
        [[Paragraph("<b>INFORMAÇÕES DE FATURAMENTO</b>", small)]],
        colWidths=[largura_util],
    )
    header_fat.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.lightgrey),
                ("BOX", (0, 0), (-1, -1), 0.7, colors.black),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(header_fat)

    linhas_fat = [
        [
            Paragraph("Moeda:", small),
            Paragraph(safe_str(faturamento.get("moeda")), small),
        ],
        [
            Paragraph("Forma de Pagamento:", small),
            Paragraph(safe_str(faturamento.get("forma_pagamento")), small),
        ],
        [
            Paragraph("Periodicidade de Pagamento:", small),
            Paragraph(safe_str(faturamento.get("periodicidade_pagamento")), small),
        ],
        [
            Paragraph("Prazo de Pagamento:", small),
            Paragraph(safe_str(faturamento.get("prazo_pagamento")), small),
        ],
        [
            Paragraph("E-mail para Envio de Fatura:", small),
            Paragraph(safe_str(faturamento.get("email_fatura")), small),
        ],
    ]

    tabela_fat = Table(
        linhas_fat,
        colWidths=[5.8 * cm, largura_util - 5.8 * cm],
    )
    tabela_fat.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.7, colors.black),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tabela_fat)
    story.append(Spacer(1, 0.5 * cm))

    # ---------- Termos adicionais (em parágrafo mesmo, como no modelo) ----------
    story.append(
        Paragraph(
            "As obrigações de pagamento não são canceláveis ou reembolsáveis, observando-se o prazo e "
            "condições acordados neste Formulário de Pedido.",
            small,
        )
    )
    story.append(Spacer(1, 0.1 * cm))
    story.append(Paragraph("<b>TERMOS E CONDIÇÕES ADICIONAIS:</b>", section_header))

    termos = (
        "Após a assinatura pelas Partes, este Formulário de Pedido se tornará legalmente vinculante, "
        "exceto se este Formulário de Pedido for rejeitado pela SEEDZ por um dos seguintes motivos: "
        "(i) o signatário abaixo não tem poderes de representação do PARCEIRO ao assinar este Formulário "
        "de Pedido, (ii) foram feitas alterações neste Formulário de Pedido (que não sejam a complementação "
        "das informações do pedido de compra e do bloco de assinatura) ou (iii) as informações do pedido de "
        "compra e a assinatura solicitadas estão incompletas ou não correspondem a nossos registros ou ao "
        "restante deste Formulário de Pedido. As assinaturas não poderão ser rejeitadas ou canceladas antes "
        "da Data de Término. Este Formulário de Pedido é regido pelos termos e condições do Contrato Master "
        f"das Soluções SEEDZ, o qual está disponível em: {link_termos}. Informações adicionais "
        "relacionadas às Soluções, Plataformas e Serviços Seedz podem ser encontradas nos Regulamentos da "
        "SEEDZ disponíveis em https://app.seedz.ag/terms e https://app.seedz.ag/privacy."
    )
    story.append(Paragraph(termos, small))
    story.append(Spacer(1, 0.5 * cm))

    # ---------- FORMALIZAÇÃO E ASSINATURAS (tudo em TABELAS) ----------
    # Header cinza
    header_formal = Table(
        [[Paragraph("<b>FORMALIZAÇÃO E ASSINATURAS</b>", small)]],
        colWidths=[largura_util],
    )
    header_formal.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.lightgrey),
                ("BOX", (0, 0), (-1, -1), 0.7, colors.black),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(header_formal)

    # Linhas 1), 2) e texto seguinte – cada uma em uma linha de tabela
    formal_rows = [
        [
            Paragraph(
                "1)  Assinatura Eletrônica. Se utilizadas assinaturas eletrônicas, as Partes concordam com "
                "sua utilização e as reconhecem como plenamente válidas.",
                small,
            )
        ],
        [
            Paragraph(
                f"2)  Data Efetiva: Este Formulário de Pedido é firmado na data de assinatura abaixo descrito, "
                f"produzindo efeitos a partir de {data_efetiva} (“Data Efetiva”).",
                small,
            )
        ],
        [
            Paragraph(
                "E, por estarem justas e contratadas, as Partes firmam o presente instrumento em 02 (duas) vias "
                "de igual teor e forma, na presença das testemunhas abaixo qualificadas na Data Efetiva "
                "descrita acima.",
                small,
            )
        ],
    ]
    tabela_formal = Table(formal_rows, colWidths=[largura_util])
    tabela_formal.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.7, colors.black),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(tabela_formal)
    story.append(Spacer(1, 0.4 * cm))

    # ---------- Bloco de assinaturas (Seedz, Parceiro, Testemunhas) – tudo table ----------
    # estrutura espelhando o print: título da Seedz, Nome/Cargo/Data, espaço,
    # título do Parceiro, Nome/Cargo/Data, espaço, Testemunhas, 1., NOME/CPF, 2., NOME/CPF.
    def get_test(i, key):
        if 0 <= i < len(testemunhas):
            return testemunhas[i].get(key, "")
        return ""

    assinatura_rows = [
        [Paragraph("<b>SEEDZ MARKETING E FIDELIDADE S/A</b>", small), ""],
        [Paragraph("Nome:", small), Paragraph(safe_str(seedz_ass.get("nome")), small)],
        [Paragraph("Cargo:", small), Paragraph(safe_str(seedz_ass.get("cargo")), small)],
        [Paragraph("Data:", small), Paragraph(safe_str(seedz_ass.get("data")), small)],
        ["", ""],
        [Paragraph("<b>PARCEIRO</b>", small), ""],
        [Paragraph("Nome:", small), Paragraph(safe_str(parceiro_ass.get("nome")), small)],
        [Paragraph("Cargo:", small), Paragraph(safe_str(parceiro_ass.get("cargo")), small)],
        [Paragraph("Data:", small), Paragraph(safe_str(parceiro_ass.get("data")), small)],
        ["", ""],
        [Paragraph("Testemunhas:", small), ""],
        [Paragraph("1.", small), ""],
        [
            Paragraph("NOME:", small),
            Paragraph(safe_str(get_test(0, "nome")), small),
        ],
        [
            Paragraph("CPF:", small),
            Paragraph(safe_str(get_test(0, "cpf")), small),
        ],
        ["", ""],
        [Paragraph("2.", small), ""],
        [
            Paragraph("NOME:", small),
            Paragraph(safe_str(get_test(1, "nome")), small),
        ],
        [
            Paragraph("CPF:", small),
            Paragraph(safe_str(get_test(1, "cpf")), small),
        ],
    ]

    tabela_ass = Table(
        assinatura_rows,
        colWidths=[largura_util * 0.25, largura_util * 0.75],
    )
    tabela_ass.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.7, colors.black),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tabela_ass)

    # ---------- Gera o PDF ----------
    doc.build(
        story,
        onFirstPage=desenhar_cabecalho,
        onLaterPages=desenhar_cabecalho,
    )

    pdf_bytes = buffer.getvalue()

    # opcional: salvar em disco se o caller passou um caminho
    if arquivo_saida:
        try:
            with open(arquivo_saida, "wb") as f:
                f.write(pdf_bytes)
        except Exception:
            # não falhar somente por não conseguir salvar localmente
            pass

    if return_base64:
        return base64.b64encode(pdf_bytes).decode("ascii")

    return pdf_bytes

# dados = {
#     "parceiro": {
#         "nome": "Fazenda Modelo LTDA",
#         "cnpj": "12.345.678/0001-99",
#         "endereco": "Rua X, 123, Bairro Y, Cidade Z - UF, CEP 00.000-000",
#     },
#     "produtos": [
#         {
#             "nome_produto": "SEEDZ Atlas",
#             "data_inicio": "",
#             "data_termino": "",
#             "prazo_assinatura": "12 meses",
#             "quantidade": "x usuários + x hectares",
#             "preco_mensal": "R$ xxxx",
#         }
#         # pode ter mais linhas se quiser
#     ],
#     "faturamento": {
#         "moeda": "Real",
#         "forma_pagamento": "Boleto",
#         "periodicidade_pagamento": "Mensal",
#         "prazo_pagamento": "20 dias",
#         "email_fatura": "",
#     },
#     "data_efetiva": "XX/XX/XXXX",
#     "assinaturas": {
#         "seedz": {"nome": "", "cargo": "", "data": ""},
#         "parceiro": {"nome": "", "cargo": "", "data": ""},
#         "testemunhas": [
#             {"nome": "", "cpf": ""},
#             {"nome": "", "cpf": ""},
#         ],
#     },
# }

# gerar_formulario_seedz_atlas(dados, "formulario_seedz_atlas.pdf", logo_path="https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcS4w64TJB9QbjhTw18k8xGkkfZsvtGOkbeucQ&s")
