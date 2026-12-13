# Evolution API Client (Python)

Cliente Python para a **[Evolution API](https://github.com/EvolutionAPI/evolution-api) 2.3.8.4** —
build fork com as correções de status (texto, imagem, vídeo e áudio OGG/Opus). Versão **3.0.1.4**.

Consome a imagem fork do servidor; o client oficial (`evolutionapi` 0.1.2) não cobre `sendStatus`
nem `sendCarousel` nesta build. Compatível com a API 2.3.8.x padrão — os campos a mais só são
enviados quando usados.

Mesma arquitetura do client oficial (`client` + `services` + `models`), **sem dependência
externa**: roda em Python 3.8+ com a biblioteca padrão.

## Instalação

```bash
pip install .
# ou diretamente do repositório:
pip install git+https://github.com/apenasumze/evolution-api-client.git
# versão fixa (recomendado em produção):
pip install "git+https://github.com/apenasumze/evolution-api-client.git@v3.0.1.4"
```

> Este repositório usa o formato de objetos **SHA-256** do Git (IDs de 64 caracteres):
> requer Git **2.30+** e ferramentas que aceitem IDs nesse tamanho.

## Uso

```python
from evolutionapi import EvolutionClient
from evolutionapi.models.message import TextMessage, ButtonMessage, Button

api = EvolutionClient("https://evolutionapi.<dominio>", "<apikey>", timeout=120)

api.messages.send_text("minha-instancia", TextMessage("5511999999999", "olá"))

api.messages.send_buttons("minha-instancia", ButtonMessage(
    "5511999999999", "Título",
    [Button("pix", "Pagar", name="Loja", key_type="random", key="<uuid>")]))

# status/story
from evolutionapi.models.message import StatusMessage, StatusType, FontType
api.messages.send_status("minha-instancia", StatusMessage(
    StatusType.TEXT, "olá", status_jid_list=["5511999999999"],
    background_color="#1133aa", font=FontType.NORICAN_REGULAR))
```

## Serviços

| atributo | cobre |
|---|---|
| `messages` | 14 rotas de envio (texto, mídia, PTV, sticker, áudio, status, localização, contato, enquete, botões, lista, carrossel, reação, template) |
| `instances` | criar, conectar, estado, restart, logout, delete, presença, proxy |
| `chat` | mensagens, chats, contatos, presença, mídia, perfil, privacidade |
| `groups` | criação, participantes, convite, configurações, saída |
| `labels`, `settings`, `calls`, `templates`, `business`, `webhooks` | grupos menores |

73 endpoints no total.

## Modelos

Todos os contratos estão em `evolutionapi/models/message.py`, com validação **fail-fast** — o
modelo recusa antes de chamar a API:

- `ButtonMessage` com botão `copy` sem `thumbnail_url`
- `Button` sem o campo do seu tipo (`id`/`url`/`phoneNumber`/`copyCode`/`key`)
- `StatusMessage` de texto sem `background_color` ou sem `font`
- `StatusMessage` sem destinatário (`status_jid_list` ou `all_contacts=True`)
- `PollMessage` com 0 itens, > 10 itens ou `selectable_count` fora de 0–10
- `CarouselMessage` com > 10 cards; `CarouselCard` com > 3 botões

`StatusMessage` normaliza `status_jid_list`: número nu vira `@s.whatsapp.net` (a API pende ~60 s
com número nu e não entrega).

## Exceções

```
EvolutionError
├── EvolutionConnectionError    # rede, timeout, conexão fechada sem resposta
├── EvolutionAuthenticationError # 401
├── EvolutionNotFoundError       # 404
└── EvolutionAPIError            # 4xx/5xx, com .status e .detalhes()
```

## Verificação

```bash
python verificar_offline.py                                # sem rede
EVO_BASE=https://evolutionapi.exemplo.com EVO_KEY=<apikey> \
  EVO_INSTANCE=<instancia> EVO_NUMBER=<numero> python verificar_vivo.py
```

`verificar_vivo.py` envia mensagens reais — as quatro variáveis são obrigatórias e não têm
default: sem elas o script aborta antes de qualquer envio.

`verificar_offline.py` roda também no CI (Python 3.8, 3.10 e 3.12).

## Notas desta build

- `send_template` responde 500 em conexão Baileys (só Cloud API).
- Status de texto exige `backgroundColor` **e** `font`.
- `send_status` pode demorar ~60 s; use `timeout` ≥ 120.
- `media` aceita URL, base64 ou caminho local.
- Citar (`quoted`) e mencionar (`mentioned`) funcionam; o contexto fica na coluna
  `Message.contextInfo`, não dentro de `message`.

## Limitação conhecida

**Apagar status por API não funciona** nesta build: `delete_message` para `status@broadcast`
responde 201 e o status continua visível. Só pelo aparelho.

## Licença

MIT. O servidor Evolution API é Apache 2.0 — ver o repositório da imagem.
