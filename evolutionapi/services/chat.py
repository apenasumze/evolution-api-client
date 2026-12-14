# -*- coding: utf-8 -*-
"""Chat: leitura de mensagens/chats/contatos, presença, mídia, perfil, privacidade."""

from urllib.parse import quote


class ChatService:
    def __init__(self, client):
        self._c = client

    # ------------------------------------------------------------ leitura
    def find_messages(self, instance, where=None):
        return self._c.http.post("chat/findMessages/%s" % quote(instance, safe=""),
                                 data=where or {})

    def find_chats(self, instance, where=None):
        return self._c.http.post("chat/findChats/%s" % quote(instance, safe=""), data=where or {})

    def find_contacts(self, instance, where=None):
        return self._c.http.post("chat/findContacts/%s" % quote(instance, safe=""), data=where or {})

    def find_status_messages(self, instance, where=None):
        return self._c.http.post("chat/findStatusMessage/%s" % quote(instance, safe=""), data=where or {})

    def find_chat_by_remote_jid(self, instance, remote_jid):
        return self._c.http.get("chat/findChatByRemoteJid/%s?remoteJid=%s"
                                % (quote(instance, safe=""), quote(remote_jid, safe="")))

    # ------------------------------------------------------------ ações
    def whatsapp_numbers(self, instance, numbers):
        return self._c.http.post("chat/whatsappNumbers/%s" % quote(instance, safe=""),
                                 data={"numbers": numbers})

    def mark_as_read(self, instance, key):
        return self._c.http.post("chat/markMessageAsRead/%s" % quote(instance, safe=""),
                                 data={"readMessages": key if isinstance(key, list) else [key]})

    def mark_chat_unread(self, instance, jid, from_me=False, last_message=None):
        """last_message: mensagem do histórico, com key e messageTimestamp opcional."""
        if not isinstance(last_message, dict) or not isinstance(last_message.get("key"), dict):
            raise ValueError("mark_chat_unread: informe last_message com a key da última mensagem")
        mensagem = dict(last_message)
        key = dict(mensagem["key"])
        if not isinstance(key.get("id"), str) or not key["id"]:
            raise ValueError("mark_chat_unread: last_message.key.id é obrigatório")
        key.setdefault("remoteJid", jid)
        key.setdefault("fromMe", from_me)
        if key["remoteJid"] != jid:
            raise ValueError("mark_chat_unread: last_message pertence a outro chat")
        if not isinstance(key["fromMe"], bool):
            raise ValueError("mark_chat_unread: last_message.key.fromMe precisa ser booleano")
        mensagem["key"] = key
        return self._c.http.post("chat/markChatUnread/%s" % quote(instance, safe=""),
                                 data={"chat": jid, "lastMessage": mensagem})

    def archive_chat(self, instance, jid, archive=True):
        return self._c.http.post("chat/archiveChat/%s" % quote(instance, safe=""),
                                 data={"chat": jid, "archive": archive})

    def delete_message(self, instance, message_id, remote_jid, from_me=True,
                       participant=None):
        corpo = {"id": message_id, "remoteJid": remote_jid, "fromMe": from_me}
        if participant:
            corpo["participant"] = participant
        return self._c.http.delete("chat/deleteMessageForEveryone/%s" % quote(instance, safe=""),
                                   data=corpo)

    def update_message(self, instance, number, text, key):
        return self._c.http.post("chat/updateMessage/%s" % quote(instance, safe=""),
                                 data={"number": number, "text": text, "key": key})

    def send_presence(self, instance, number, presence, delay=0):
        """delay: duração da presença em milissegundos."""
        if isinstance(delay, bool) or not isinstance(delay, (int, float)) or delay < 0:
            raise ValueError("send_presence: delay precisa ser um número não negativo")
        return self._c.http.post("chat/sendPresence/%s" % quote(instance, safe=""),
                                 data={"number": number,
                                       "presence": getattr(presence, "value", presence),
                                       "delay": delay})

    def block_user(self, instance, number, block):
        return self._c.http.post("chat/updateBlockStatus/%s" % quote(instance, safe=""),
                                 data={"number": number, "status": "block" if block else "unblock"})

    # ------------------------------------------------------------ mídia
    def get_media_base64(self, instance, key, convert_to_mp4=False):
        return self._c.http.post("chat/getBase64FromMediaMessage/%s" % quote(instance, safe=""),
                                 data={"message": {"key": key}, "convertToMp4": convert_to_mp4})

    def profile_picture_url(self, instance, number):
        return self._c.http.post("chat/fetchProfilePictureUrl/%s" % quote(instance, safe=""),
                                 data={"number": number})

    # ------------------------------------------------------------ perfil
    def fetch_profile(self, instance, number):
        return self._c.http.post("chat/fetchProfile/%s" % quote(instance, safe=""), data={"number": number})

    def fetch_business_profile(self, instance, number):
        return self._c.http.post("chat/fetchBusinessProfile/%s" % quote(instance, safe=""),
                                 data={"number": number})

    def update_profile_name(self, instance, name):
        return self._c.http.post("chat/updateProfileName/%s" % quote(instance, safe=""), data={"name": name})

    def update_profile_status(self, instance, status):
        return self._c.http.post("chat/updateProfileStatus/%s" % quote(instance, safe=""),
                                 data={"status": status})

    def update_profile_picture(self, instance, picture):
        """picture: URL ou base64."""
        return self._c.http.post("chat/updateProfilePicture/%s" % quote(instance, safe=""),
                                 data={"picture": picture})

    def remove_profile_picture(self, instance):
        return self._c.http.delete("chat/removeProfilePicture/%s" % quote(instance, safe=""))

    def fetch_privacy_settings(self, instance):
        return self._c.http.get("chat/fetchPrivacySettings/%s" % quote(instance, safe=""))

    def update_privacy_settings(self, instance, **settings):
        return self._c.http.post("chat/updatePrivacySettings/%s" % quote(instance, safe=""), data=settings)
