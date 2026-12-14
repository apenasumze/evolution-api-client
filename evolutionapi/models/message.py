# -*- coding: utf-8 -*-
"""Modelos de domínio (contratos) do SDK — espelham os DTOs da Evolution API 2.3.8.4.

Regra de ouro deste pacote: `to_dict()` devolve só o que foi informado. Campo None não
vai no payload, para a API aplicar o próprio default. Campo obrigatório que faltar deve
falhar ANTES da requisição, com mensagem clara (fail-fast, não default silencioso).
"""

from enum import Enum


# ---------------------------------------------------------------- enums
class MediaType(str, Enum):
    IMAGE = "image"
    VIDEO = "video"
    DOCUMENT = "document"
    AUDIO = "audio"


class StatusType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"


class FontType(int, Enum):
    SERIF = 1
    NORICAN_REGULAR = 2
    BRYNDAN_WRITE = 3
    BEBASNEUE_REGULAR = 4
    OSWALD_HEAVY = 5


class ButtonType(str, Enum):
    REPLY = "reply"
    COPY = "copy"
    URL = "url"
    CALL = "call"
    PIX = "pix"


class PixKeyType(str, Enum):
    PHONE = "phone"
    EMAIL = "email"
    CPF = "cpf"
    CNPJ = "cnpj"
    RANDOM = "random"


class Presence(str, Enum):
    UNAVAILABLE = "unavailable"
    AVAILABLE = "available"
    COMPOSING = "composing"
    RECORDING = "recording"
    PAUSED = "paused"


# ---------------------------------------------------------------- base
class BaseMessage:
    """Serialização com descarte de None e validação de obrigatórios."""

    _required = ()
    _allow_empty = ()

    def to_dict(self):
        faltando = []
        for campo in self._required:
            valor = getattr(self, campo, None)
            if valor is None or valor is False or (campo not in self._allow_empty
                                 and isinstance(valor, (str, list, tuple, dict, set)) and not valor):
                faltando.append(campo)
        if faltando:
            raise ValueError(
                "%s: campo(s) obrigatório(s) ausente(s): %s"
                % (type(self).__name__, ", ".join(faltando)))
        d = {}
        for k, v in self.__dict__.items():
            if v is None:
                continue
            d[k] = v.to_dict() if isinstance(v, BaseMessage) else v
        return d

    def __repr__(self):
        return "%s(%s)" % (type(self).__name__, self.to_dict())


def _enum(v, enum_type=None):
    valor = v.value if isinstance(v, Enum) else v
    if valor is not None and enum_type is not None:
        try:
            if enum_type is FontType and (isinstance(valor, bool) or not isinstance(valor, int)):
                raise ValueError()
            return enum_type(valor).value
        except (TypeError, ValueError):
            raise ValueError("%s: valor inválido %r" % (enum_type.__name__, valor))
    return valor


def _normalizar_jids(lista):
    """Converte números crus em JID completo.

    Números crus são convertidos antes do envio. JIDs completos, incluindo
    grupos e LIDs, são mantidos; entradas vazias ou repetidas são recusadas.
    """
    if lista is None:
        return None
    if isinstance(lista, (str, bytes)):
        raise ValueError("status_jid_list precisa ser uma lista de destinatários")
    saida = []
    for item in lista:
        texto = str(item).strip()
        if "@" in texto:
            usuario, dominio = texto.split("@", 1)
            if not usuario or not dominio or "@" in dominio:
                raise ValueError("status_jid_list: JID inválido %r" % texto)
            jid = texto
        else:
            digitos = "".join(ch for ch in texto if ch.isdigit())
            if not digitos:
                raise ValueError("status_jid_list: número inválido %r" % texto)
            jid = digitos + "@s.whatsapp.net"
        if jid in saida:
            raise ValueError("status_jid_list: destinatário repetido %r" % jid)
        saida.append(jid)
    return saida


class QuotedMessage(BaseMessage):
    """Mensagem citada (reply). key vem de uma mensagem anterior."""

    _required = ("key",)

    def __init__(self, key, message=None):
        self.key = key
        self.message = message


