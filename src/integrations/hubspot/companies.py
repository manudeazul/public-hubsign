from src.config import HUBSPOT_BASE_URL, COMPANY_PROPERTIES
from .client import hs_get


def get_company(company_id: str):
    # Use CRM v3 objects endpoint instead of legacy Companies v2 to avoid scope issues.
    # v3 endpoint requires the same OAuth token used for other CRM objects.
    url = (
        f"{HUBSPOT_BASE_URL}/crm/v3/objects/companies/{company_id}"
        f"?properties={','.join(COMPANY_PROPERTIES)}"
    )

    resp = hs_get(url)
    # If still forbidden, surface a clearer error with suggestion about scopes
    if resp.status_code == 403:
        raise Exception(
            "403 Forbidden when fetching company. Token may lack 'crm.objects.companies.read' scope. "
            "Reinstall the app with the correct scopes or verify the access token. "
            f"HubSpot response: {resp.status_code} - {resp.text}"
        )

    resp.raise_for_status()
    return resp.json()
