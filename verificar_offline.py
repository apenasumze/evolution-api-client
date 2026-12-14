# -*- coding: utf-8 -*-
"""Verificação offline do SDK: import, serialização e validação fail-fast.

Não faz requisição. Prova que o pacote carrega e que os contratos recusam payload ruim
antes de gastar chamada de API.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import evolutionapi
from evolutionapi import EvolutionClient
from evolutionapi.models.message import (
    Button, ButtonMessage, CarouselCard, CarouselMessage, Contact, ContactMessage,
    ListMessage, ListRow, ListSection, MediaMessage, PollMessage, StatusMessage,
    StatusType, TextMessage,
)

falhas = []


def ok(nome, cond, detalhe=""):
    print(("  OK    " if cond else "  FALHA ") + nome + (("  " + detalhe) if detalhe and not cond else ""))
    if not cond:
        falhas.append(nome)


def levanta(nome, fn):
    try:
        fn()
    except ValueError as e:
        print("  OK    %s (recusou: %s)" % (nome, str(e)[:70]))
        return
    print("  FALHA %s (deveria recusar)" % nome)
    falhas.append(nome)


print("versao do SDK:", evolutionapi.__version__)
c = EvolutionClient("https://exemplo.com/", "token-de-teste")
print("client:", c, "| base:", c.base_url)
print("servicos:", ", ".join(sorted(k for k in vars(c) if not k.startswith("_") and k != "http")))
print()

print("serializacao:")
t = TextMessage("5511999999999", "olá", delay=1000)
d = t.to_dict()
ok("TextMessage descarta None", set(d) == {"number", "text", "delay"}, str(d))
ok("TextMessage mantém delay", d["delay"] == 1000)

m = MediaMessage("5511999999999", "image", media="data:image/png;base64,AAA", caption="c")
ok("MediaMessage mediatype enum -> str", m.to_dict()["mediatype"] == "image")

ct = ContactMessage("5511999999999", [Contact("Fulano", "+5511999999999")])
ok("Contact gera wuid do telefone", ct.to_dict()["contact"][0]["wuid"] == "5511999999999")

lst = ListMessage("5511999999999", "T", "Ver", "rodapé",
                  [ListSection("S", [ListRow("item", "r1")])])
ok("ListMessage aninha rows", lst.to_dict()["sections"][0]["rows"][0]["rowId"] == "r1")

car = CarouselMessage("5511999999999", "corpo", [
    CarouselCard("card", "https://x/y.png", [Button("reply", "Ver", id="1")])])
ok("CarouselMessage existe", car.to_dict()["cards"][0]["imageUrl"] == "https://x/y.png")

ok("StatusMessage não tem 'number'",
   "number" not in StatusMessage(StatusType.TEXT, "x", status_jid_list=["5511999999999"],
                                 background_color="#000", font=1).to_dict())

_s = StatusMessage(StatusType.TEXT, "x", status_jid_list=["5511999999999", "123@g.us"],
                   background_color="#000", font=1).to_dict()
ok("StatusMessage normaliza número nu para JID",
   _s["statusJidList"] == ["5511999999999@s.whatsapp.net", "123@g.us"], str(_s["statusJidList"]))

print()
print("fail-fast (deve recusar antes da API):")
levanta("Button copy sem thumbnail",
        lambda: ButtonMessage("5511999999999", "t", [Button("copy", "C", copy_code="X")]))
levanta("Button sem campo do tipo",
        lambda: Button("pix", "PIX", name="n", key_type="random"))
levanta("Status de texto sem backgroundColor",
        lambda: StatusMessage(StatusType.TEXT, "x", status_jid_list=["1"]))
levanta("Status sem destinatário",
        lambda: StatusMessage(StatusType.TEXT, "x", background_color="#000", font=1))
levanta("Poll com 0 opções",
        lambda: PollMessage("1", "p", [], 1))
levanta("Poll selectableCount > 10",
        lambda: PollMessage("1", "p", ["a"], 11))
levanta("Carrossel com 11 cards",
        lambda: CarouselMessage("1", "b", [
            CarouselCard("c", "u", [Button("reply", "v", id="1")])] * 11))
levanta("CarouselCard com 4 botões",
        lambda: CarouselCard("c", "u", [Button("reply", "v", id=str(i)) for i in range(4)]))
levanta("ListSection sem rows",
        lambda: ListSection("S", []))

print()
ok("Button copy COM thumbnail",
      "thumbnailUrl" in ButtonMessage("5511999999999", "t",
                                      [Button("copy", "C", copy_code="X")],
                                      thumbnail_url="https://x/y.png").to_dict())

print()
if falhas:
    print("FALHAS:", len(falhas), falhas)
    sys.exit(1)
print("tudo passou")
