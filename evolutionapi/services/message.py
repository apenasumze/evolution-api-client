# -*- coding: utf-8 -*-
"""Serviço de mensagens: 14 rotas de envio da Evolution API 2.3.8.4."""

from ..models.message import BaseMessage


class MessageService:
    def __init__(self, client):
        self._c = client

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _body(msg):
        if isinstance(msg, BaseMessage):
            return msg.to_dict()
        if isinstance(msg, dict):
            return dict(msg)
        raise TypeError("esperado um modelo de mensagem ou dict, recebi %r" % type(msg))

    def _send_json(self, rota, instance, msg, instance_token):
        return self._c.http.post(
            "message/%s/%s" % (rota, instance), data=self._body(msg),
            instance_token=instance_token)

    def _send_multipart(self, rota, instance, msg, arquivo, campo, instance_token):
        """Envios que aceitam arquivo: o campo do arquivo tem prioridade sobre a string."""
        corpo = self._body(msg)
        arquivos = None
        if arquivo is not None:
            arquivos = {campo: arquivo}
            corpo.pop(campo, None)
        return self._c.http.post(
            "message/%s/%s" % (rota, instance), data=corpo, files=arquivos,
            instance_token=instance_token)

    # ------------------------------------------------------------ envios
    def send_text(self, instance, message, instance_token=None):
        return self._send_json("sendText", instance, message, instance_token)

    def send_media(self, instance, message, instance_token=None):
        """Mídia. `media` aceita URL, base64 ou caminho local de arquivo."""
        corpo = self._body(message)
        arquivo = None
        media = corpo.get("media")
        if isinstance(media, str) and not media.startswith(("http://", "https://", "data:")) \
                and len(media) < 1000:
            arquivo = media  # parece um caminho local
        return self._send_multipart("sendMedia", instance, corpo, arquivo, "media", instance_token)

    def send_ptv(self, instance, message, instance_token=None):
        return self._send_multipart("sendPtv", instance, message, None, "video", instance_token)

    def send_sticker(self, instance, message, instance_token=None):
        return self._send_multipart("sendSticker", instance, message, None, "sticker", instance_token)

    def send_whatsapp_audio(self, instance, message, instance_token=None):
        return self._send_multipart("sendWhatsAppAudio", instance, message, None, "audio", instance_token)

    def send_status(self, instance, message, instance_token=None):
        return self._send_json("sendStatus", instance, message, instance_token)

    def send_location(self, instance, message, instance_token=None):
        return self._send_json("sendLocation", instance, message, instance_token)

    def send_contact(self, instance, message, instance_token=None):
        return self._send_json("sendContact", instance, message, instance_token)

    def send_reaction(self, instance, message, instance_token=None):
        return self._send_json("sendReaction", instance, message, instance_token)

    def send_poll(self, instance, message, instance_token=None):
        return self._send_json("sendPoll", instance, message, instance_token)

    def send_list(self, instance, message, instance_token=None):
        return self._send_json("sendList", instance, message, instance_token)

    def send_buttons(self, instance, message, instance_token=None):
        return self._send_json("sendButtons", instance, message, instance_token)

    def send_carousel(self, instance, message, instance_token=None):
        """MÉTODO NOVO (ausente no client 0.1.2). Rota validada na build 2.3.8.4."""
        return self._send_json("sendCarousel", instance, message, instance_token)

    def send_template(self, instance, message, instance_token=None):
        """MÉTODO NOVO. Só funciona na Cloud API; em Baileys dá 500."""
        return self._send_json("sendTemplate", instance, message, instance_token)