class Metadata(BaseMessage):
    """Campos comuns a todos os envios dirigidos a um número."""

    def _meta(self, number, delay, quoted, mentions_everyone, mentioned):
        self.number = number
        self.delay = delay
        self.quoted = quoted.to_dict() if isinstance(quoted, BaseMessage) else quoted
        self.mentionsEveryOne = mentions_everyone
        self.mentioned = mentioned


# ---------------------------------------------------------------- texto/mídia
class TextMessage(Metadata):
    _required = ("number", "text")

    def __init__(self, number, text, delay=None, quoted=None, link_preview=None,
                 mentions_everyone=None, mentioned=None):
        self._meta(number, delay, quoted, mentions_everyone, mentioned)
        self.text = text
        self.linkPreview = link_preview


class MediaMessage(Metadata):
    _required = ("number", "mediatype")

    def __init__(self, number, mediatype, media=None, mimetype=None, caption=None,
                 file_name=None, delay=None, quoted=None, mentions_everyone=None,
                 mentioned=None):
        self._meta(number, delay, quoted, mentions_everyone, mentioned)
        self.mediatype = _enum(mediatype, MediaType)
        self.media = media
        self.mimetype = mimetype
        self.caption = caption
        self.fileName = file_name


class PtvMessage(Metadata):
    _required = ("number",)

    def __init__(self, number, video=None, delay=None, quoted=None,
                 mentions_everyone=None, mentioned=None):
        self._meta(number, delay, quoted, mentions_everyone, mentioned)
        self.video = video


class StickerMessage(Metadata):
    _required = ("number",)

    def __init__(self, number, sticker=None, delay=None, quoted=None,
                 mentions_everyone=None, mentioned=None):
        self._meta(number, delay, quoted, mentions_everyone, mentioned)
        self.sticker = sticker


class AudioMessage(Metadata):
    _required = ("number",)

    def __init__(self, number, audio=None, delay=None, quoted=None,
                 mentions_everyone=None, mentioned=None):
        self._meta(number, delay, quoted, mentions_everyone, mentioned)
        self.audio = audio


# ---------------------------------------------------------------- status
class StatusMessage(Metadata):
    """Status/story. `number` NÃO existe aqui: quem recebe é statusJidList/allContacts.

    CORREÇÃO sobre o client 0.1.2: inclui backgroundColor, que o servidor exige para
    status de texto, e valida isso antes de enviar.
    """

    _required = ("type", "content")

    def __init__(self, type, content=None, status_jid_list=None, all_contacts=None,
                 caption=None, background_color=None, font=None, delay=None,
                 quoted=None, mentions_everyone=None, mentioned=None):
        self._meta(None, delay, quoted, mentions_everyone, mentioned)
        del self.number  # status não usa "number"
        self.type = _enum(type, StatusType)
        self.content = content
        self.statusJidList = _normalizar_jids(status_jid_list)
        self.allContacts = all_contacts
        self.caption = caption
        self.backgroundColor = background_color
        self.font = _enum(font, FontType)

        if self.type == StatusType.TEXT.value and not background_color:
            raise ValueError(
                "StatusMessage: status de texto exige background_color "
                "(a API responde 400 'Background color is required')")
        if self.type == StatusType.TEXT.value and font is None:
            raise ValueError(
                "StatusMessage: status de texto exige font "
                "(a API responde 400 'Font is required') — use FontType ou 1..5")
        if not self.statusJidList and not all_contacts:
            raise ValueError(
                "StatusMessage: informe status_jid_list ou all_contacts=True, "
                "senão o status não tem destinatário")


# ---------------------------------------------------------------- localização
class LocationMessage(Metadata):
    _required = ("number", "latitude", "longitude", "name", "address")

    def __init__(self, number, latitude, longitude, name, address, delay=None,
                 quoted=None, mentions_everyone=None, mentioned=None):
        self._meta(number, delay, quoted, mentions_everyone, mentioned)
        self.latitude = latitude
        self.longitude = longitude
        self.name = name
        self.address = address


