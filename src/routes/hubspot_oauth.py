import requests
from flask import Blueprint, request, jsonify, redirect

from src.config import (
    HUBSPOT_CLIENT_ID,
    HUBSPOT_CLIENT_SECRET,
    HUBSPOT_REDIRECT_URI,
)
from src.integrations.hubspot import save_tokens

hubspot_oauth_bp = Blueprint("hubspot_oauth", __name__)


# ============================================================
# OAUTH - INSTALAÇÃO DO APP
# ============================================================

@hubspot_oauth_bp.route("/hubspot/oauth/install")
def hubspot_install():
    """
    Envia o usuário para a tela de autorização do HubSpot.
    """
    scopes = [
        "crm.objects.deals.read",
        "crm.objects.deals.write",
        "crm.objects.contacts.read",
        "crm.objects.contacts.write",
        "crm.objects.line_items.read",
        "crm.objects.companies.read",
        "crm.schemas.companies.read",
        "crm.objects.owners.read",
        "crm.objects.quotes.read",
        "oauth",
    ]
    auth_url = (
        "https://app.hubspot.com/oauth/authorize"
        f"?client_id={HUBSPOT_CLIENT_ID}"
        f"&redirect_uri={HUBSPOT_REDIRECT_URI}"
        f"&scope={' '.join(scopes)}"
    )
    return redirect(auth_url)


# ============================================================
# OAUTH - CALLBACK DO HUBSPOT
# ============================================================

@hubspot_oauth_bp.route("/hubspot/oauth/callback")
def hubspot_callback():
    code = request.args.get("code")
    if not code:
        return "Erro: não veio 'code' no callback", 400

    token_url = "https://api.hubapi.com/oauth/v1/token"

    data = {
        "grant_type": "authorization_code",
        "client_id": HUBSPOT_CLIENT_ID,
        "client_secret": HUBSPOT_CLIENT_SECRET,
        "redirect_uri": HUBSPOT_REDIRECT_URI,
        "code": code,
    }

    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    resp = requests.post(token_url, data=data, headers=headers)
    if not resp.ok:
        return f"Erro ao trocar code por token: {resp.text}", resp.status_code

    tokens = resp.json()

    # Salvamos access_token + refresh_token em arquivo local
    save_tokens(tokens)

    return jsonify({
        "message": "Autorização concluída com sucesso!",
        "tokens_salvos": True,
        "tokens": tokens
    })
