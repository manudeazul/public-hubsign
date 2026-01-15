from src.config import CLICKSIGN_TOKEN


def clicksign_headers():
    if not CLICKSIGN_TOKEN:
        raise Exception("CLICKSIGN_TOKEN não definido nas variáveis de ambiente.")
    return {
        "Authorization": CLICKSIGN_TOKEN,
        "Content-Type": "application/vnd.api+json",
        "accept": "application/json",
    }
