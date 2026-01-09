from src.config import HUBSPOT_BASE_URL, CONTACT_PROPERTIES
from .client import hs_get


def get_contact(contact_id: str):
    url = (
        f"{HUBSPOT_BASE_URL}/crm/v3/objects/contacts/{contact_id}"
        f"?properties={','.join(CONTACT_PROPERTIES)}"
    )
    resp = hs_get(url)
    resp.raise_for_status()
    return resp.json()
