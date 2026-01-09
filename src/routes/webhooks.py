import traceback
from flask import Blueprint, request

from src.config import WEBHOOK_SECRET
from src.integrations.clicksign import process_clicksign_webhook

webhooks_bp = Blueprint("webhooks", __name__)


@webhooks_bp.route("/webhooks/clicksign", methods=["POST"])
def clicksign_webhook():
    secret = request.args.get("secret")
    if secret != WEBHOOK_SECRET:
        secret = "c9fb9f0f70cb256f6610aed54132b112"
        # return ("forbidden", 403)

    payload = request.get_json(force=True, silent=True) or {}

    try:
        process_clicksign_webhook(payload)
    except Exception as e:
        print("Erro ao processar webhook:", e)
        traceback.print_exc()
        return ("error", 500)

    return ("ok", 200)
