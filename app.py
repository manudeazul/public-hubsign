"""
HubSign API - Integração HubSpot + Clicksign

Esta aplicação conecta a API do HubSpot com a API do Clicksign v3.0 para:
1. Criar documentos de contrato a partir de deals do HubSpot
2. Enviar para assinatura via Clicksign
3. Receber webhooks quando documentos são assinados
4. Atualizar informações de volta no HubSpot
"""

from flask import Flask

from src.routes import hubspot_oauth_bp, contracts_bp, webhooks_bp, quotes_bp, b2b_contracts_bp


def create_app():
    """Factory function para criar a aplicação Flask."""
    app = Flask(__name__)

    # Registrar blueprints
    app.register_blueprint(hubspot_oauth_bp)
    app.register_blueprint(contracts_bp)
    app.register_blueprint(webhooks_bp)
    app.register_blueprint(quotes_bp)
    app.register_blueprint(b2b_contracts_bp)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