# ---------------------------------------------------------------- contato
class Contact(BaseMessage):
    _required = ("fullName", "phoneNumber")

    def __init__(self, full_name, phone_number, wuid=None, organization=None,
                 email=None, url=None):
        self.fullName = full_name
        self.phoneNumber = phone_number
        self.wuid = wuid or "".join(ch for ch in phone_number if ch.isdigit())
        self.organization = organization
        self.email = email
        self.url = url


class ContactMessage(Metadata):
    _required = ("number", "contact")

    def __init__(self, number, contact, delay=None, quoted=None,
                 mentions_everyone=None, mentioned=None):
        self._meta(number, delay, quoted, mentions_everyone, mentioned)
        self.contact = [c.to_dict() if isinstance(c, BaseMessage) else c for c in contact]


# ---------------------------------------------------------------- enquete
class PollMessage(Metadata):
    _required = ("number", "name", "selectableCount", "values")

    def __init__(self, number, name, values, selectable_count=1, delay=None,
                 quoted=None, mentions_everyone=None, mentioned=None, message_secret=None):
        self._meta(number, delay, quoted, mentions_everyone, mentioned)
        self.name = name
        if isinstance(values, (str, bytes)):
            raise ValueError("PollMessage: values precisa ser uma lista de opções")
        self.values = list(values)
        self.selectableCount = selectable_count
        self.messageSecret = message_secret
        if not 1 <= len(self.values) <= 10:
            raise ValueError("PollMessage: values precisa de 1 a 10 itens")
        if any(not isinstance(value, str) or not value for value in self.values):
            raise ValueError("PollMessage: cada opção precisa ser uma string não vazia")
        if len(set(self.values)) != len(self.values):
            raise ValueError("PollMessage: values não pode ter opções repetidas")
        if isinstance(selectable_count, bool) or not isinstance(selectable_count, int) \
                or not 0 <= selectable_count <= 10:
            raise ValueError("PollMessage: selectableCount precisa ser um inteiro entre 0 e 10")


# ---------------------------------------------------------------- lista
class ListRow(BaseMessage):
    _required = ("title", "rowId")

    def __init__(self, title, row_id, description=None):
        self.title = title
        self.rowId = row_id
        self.description = description


class ListSection(BaseMessage):
    _required = ("title", "rows")

    def __init__(self, title, rows):
        self.title = title
        self.rows = [r.to_dict() if isinstance(r, BaseMessage) else r for r in rows]
        if not self.rows:
            raise ValueError("ListSection: precisa de ao menos uma row")


class ListMessage(Metadata):
    _required = ("number", "title", "footerText", "buttonText", "sections")

    def __init__(self, number, title, button_text, footer_text, sections,
                 description=None, delay=None, quoted=None,
                 mentions_everyone=None, mentioned=None):
        self._meta(number, delay, quoted, mentions_everyone, mentioned)
        self.title = title
        self.description = description
        self.buttonText = button_text
        self.footerText = footer_text
        self.sections = [s.to_dict() if isinstance(s, BaseMessage) else s for s in sections]


# ---------------------------------------------------------------- botões
class Button(BaseMessage):
    """Botão. `type` define quais campos são obrigatórios:

    reply -> id | url -> url | call -> phoneNumber | copy -> copyCode | pix -> name/keyType/key
    """

    _required = ("type", "displayText")

    def __init__(self, type, display_text, id=None, url=None, copy_code=None,
                 phone_number=None, currency=None, name=None, key_type=None, key=None):
        self.type = _enum(type, ButtonType)
        self.displayText = display_text
        self.id = id
        self.url = url
        self.copyCode = copy_code
        self.phoneNumber = phone_number
        self.currency = currency
        self.name = name
        self.keyType = _enum(key_type, PixKeyType)
        self.key = key

        exigido = {"reply": self.id, "url": self.url, "call": self.phoneNumber,
                   "copy": self.copyCode, "pix": self.key}.get(self.type)
        if not exigido:
            raise ValueError("Button(type=%r): campo específico do tipo é obrigatório" % self.type)
        if self.type == "pix" and (not self.name or not self.keyType):
            raise ValueError("Button(type='pix'): name, key_type e key são obrigatórios")


