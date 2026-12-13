# -*- coding: utf-8 -*-
"""Instância: criação, conexão, estado, logout, exclusão, presença, proxy."""

from urllib.parse import quote


class InstanceService:
    def __init__(self, client):
        self._c = client

    def create(self, instance_name, integration="WHATSAPP-BAILEYS", qrcode=True,
               number=None, token=None, **extra):
        corpo = {"instanceName": instance_name, "integration": integration, "qrcode": qrcode}
        if number:
            corpo["number"] = number
        if token:
            corpo["token"] = token
        corpo.update(extra)
        return self._c.http.post("instance/create", data=corpo)

    def fetch_all(self):
        return self._c.http.get("instance/fetchInstances")

    def connection_state(self, instance):
        return self._c.http.get("instance/connectionState/%s" % quote(instance))

    def connect(self, instance):
        """Devolve o QR code (base64) ou o pairing code."""
        return self._c.http.get("instance/connect/%s" % quote(instance))

    def restart(self, instance):
        return self._c.http.post("instance/restart/%s" % quote(instance))

    def logout(self, instance):
        return self._c.http.delete("instance/logout/%s" % quote(instance))

    def delete(self, instance):
        return self._c.http.delete("instance/delete/%s" % quote(instance))

    def set_presence(self, instance, presence):
        return self._c.http.post("instance/setPresence/%s" % quote(instance),
                                 data={"presence": getattr(presence, "value", presence)})

    # ------------------------------------------------------------ proxy
    def set_proxy(self, instance, host, port, protocol="http", username=None,
                  password=None):
        return self._c.http.post("proxy/set/%s" % quote(instance), data={
            "host": host, "port": port, "protocol": protocol,
            "username": username, "password": password})

    def find_proxy(self, instance):
        return self._c.http.get("proxy/find/%s" % quote(instance))
