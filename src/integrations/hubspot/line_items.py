from src.config import HUBSPOT_BASE_URL, LINE_ITEM_PROPERTIES
from .client import hs_get


def get_line_item(li_id: str):
    url = (
        f"{HUBSPOT_BASE_URL}/crm/v3/objects/line_items/{li_id}"
        f"?properties={','.join(LINE_ITEM_PROPERTIES)}"
    )
    resp = hs_get(url)
    resp.raise_for_status()
    return resp.json()
