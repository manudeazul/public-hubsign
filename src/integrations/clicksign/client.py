import os


def clicksign_headers():
    token = os.getenv("CLICKSIGN_TOKEN", "")
    if not token:
        raise Exception("CLICKSIGN_TOKEN não definido nas variáveis de ambiente.")
    return {
        "Authorization": token,
        "Content-Type": "application/vnd.api+json",
        "accept": "application/json",
    }
