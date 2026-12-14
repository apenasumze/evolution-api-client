# -*- coding: utf-8 -*-
"""Cliente de baixo nível: HTTP puro (urllib), sem dependência externa.

Cuida de: montagem de URL, header apikey, JSON, multipart/form-data e tradução
de erro. Toda a camada de domínio (services/models) usa este objeto.
"""

import http.client
import json
import mimetypes
import os
import uuid
import urllib.error
import urllib.request

from .exceptions import (
    EvolutionAuthenticationError,
    EvolutionAPIError,
    EvolutionConnectionError,
    EvolutionNotFoundError,
)


class HttpClient:
    """HTTP client mínimo, síncrono, baseado só na stdlib."""

    def __init__(self, base_url, api_token, timeout=120.0):
        if not base_url:
            raise ValueError("base_url é obrigatório")
        if not api_token:
            raise ValueError("api_token é obrigatório")
        self.base_url = base_url.rstrip("/")
        self.api_token = api_token
        self.timeout = timeout

    # ------------------------------------------------------------------ url
    def _url(self, endpoint):
        return "%s/%s" % (self.base_url, endpoint.lstrip("/"))

    def _headers(self, instance_token=None, json_body=True):
        h = {"apikey": instance_token or self.api_token}
        if json_body:
            h["Content-Type"] = "application/json"
        return h

    # -------------------------------------------------------------- request
    def request(self, method, endpoint, data=None, files=None, instance_token=None):
        """Executa uma requisição e devolve o corpo já decodificado.

        files: dict {campo: caminho|(nome, bytes, mimetype)|file-like}
        """
        url = self._url(endpoint)
        headers = self._headers(instance_token, json_body=(files is None))

        body = None
        if files is not None:
            body, content_type = self._encode_multipart(data or {}, files)
            headers["Content-Type"] = content_type
        elif data is not None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")

        req = urllib.request.Request(url, data=body, headers=headers, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return self._decode(resp.read(), resp.status)
        except urllib.error.HTTPError as e:
            try:
                texto = e.read().decode("utf-8", "replace")
            except (OSError, http.client.HTTPException) as falha:
                raise EvolutionConnectionError(
                    "resposta HTTP incompleta em %s; confirme a operação antes de repetir" % url,
                    status=e.code, headers=e.headers, method=method.upper(), url=url,
                    outcome_unknown=True) from falha
            self._raise(e.code, texto, url, headers=e.headers, method=method.upper())
        except urllib.error.URLError as e:
            raise EvolutionConnectionError(
                "falha de conexão com %s: %s; confirme a operação antes de repetir"
                % (url, getattr(e, "reason", e)), method=method.upper(), url=url,
                outcome_unknown=True) from e
        except TimeoutError as e:
            raise EvolutionConnectionError(
                "timeout (%ss) em %s; confirme a operação antes de repetir" % (self.timeout, url),
                method=method.upper(), url=url, outcome_unknown=True) from e
        except (ConnectionError, OSError, http.client.HTTPException) as e:
            # RemoteDisconnected herda de ConnectionResetError, não de URLError.
            raise EvolutionConnectionError(
                "conexão encerrada sem resposta em %s (%s) — a operação pode ter "
                "sido aplicada; confirme antes de repetir" % (url, type(e).__name__),
                method=method.upper(), url=url, outcome_unknown=True) from e

    def get(self, endpoint, instance_token=None):
        return self.request("GET", endpoint, instance_token=instance_token)

    def post(self, endpoint, data=None, files=None, instance_token=None):
        return self.request("POST", endpoint, data=data, files=files, instance_token=instance_token)

    def put(self, endpoint, data=None, instance_token=None):
        return self.request("PUT", endpoint, data=data, instance_token=instance_token)

    def delete(self, endpoint, data=None, instance_token=None):
        return self.request("DELETE", endpoint, data=data, instance_token=instance_token)

    # ------------------------------------------------------------- helpers
    @staticmethod
    def _decode(raw, status):
        if not raw:
            return None
        texto = raw.decode("utf-8", "replace")
        try:
            return json.loads(texto)
        except ValueError:
            return texto

    @staticmethod
    def _raise(status, texto, url, headers=None, method=None):
        try:
            corpo = json.loads(texto)
        except ValueError:
            corpo = texto
        detalhe = corpo
        if isinstance(corpo, dict):
            detalhe = corpo.get("response") or corpo.get("message") or corpo
        erro = {401: EvolutionAuthenticationError, 404: EvolutionNotFoundError}.get(status, EvolutionAPIError)
        raise erro("HTTP %s em %s: %s" % (status, url, detalhe), status, corpo,
                   headers=headers, method=method, url=url)

    @staticmethod
    def _encode_multipart(campos, arquivos):
        boundary = "----EvolutionSDK" + uuid.uuid4().hex
        linhas = []

        def add(name, value, filename=None, ctype=None):
            if value is None:
                return
            if isinstance(value, bool):
                value = "true" if value else "false"
            elif isinstance(value, (bytes, bytearray, memoryview)):
                value = bytes(value)
            elif not isinstance(value, str):
                value = json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value)
            linhas.append(("--" + boundary).encode())
            if filename:
                linhas.append(('Content-Disposition: form-data; name="%s"; filename="%s"'
                               % (name, filename)).encode())
                linhas.append(("Content-Type: %s" % (ctype or "application/octet-stream")).encode())
            else:
                linhas.append(('Content-Disposition: form-data; name="%s"' % name).encode())
            linhas.append(b"")
            linhas.append(value.encode() if isinstance(value, str) else value)

        for k, v in campos.items():
            add(k, v)

        for campo, origem in arquivos.items():
            if isinstance(origem, tuple):
                nome, dados, ctype = origem
                add(campo, dados, nome, ctype)
            elif isinstance(origem, (str, os.PathLike)):
                caminho = str(origem)
                ctype = mimetypes.guess_type(caminho)[0] or "application/octet-stream"
                with open(caminho, "rb") as f:
                    add(campo, f.read(), os.path.basename(caminho), ctype)
            else:  # file-like
                nome = getattr(origem, "name", "arquivo")
                add(campo, origem.read(), os.path.basename(str(nome)))

        linhas.append(("--" + boundary + "--").encode())
        linhas.append(b"")
        corpo = b"\r\n".join(linhas)
        return corpo, "multipart/form-data; boundary=" + boundary
