import os
import json
import requests
from typing import Dict

from src.config import (
    HUBSPOT_CLIENT_ID,
    HUBSPOT_CLIENT_SECRET,
    HUBSPOT_TOKENS_FILE,
)


# ============================================================
# ARMAZENAMENTO LOCAL DOS TOKENS (para teste)
# ============================================================

def save_tokens(token_data: Dict[str, str]):
    with open(HUBSPOT_TOKENS_FILE, "w") as f:
        json.dump(token_data, f)


def load_tokens() -> Dict[str, str]:
    if not os.path.exists(HUBSPOT_TOKENS_FILE):
        return {}
    with open(HUBSPOT_TOKENS_FILE, "r") as f:
        return json.load(f)


# ============================================================
# RENOVAÇÃO DO ACCESS TOKEN
# ============================================================

def refresh_access_token():
    tokens = load_tokens()
    refresh_token = tokens.get("refresh_token")

    if not refresh_token:
        raise Exception("Nenhum refresh_token salvo. Instale o app novamente.")

    token_url = "https://api.hubapi.com/oauth/v1/token"

    data = {
        "grant_type": "refresh_token",
        "client_id": HUBSPOT_CLIENT_ID,
        "client_secret": HUBSPOT_CLIENT_SECRET,
        "refresh_token": refresh_token,
    }

    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    resp = requests.post(token_url, data=data, headers=headers)
    if not resp.ok:
        raise Exception(f"Erro ao renovar token: {resp.text}")

    new_tokens = resp.json()
    save_tokens(new_tokens)
    return new_tokens["access_token"]


# ============================================================
# HEADER DINÂMICO
# ============================================================

def hubspot_headers():
    tokens = load_tokens()
    access_token = tokens.get("access_token")

    if not access_token:
        raise Exception("Nenhum access_token encontrado. Instale o app.")

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    return headers


# ============================================================
# FUNÇÕES HUBSPOT (COM AUTO-REFRESH)
# ============================================================

def hs_get(url: str):
    """
    GET com auto-renovação de token se der 401/403.
    """
    resp = requests.get(url, headers=hubspot_headers())
    if resp.status_code in (401, 403):
        refresh_access_token()
        resp = requests.get(url, headers=hubspot_headers())
    return resp


def hs_patch(url: str, body: dict):
    resp = requests.patch(url, json=body, headers=hubspot_headers())
    if resp.status_code in (401, 403):
        refresh_access_token()
        resp = requests.patch(url, json=body, headers=hubspot_headers())
    return resp
