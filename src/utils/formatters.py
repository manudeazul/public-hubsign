# -*- coding: utf-8 -*-
from datetime import datetime


def format_date_br(iso_date: str | None) -> str:
    """
    Converte data ISO (YYYY-MM-DD ou datetime do HubSpot) para DD/MM/YYYY.
    """
    if not iso_date:
        return ""
    try:
        # HubSpot costuma mandar '2025-12-21T00:00:00.000Z' ou semelhante
        if "T" in iso_date:
            dt = datetime.fromisoformat(iso_date.replace("Z", "+00:00"))
        else:
            dt = datetime.fromisoformat(iso_date)
        return dt.strftime("%d/%m/%Y")
    except Exception:
        return ""


def money_br(value: str | float | int | None) -> str:
    """
    Converte valor numérico em 'R$ x.xxx,xx'. Se não tiver valor, retorna string vazia.
    """
    if value is None or value == "":
        return ""
    try:
        v = float(value)
        return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return str(value)
