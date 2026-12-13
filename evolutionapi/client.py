# -*- coding: utf-8 -*-
"""Cliente principal do SDK Evolution API.

    from evolutionapi import EvolutionClient
    from evolutionapi.models.message import TextMessage

    api = EvolutionClient("https://evolutionapi.example.com", "<apikey>")
    api.messages.send_text("minha-instancia", TextMessage("5511999999999", "olá"))
"""

from .http import HttpClient
from .services.message import MessageService
from .services.instance import InstanceService
from .services.chat import ChatService
from .services.group import GroupService
from .services.extras import (
    BusinessService,
    CallService,
    LabelService,
    SettingsService,
    TemplateService,
    WebhookService,
)

__version__ = "3.0.1.4"
__all__ = ["EvolutionClient", "__version__"]


class EvolutionClient:
    """Ponto único de entrada. Cada serviço fica num atributo.

    base_url : URL da API, com ou sem barra no fim
    api_token: apikey global da instância (header `apikey`)
    timeout  : segundos por requisição (status pode levar ~60 s)
    """

    def __init__(self, base_url, api_token, timeout=120.0):
        self.http = HttpClient(base_url, api_token, timeout=timeout)
        self.base_url = self.http.base_url

        self.instances = InstanceService(self)
        self.messages = MessageService(self)
        self.chat = ChatService(self)
        self.groups = GroupService(self)
        self.labels = LabelService(self)
        self.settings = SettingsService(self)
        self.calls = CallService(self)
        self.templates = TemplateService(self)
        self.business = BusinessService(self)
        self.webhooks = WebhookService(self)

    # ------------------------------------------------------------ utilitário
    def health(self):
        """GET / — confirma versão e conectividade (não exige chave)."""
        return self.http.get("")

    def verify_token(self):
        """POST /verify-creds — valida a apikey em uso."""
        return self.http.post("verify-creds")

    def __repr__(self):
        return "EvolutionClient(%r)" % self.base_url
