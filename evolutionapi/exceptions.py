# -*- coding: utf-8 -*-
"""Exceções do SDK. Nenhuma herda de dependência externa."""


class EvolutionError(Exception):
    """Base de todos os erros do SDK."""


class EvolutionConnectionError(EvolutionError):
    """Falha de rede, DNS, timeout — a API não respondeu."""


class EvolutionAuthenticationError(EvolutionError):
    """401: apikey ausente/inválida, ou instância sem permissão."""


class EvolutionNotFoundError(EvolutionError):
    """404: rota ou recurso inexistente."""


class EvolutionAPIError(EvolutionError):
    """Erro devolvido pela API (4xx/5xx) com o corpo preservado."""

    def __init__(self, mensagem, status=None, corpo=None):
        super().__init__(mensagem)
        self.status = status
        self.corpo = corpo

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