class ButtonMessage(Metadata):
    """Mensagem com botões.

    CORREÇÃO sobre o client 0.1.2: inclui `thumbnailUrl`, exigido por esta build quando
    há botão do tipo `copy` ("Copy buttons require an image header").
    """

    _required = ("number",)

    def __init__(self, number, title, buttons, description=None, footer=None,
                 thumbnail_url=None, delay=None, quoted=None,
                 mentions_everyone=None, mentioned=None):
        self._meta(number, delay, quoted, mentions_everyone, mentioned)
        self.title = title
        self.description = description
        self.footer = footer
        self.thumbnailUrl = thumbnail_url
        self.buttons = [b.to_dict() if isinstance(b, BaseMessage) else b for b in buttons]
        if not self.buttons:
            raise ValueError("ButtonMessage: informe ao menos um botão")
        tipos = [b.get("type") for b in self.buttons]
        if "reply" in tipos and len(self.buttons) > 3:
            raise ValueError("ButtonMessage: com botão reply, o máximo é 3 botões")
        if tipos.count("pix") > 1:
            raise ValueError("ButtonMessage: apenas um botão PIX é permitido")

        tem_copy = any((b.get("type") if isinstance(b, dict) else b.type) == "copy"
                       for b in self.buttons)
        if tem_copy and not thumbnail_url:
            raise ValueError(
                "ButtonMessage: botão 'copy' exige thumbnail_url nesta build "
                "(a API responde 400 'Copy buttons require an image header')")


# ---------------------------------------------------------------- carrossel
class CarouselCard(BaseMessage):
    _required = ("body", "buttons", "imageUrl")

    def __init__(self, body, image_url, buttons, title=None, footer=None):
        self.title = title
        self.body = body
        self.footer = footer
        self.imageUrl = image_url
        self.buttons = [b.to_dict() if isinstance(b, BaseMessage) else b for b in buttons]
        if not 1 <= len(self.buttons) <= 3:
            raise ValueError("CarouselCard: 1 a 3 botões por card")
        if any(b.get("type") not in ("reply", "url", "call", "copy") for b in self.buttons):
            raise ValueError("CarouselCard: botões aceitos são reply, url, call e copy")


class CarouselMessage(Metadata):
    """CARROSSEL — ausente no client 0.1.2, implementado aqui.

    Limites da build: 1 a 10 cards; botões do card aceitam reply, url, call e copy.
    """

    _required = ("number", "body", "cards")

    def __init__(self, number, body, cards, delay=None, quoted=None,
                 mentions_everyone=None, mentioned=None):
        self._meta(number, delay, quoted, mentions_everyone, mentioned)
        self.body = body
        self.cards = [c.to_dict() if isinstance(c, BaseMessage) else c for c in cards]
        if not 1 <= len(self.cards) <= 10:
            raise ValueError("CarouselMessage: 1 a 10 cards")


# ---------------------------------------------------------------- template
class TemplateMessage(Metadata):
    """TEMPLATE — ausente no client 0.1.2. Só funciona na Cloud API; na Baileys a
    API responde 500 'Method not available in the Baileys service'."""

    _required = ("name", "language")

    def __init__(self, name, language, components=None, number=None, webhook_url=None):
        self.number = number
        self.name = name
        self.language = language
        self.components = components if components is not None else []
        self.webhookUrl = webhook_url


# ---------------------------------------------------------------- reação
class ReactionMessage(BaseMessage):
    _required = ("key", "reaction")
    _allow_empty = ("reaction",)  # string vazia remove a reação na imagem fork

    def __init__(self, key, reaction):
        self.key = key
        self.reaction = reaction
