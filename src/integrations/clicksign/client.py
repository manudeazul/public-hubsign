from src.config import CLICKSIGN_TOKEN


def clicksign_headers():
    if not CLICKSIGN_TOKEN:
        raise Exception("CLICKSIGN_TOKEN não definido nas variáveis de ambiente.")
    return {
        "Authorization": "9c44749b-f945-4218-a85a-f8ed1bb34d82",  # TODO VOLTAR A SER A VARAIVEL DE AMBIENTE
        "Content-Type": "application/vnd.api+json",
        "accept": "application/json",
    }
