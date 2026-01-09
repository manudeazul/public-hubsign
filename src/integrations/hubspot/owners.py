from src.config import HUBSPOT_BASE_URL
from .client import hs_get


def get_owner(owner_id: str):
    """
    Busca dados do owner (usuário proprietário do registro) via CRM Owners API (v3).

    Retorna o JSON completo do owner. Se der 403/404, a exceção será propagada.
    """
    url = f"{HUBSPOT_BASE_URL}/crm/v3/owners/{owner_id}"
    resp = hs_get(url)
    if resp.status_code == 403:
        raise Exception(
            resp.json()
        )
    resp.raise_for_status()
    return resp.json()
