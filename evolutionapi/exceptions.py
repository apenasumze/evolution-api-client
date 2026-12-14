# -*- coding: utf-8 -*-
"""Exceções do SDK. Nenhuma herda de dependência externa."""


class EvolutionError(Exception):
    """Base de todos os erros do SDK."""

    def __init__(self, mensagem, status=None, corpo=None, headers=None, method=None,
                 url=None, outcome_unknown=False):
        super().__init__(mensagem)
        self.status = status
        self.corpo = corpo
        self.headers = dict(headers or {})
        self.method = method
        self.url = url
        self.outcome_unknown = outcome_unknown


class EvolutionConnectionError(EvolutionError):
    """Falha de comunicação; outcome_unknown sinaliza ausência de confirmação HTTP."""


class EvolutionAuthenticationError(EvolutionError):
    """401: apikey ausente/inválida, ou instância sem permissão."""


class EvolutionNotFoundError(EvolutionError):
    """404: rota ou recurso inexistente."""


class EvolutionAPIError(EvolutionError):
    """Erro devolvido pela API (4xx/5xx) com o corpo preservado."""

    def detalhes(self):
        """Mensagens de validação, quando a API devolve lista."""
        if isinstance(self.corpo, dict):
            resp = self.corpo.get("response")
            if isinstance(resp, dict):
                return resp.get("message")
            if isinstance(resp, list):
                return resp
            return self.corpo.get("message")
        return self.corpo
