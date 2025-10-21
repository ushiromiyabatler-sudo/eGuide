from flask import Flask

from .config import AppConfig, get_settings
from .ldap_client import LDAPClient
from .views import configure_routes


def create_app(config: AppConfig | None = None) -> Flask:
    settings = config or get_settings()
    app = Flask(__name__)
    ldap_client = LDAPClient(settings)
    configure_routes(app, ldap_client, settings)
    return app
