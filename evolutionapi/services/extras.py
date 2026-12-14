# -*- coding: utf-8 -*-
"""Serviços auxiliares: labels, settings, call, template, business, webhook/eventos, S3."""

from urllib.parse import quote


class LabelService:
    def __init__(self, client):
        self._c = client

    def find(self, instance):
        return self._c.http.get("label/findLabels/%s" % quote(instance, safe=""))

    def handle(self, instance, number, label_id, action="add"):
        """action: add | remove."""
        return self._c.http.post("label/handleLabel/%s" % quote(instance, safe=""),
                                 data={"number": number, "labelId": label_id, "action": action})


class SettingsService:
    def __init__(self, client):
        self._c = client

    def set(self, instance, **settings):
        return self._c.http.post("settings/set/%s" % quote(instance, safe=""), data=settings)

    def find(self, instance):
        return self._c.http.get("settings/find/%s" % quote(instance, safe=""))


class CallService:
    def __init__(self, client):
        self._c = client

    def offer(self, instance, number, call_duration, is_video=False):
        """call_duration em segundos (1 a 15)."""
        if not 1 <= int(call_duration) <= 15:
            raise ValueError("call_duration precisa estar entre 1 e 15 segundos")
        return self._c.http.post("call/offer/%s" % quote(instance, safe=""),
                                 data={"number": number, "callDuration": call_duration,
                                       "isVideo": is_video})


class TemplateService:
    """Templates só existem na Cloud API; na Baileys a API responde 500."""

    def __init__(self, client):
        self._c = client

    def find(self, instance):
        return self._c.http.get("template/find/%s" % quote(instance, safe=""))

    def create(self, instance, name, language, category, components):
        return self._c.http.post("template/create/%s" % quote(instance, safe=""), data={
            "name": name, "language": language, "category": category,
            "components": components})

    def edit(self, instance, **campos):
        return self._c.http.post("template/edit/%s" % quote(instance, safe=""), data=campos)

    def delete(self, instance, name):
        return self._c.http.delete("template/delete/%s" % quote(instance, safe=""), data={"name": name})


class BusinessService:
    def __init__(self, client):
        self._c = client

    def get_catalog(self, instance, number=None):
        return self._c.http.post("business/getCatalog/%s" % quote(instance, safe=""),
                                 data={"number": number} if number else {})

    def get_collections(self, instance, number=None):
        return self._c.http.post("business/getCollections/%s" % quote(instance, safe=""),
                                 data={"number": number} if number else {})


class WebhookService:
    """Configuração de webhook/eventos por instância (grupo /webhook)."""

    def __init__(self, client):
        self._c = client

    def set(self, instance, enabled=True, url=None, by_events=False, events=None, **extra):
        if not isinstance(url, str) or not url:
            raise ValueError("webhook: url é obrigatória, inclusive ao desabilitar")
        if not isinstance(enabled, bool) or not isinstance(by_events, bool):
            raise ValueError("webhook: enabled e by_events precisam ser booleanos")
        if events is not None and (not isinstance(events, (list, tuple))
                                   or any(not isinstance(event, str) for event in events)):
            raise ValueError("webhook: events precisa ser uma lista de eventos")
        webhook = {"enabled": enabled, "url": url, "byEvents": by_events,
                   "events": list(events) if events is not None else []}
        webhook.update(extra)
        return self._c.http.post("webhook/set/%s" % quote(instance, safe=""),
                                 data={"webhook": webhook})

    def find(self, instance):
        return self._c.http.get("webhook/find/%s" % quote(instance, safe=""))
