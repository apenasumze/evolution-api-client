# -*- coding: utf-8 -*-
"""Teste vivo do client contra uma instância real.

Envia uma amostra de cada categoria — são mensagens de verdade no aparelho de destino.
Uso: EVO_BASE=... EVO_KEY=... EVO_INSTANCE=... EVO_NUMBER=... python verificar_vivo.py
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from evolutionapi import EvolutionClient, EvolutionAPIError, EvolutionConnectionError
from evolutionapi.models.message import (
    Button, ButtonMessage, CarouselCard, CarouselMessage, FontType, LocationMessage,
    PollMessage, StatusMessage, StatusType, TextMessage,
)

BASE = os.environ.get("EVO_BASE")
KEY = os.environ.get("EVO_KEY")
INST = os.environ.get("EVO_INSTANCE")
NUM = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("EVO_NUMBER")

faltando = [nome for nome, valor in (
    ("EVO_BASE", BASE), ("EVO_KEY", KEY), ("EVO_INSTANCE", INST), ("EVO_NUMBER", NUM)) if not valor]
if faltando:
    sys.exit("defina: " + ", ".join(faltando))

api = EvolutionClient(BASE, KEY)
falhas = []


def roda(nome, fn, esperado=("key",)):
    try:
        r = fn()
    except EvolutionAPIError as e:
        print("  FALHA %-24s HTTP %s  %s" % (nome, e.status, str(e.detalhes())[:100]))
        falhas.append(nome)
        return None
    except Exception as e:
        print("  FALHA %-24s %s: %s" % (nome, type(e).__name__, str(e)[:100]))
        falhas.append(nome)
        return None
    mid = (r or {}).get("key", {}).get("id") if isinstance(r, dict) else None
    bom = bool(mid) if "key" in esperado else bool(r)
    print(("  OK    " if bom else "  FALHA ") + "%-24s %s" % (nome, mid or str(r)[:80]))
    if not bom:
        falhas.append(nome)
    return r


print("health:", api.health().get("version"), "| instância:", INST, "| destino:", NUM)
print()

roda("messages.send_text", lambda: api.messages.send_text(
    INST, TextMessage(NUM, "[SDK 3.0.1.4] texto via modelo tipado")))

roda("messages.send_location", lambda: api.messages.send_location(
    INST, LocationMessage(NUM, -23.561414, -46.655881, "Av. Paulista", "Paulista 1578")))

roda("messages.send_poll", lambda: api.messages.send_poll(
    INST, PollMessage(NUM, "[SDK] enquete", ["A", "B"])))

roda("messages.send_buttons", lambda: api.messages.send_buttons(
    INST, ButtonMessage(NUM, "[SDK] botões",
                        [Button("reply", "Responder", id="b1"),
                         Button("pix", "PIX", name="Teste", key_type="random",
                                key="123e4567-e89b-12d3-a456-426614174000")])))

roda("messages.send_buttons(copy)", lambda: api.messages.send_buttons(
    INST, ButtonMessage(NUM, "[SDK] copy com header",
                        [Button("copy", "Copiar", copy_code="EVO")],
                        thumbnail_url="https://picsum.photos/300")))

roda("messages.send_carousel", lambda: api.messages.send_carousel(
    INST, CarouselMessage(NUM, "[SDK] carrossel", [
        CarouselCard("card 1", "https://picsum.photos/300/200",
                     [Button("reply", "Ver", id="c1")], title="Card 1"),
        CarouselCard("card 2", "https://picsum.photos/300/201",
                     [Button("url", "Site", url="https://example.com")], title="Card 2")])))

def envia_status():
    """Status é o único envio que pode fechar a conexão antes de responder.

    Se o HTTP cair, confirma pelo histórico (chat/findMessages) que o conteúdo
    foi gravado em status@broadcast — nesse caso considera enviado.
    """
    texto = "[SDK] status tipado %s" % time.strftime("%H:%M:%S")
    modelo = StatusMessage(StatusType.TEXT, texto, status_jid_list=[NUM],
                           background_color="#1133aa", font=FontType.NORICAN_REGULAR)
    try:
        return api.messages.send_status(INST, modelo)
    except EvolutionConnectionError:
        for _ in range(3):
            time.sleep(3)
            historico = api.chat.find_messages(
                INST, {"where": {"key": {"remoteJid": "status@broadcast"}}, "limit": 5})
            registros = (historico.get("messages") or {}).get("records", []) \
                if isinstance(historico, dict) else []
            if any(texto in str(m.get("message") or {}) for m in registros):
                return {"key": {"id": "confirmado-no-historico: " + texto}}
        raise


roda("messages.send_status", envia_status)

roda("instances.connection_state", lambda: api.instances.connection_state(INST),
     esperado=("all",))

roda("settings.find", lambda: api.settings.find(INST), esperado=("all",))

print()
if falhas:
    print("FALHAS:", len(falhas), falhas)
    sys.exit(1)
print("tudo passou no teste vivo")
