# Evolution API Client (Python)

[![CI](https://github.com/apenasumze/evolution-api-client/actions/workflows/sdk.yml/badge.svg)](https://github.com/apenasumze/evolution-api-client/actions/workflows/sdk.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)

Cliente Python para a **[Evolution API](https://github.com/EvolutionAPI/evolution-api) 2.3.8.x**,
escrito só com a biblioteca padrão — sem `requests`, sem `httpx`, nada para instalar junto.

Nasceu para consumir uma build fork da 2.3.8.4 com correções no envio de **status** (texto, imagem,
vídeo e áudio OGG/Opus), mas funciona contra a 2.3.8.x padrão: os campos específicos do fork só
vão no payload quando você os usa.

## Por que este cliente

- **14 rotas de envio** — inclui `sendCarousel` e `sendTemplate`, além das 12 rotas do cliente
  oficial examinado (commit `043a7f9`). `sendStatus` e os campos de botão PIX já existem no oficial.
- **Validação fail-fast** — o modelo recusa antes da chamada o que o servidor rejeitaria com 400:
  botão `copy` sem thumbnail, status de texto sem cor/fonte, enquete com 0 ou mais de 10 opções.
- **`statusJidList` normalizado** — número nu vira `@s.whatsapp.net`; com número nu a API pendura
  ~60 s e não entrega.
- **Zero dependências** — urllib puro, roda em Python 3.8+.
- **Erros traduzidos** — HTTP, rede, timeout e conexão cortada viram exceções com tipo próprio.

## Requisitos

- Python **3.8+**
- Servidor Evolution API **2.3.8.x** (testado na 2.3.8.4)
- Para instalar direto do GitHub: Git **2.30+** (este repositório usa o formato de objetos SHA-256,
  com IDs de 64 caracteres)

## Instalação

```bash
pip install .
```

Direto do repositório:

```bash
pip install git+https://github.com/apenasumze/evolution-api-client.git
```

Versão fixa (recomendado em produção):

```bash
pip install "git+https://github.com/apenasumze/evolution-api-client.git@v3.0.1.4"
```

## Início rápido

```python
from evolutionapi import EvolutionClient
from evolutionapi.models.message import TextMessage

api = EvolutionClient("https://evolutionapi.exemplo.com", "<apikey>", timeout=120)

api.messages.send_text("minha-instancia", TextMessage("5511999999999", "olá"))
```

O `timeout` padrão é 120 s de propósito: `send_status` pode segurar a resposta por ~60 s.

## Serviços

Dez serviços, **76 métodos** no total.

| atributo    | métodos | cobre |
|-------------|---------|-------|
| `messages`  | 14 | envio: texto, mídia, PTV, sticker, áudio, status, localização, contato, enquete, botões, lista, carrossel, reação, template |
| `chat`      | 23 | mensagens, chats, contatos, presença, mídia, perfil, privacidade, bloqueio, arquivar |
| `groups`    | 16 | criação, participantes, convite, configurações, descrição, foto, saída |
| `instances` | 10 | criar, conectar, estado, restart, logout, delete, presença, proxy |
| `templates` | 4  | criar, editar, listar, apagar |
| `labels`    | 2  | listar, adicionar/remover de um contato |
| `settings`  | 2  | ler, alterar |
| `business`  | 2  | catálogo, coleções |
| `webhooks`  | 2  | ler, configurar |
| `calls`     | 1  | ofertar chamada |

Além dos serviços, o cliente expõe `health()` (versão/conectividade, sem chave) e `verify_token()`
(valida a apikey em uso).

## Modelos

Todos os contratos ficam em `evolutionapi/models/message.py`:

```
TextMessage    MediaMessage    PtvMessage      StickerMessage   AudioMessage
StatusMessage  LocationMessage ContactMessage  PollMessage      ListMessage
ButtonMessage  CarouselMessage TemplateMessage ReactionMessage  QuotedMessage
Metadata  Contact  Button  ListRow  ListSection  CarouselCard
MediaType  StatusType  FontType  ButtonType  PixKeyType  Presence
```

A validação é **fail-fast** — o modelo levanta `ValueError` antes de chamar a API:

- `ButtonMessage` com botão `copy` sem `thumbnail_url`
- `Button` sem o campo do seu tipo (`id`, `url`, `phone_number`, `copy_code` ou `key`);
  PIX também exige `name` e `key_type`
- `StatusMessage` de texto sem `background_color` ou sem `font`
- `StatusMessage` sem destinatário (`status_jid_list` ou `all_contacts=True`)
- `PollMessage` com 0 itens, mais de 10 itens, opções repetidas ou `selectable_count` que não
  seja inteiro entre 0 e 10; zero é válido
- `CarouselMessage` com mais de 10 cards; `CarouselCard` com mais de 3 botões
- PIX dentro de carrossel, mais de um PIX por mensagem ou mais de 3 botões numa mensagem com reply
- Tipo de mídia/status, fonte ou tipo de chave PIX fora dos respectivos enums
- `ListSection` sem nenhuma row

## Exemplos

### Status (story)

```python
from evolutionapi.models.message import StatusMessage, StatusType, FontType

api.messages.send_status("minha-instancia", StatusMessage(
    StatusType.TEXT,
    "texto do status",
    status_jid_list=["5511999999999"],      # número nu vira @s.whatsapp.net
    background_color="#1133aa",
    font=FontType.NORICAN_REGULAR,
))
```

`status_jid_list` é a **audiência**: só quem está na lista consegue decriptar o post. Para status
de mídia, `content` aceita URL ou base64 (imagem/vídeo) e base64 OGG/Opus (áudio) na build fork.

### Botões

```python
from evolutionapi.models.message import Button, ButtonMessage

api.messages.send_buttons("minha-instancia", ButtonMessage(
    "5511999999999",
    "Título",
    [Button("pix", "Pagar", name="Loja", key_type="random", key="<uuid>")],
))
```

### Carrossel

```python
from evolutionapi.models.message import Button, CarouselCard, CarouselMessage

api.messages.send_carousel("minha-instancia", CarouselMessage(
    "5511999999999",
    "escolha uma opção",
    [
        CarouselCard("card 1", "https://exemplo.com/1.png",
                     [Button("reply", "Ver", id="c1")], title="Card 1"),
        CarouselCard("card 2", "https://exemplo.com/2.png",
                     [Button("url", "Site", url="https://exemplo.com")], title="Card 2"),
    ],
))
```

### Enquete

```python
from evolutionapi.models.message import PollMessage

api.messages.send_poll("minha-instancia", PollMessage(
    "5511999999999", "Qual horário?", ["Manhã", "Tarde"], selectable_count=1))
```

### Mídia

```python
from evolutionapi.models.message import MediaMessage

api.messages.send_media("minha-instancia", MediaMessage(
    "5511999999999", "image", media="https://exemplo.com/foto.png", caption="legenda"))
```

`media` aceita URL, base64 ou caminho local existente, inclusive `pathlib.Path`.
Strings base64 não são tratadas como caminhos apenas por serem curtas. Para indicar um arquivo
explicitamente, use `file=`; ele tem prioridade sobre o campo do modelo:

```python
api.messages.send_media("minha-instancia", MediaMessage("5511999999999", "image"),
                        file="foto.png")
```

`send_ptv`, `send_sticker` e `send_whatsapp_audio` também aceitam `file=`. O upload usa o campo
multipart `file` exigido pela imagem. Arquivos abertos pelo chamador continuam sob sua responsabilidade
e não são fechados pelo cliente. Um caminho explícito inexistente gera erro antes da requisição.

### Configuração de webhook, proxy e presença

```python
api.webhooks.set("minha-instancia", url="https://exemplo.com/webhook",
                 by_events=True, events=["MESSAGES_UPSERT"], base64=False)
api.instances.set_proxy("minha-instancia", "proxy.exemplo.com", 8080, enabled=True)
api.chat.send_presence("minha-instancia", "5511999999999", "composing", delay=1000)
```

O webhook é enviado no envelope `webhook`, com `byEvents`. `events=None` ou `[]` seleciona todos
os eventos quando habilitado, conforme o comportamento da imagem. A URL é exigida inclusive ao
desabilitar. O proxy sempre envia `enabled` e a porta como string; credenciais ausentes são omitidas.
`delay` de presença é em milissegundos, com padrão zero.

Para marcar chat como não lido, informe `last_message` obtida no histórico, com `key` e,
quando disponível, `messageTimestamp`:

```python
api.chat.mark_chat_unread("minha-instancia", "5511999999999@s.whatsapp.net",
    last_message={"key": {"id": "<id>", "remoteJid": "5511999999999@s.whatsapp.net", "fromMe": False},
                  "messageTimestamp": 1700000000})
```

Sem `last_message`, o método gera `ValueError` antes do HTTP. Não há consulta automática ao histórico.
Os parâmetros anteriores permanecem na mesma posição; os novos argumentos são opcionais ao final.

### Responder citando

```python
from evolutionapi.models.message import QuotedMessage, TextMessage

api.messages.send_text("minha-instancia", TextMessage(
    "5511999999999",
    "respondendo",
    quoted=QuotedMessage({"id": "<id>", "remoteJid": "<jid>"}),
))
```

Use `quoted={"key": ...}` ou `quoted={"key": ..., "message": ...}`. Passar `pushName` junto da
key faz o servidor responder 400.

## Exceções

```
EvolutionError
├── EvolutionConnectionError       # rede, timeout, conexão encerrada sem resposta
├── EvolutionAuthenticationError   # 401
├── EvolutionNotFoundError         # 404
└── EvolutionAPIError              # 4xx/5xx, com .status e .detalhes()
```

`EvolutionConnectionError` também cobre `RemoteDisconnected` (que herda de `ConnectionResetError`,
não de `URLError`) — a mensagem avisa que a operação pode ter sido aplicada e que não se deve
repetir às cegas.

Erros preservam `status`, `corpo`, `headers`, `method` e `url` quando disponíveis, inclusive em
401/404. Falhas de comunicação, incluindo resposta truncada, têm `outcome_unknown=True`:
isso sinaliza ausência de confirmação HTTP e exige conferir o resultado antes de repetir.
O cliente não faz retries automáticos. Coordenadas zero e `ReactionMessage(key, "")` são aceitas;
a reação vazia solicita remoção da reação na imagem.

## Verificação

```bash
# sem rede: modelos, validações e serialização
python verificar_offline.py
python -m unittest discover -s tests -v

# envio real: exige as quatro variáveis, sem default
EVO_BASE=https://evolutionapi.exemplo.com \
EVO_KEY=<apikey> \
EVO_INSTANCE=<instancia> \
EVO_NUMBER=<numero> \
python verificar_vivo.py
```

`verificar_vivo.py` **manda mensagens de verdade** para o número informado. Sem as quatro variáveis
ele aborta antes do primeiro envio. A verificação offline roda no CI em Python 3.8, 3.10, 3.12
e 3.13 no Linux, além de 3.13 no Windows. Os testes de regressão cobrem multipart, contratos da
imagem, validações e erros de transporte com dados sintéticos. O CI também verifica o import fora
do checkout; o fluxo de release testa o wheel instalado em ambiente isolado.

## Release

Tag `vX.Y.Z` dispara `.github/workflows/release.yml`:

1. valida que a tag bate com `pyproject.toml` (falha se não bater);
2. roda `verificar_offline.py`;
3. builda wheel e sdist, testa o wheel isolado, valida com `twine check` e gera `SHA256SUMS`;
4. cria o GitHub Release com os três artefatos.

```bash
git tag -a v3.0.1.4 -m "Client 3.0.1.4"
git push origin v3.0.1.4
```

Não publica no PyPI — para isso é preciso configurar trusted publishing no repositório.

## Notas desta build

- `send_template` responde 500 em conexão Baileys (a rota só existe na Cloud API).
- Status de texto exige `backgroundColor` **e** `font`, embora nenhum dos dois esteja no `required`
  do schema — a validação é no service.
- `send_status` pode demorar ~60 s. O Traefik 3.x corta a conexão em 60 s por padrão
  (`readTimeout`), então `RemoteDisconnected` nessa rota não significa que o envio falhou.
- Citar (`quoted`) funciona e o contexto fica na coluna `contextInfo` da mensagem, não dentro do
  JSON `message`. Menção (`mentioned`) é aceita com 201, mas confirme no aparelho antes de
  depender dela.
- **Apagar status por API não funciona** nesta build: `delete_message` para `status@broadcast`
  responde 201 e o status continua visível. Só pelo aparelho.

## Estrutura

```
evolutionapi/
├── client.py          EvolutionClient — ponto de entrada, 10 serviços
├── http.py            urllib puro: URL, apikey, JSON, multipart, erros
├── exceptions.py      hierarquia de exceções
├── models/message.py  contratos e validação fail-fast
└── services/          message, chat, group, instance, extras
verificar_offline.py   verificação sem rede (roda no CI)
verificar_vivo.py      bateria de envio real
```

## Licença

MIT — ver [LICENSE](LICENSE). O servidor Evolution API é Apache 2.0.
