# -*- coding: utf-8 -*-
"""Client Python da build Evolution API 2.3.8.4 (fork com correções de status).

Sem dependência externa: roda em Python 3.8+ com a stdlib.
"""

from .client import EvolutionClient, __version__
from .exceptions import (
    EvolutionAPIError,
    EvolutionAuthenticationError,
    EvolutionConnectionError,
    EvolutionError,
    EvolutionNotFoundError,
)

__all__ = [
    "EvolutionClient",
    "EvolutionError",
    "EvolutionAPIError",
    "EvolutionAuthenticationError",
    "EvolutionConnectionError",
    "EvolutionNotFoundError",
    "__version__",
]
