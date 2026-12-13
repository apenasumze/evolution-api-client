# -*- coding: utf-8 -*-
"""Chat: leitura de mensagens/chats/contatos, presença, mídia, perfil, privacidade."""

from urllib.parse import quote


class ChatService:
    def __init__(self, client):
        self._c = client

    # ------------------------------------------------------------ leitura
    def find_messages(self, instance, where=None):
        return self._c.http.post("chat/findMessages/%s" % quote(instance),
                                 data=where or {})

    def find_chats(self, instance, where=None):
        return self._c.http.post("chat/findChats/%s" % quote(instance), data=where or {})

    def find_contacts(self, instance, where=None):
        return self._c.http.post("chat/findContacts/%s" % quote(instance), data=where or {})

    def find_status_messages(self, instance, where=None):
        return self._c.http.post("chat/findStatusMessage/%s" % quote(instance), data=where or {})

    def find_chat_by_remote_jid(self, instance, remote_jid):
        return self._c.http.get("chat/findChatByRemoteJid/%s?remoteJid=%s"
                                % (quote(instance), quote(remote_jid)))

    # ------------------------------------------------------------ ações
    def whatsapp_numbers(self, instance, numbers):
        return self._c.http.post("chat/whatsappNumbers/%s" % quote(instance),
                                 data={"numbers": numbers})

    def mark_as_read(self, instance, key):
        return self._c.http.post("chat/markMessageAsRead/%s" % quote(instance),
                                 data={"readMessages": key if isinstance(key, list) else [key]})

    def mark_chat_unread(self, instance, jid, from_me=False):
        return self._c.http.post("chat/markChatUnread/%s" % quote(instance),
                                 data={"chat": jid, "lastMessage": None, "fromMe": from_me})

    def archive_chat(self, instance, jid, archive=True):
        return self._c.http.post("chat/archiveChat/%s" % quote(instance),
                                 data={"chat": jid, "archive": archive})

    def delete_message(self, instance, message_id, remote_jid, from_me=True,
                       participant=None):
        corpo = {"id": message_id, "remoteJid": remote_jid, "fromMe": from_me}
        if participant:
            corpo["participant"] = participant
        return self._c.http.delete("chat/deleteMessageForEveryone/%s" % quote(instance),
                                   data=corpo)

    def update_message(self, instance, number, text, key):
        return self._c.http.post("chat/updateMessage/%s" % quote(instance),
                                 data={"number": number, "text": text, "key": key})

    def send_presence(self, instance, number, presence):
        return self._c.http.post("chat/sendPresence/%s" % quote(instance),
                                 data={"number": number,
                                       "presence": getattr(presence, "value", presence)})

    def block_user(self, instance, number, block):
        return self._c.http.post("chat/updateBlockStatus/%s" % quote(instance),
                                 data={"number": number, "status": "block" if block else "unblock"})

    # ------------------------------------------------------------ mídia
    def get_media_base64(self, instance, key, convert_to_mp4=False):
        return self._c.http.post("chat/getBase64FromMediaMessage/%s" % quote(instance),
                                 data={"message": {"key": key}, "convertToMp4": convert_to_mp4})

    def profile_picture_url(self, instance, number):
        return self._c.http.post("chat/fetchProfilePictureUrl/%s" % quote(instance),
                                 data={"number": number})

    # ------------------------------------------------------------ perfil
    def fetch_profile(self, instance, number):
        return self._c.http.post("chat/fetchProfile/%s" % quote(instance), data={"number": number})

    def fetch_business_profile(self, instance, number):
        return self._c.http.post("chat/fetchBusinessProfile/%s" % quote(instance),
                                 data={"number": number})

    def update_profile_name(self, instance, name):
        return self._c.http.post("chat/updateProfileName/%s" % quote(instance), data={"name": name})

    def update_profile_status(self, instance, status):
        return self._c.http.post("chat/updateProfileStatus/%s" % quote(instance),
                                 data={"status": status})

    def update_profile_picture(self, instance, picture):
        """picture: URL ou base64."""
        return self._c.http.post("chat/updateProfilePicture/%s" % quote(instance),
                                 data={"picture": picture})

    def remove_profile_picture(self, instance):
        return self._c.http.delete("chat/removeProfilePicture/%s" % quote(instance))

    def fetch_privacy_settings(self, instance):
        return self._c.http.get("chat/fetchPrivacySettings/%s" % quote(instance))

    def update_privacy_settings(self, instance, **settings):
        return self._c.http.post("chat/updatePrivacySettings/%s" % quote(instance), data=settings)
