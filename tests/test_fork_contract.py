"""Regressões offline dos contratos da imagem fork 2.3.8.4.

Referência: apenasumze/evolution-api-2.3.8.x-mod,
commit 498864c3824990de158e9074811a10c2bb1c0b4c.
Não faz envios reais; todas as chamadas HTTP são simuladas.
"""

import http.client
import io
import json
import tempfile
import unittest
import urllib.error
from email import policy
from email.parser import BytesParser
from pathlib import Path
from unittest.mock import Mock, patch

from evolutionapi import (
    EvolutionAPIError, EvolutionAuthenticationError, EvolutionClient,
    EvolutionConnectionError, EvolutionNotFoundError,
)
from evolutionapi.http import HttpClient
from evolutionapi.models.message import (
    AudioMessage, Button, ButtonMessage, CarouselCard, CarouselMessage, FontType,
    LocationMessage, MediaMessage, MediaType, PixKeyType, PollMessage, PtvMessage,
    ReactionMessage, StatusMessage, StatusType, StickerMessage, TextMessage,
)


class Response(io.BytesIO):
    status = 201


def multipart_parts(body, content_type):
    headers = ("Content-Type: " + content_type + "\r\nMIME-Version: 1.0\r\n\r\n").encode()
    return list(BytesParser(policy=policy.default).parsebytes(headers + body).iter_parts())


class UploadTests(unittest.TestCase):
    def setUp(self):
        self.client = EvolutionClient("https://audit.invalid", "synthetic-token")
        self.requests = []

        def respond(request, **kwargs):
            self.requests.append(request)
            return Response(b'{"key":{"id":"synthetic"}}')

        self.opener = patch("urllib.request.urlopen", side_effect=respond)
        self.opener.start()
        self.addCleanup(self.opener.stop)

    def test_binary_multipart_preserves_all_bytes(self):
        original = bytes(range(256))
        for value in (original, bytearray(original), memoryview(original)):
            with self.subTest(kind=type(value).__name__):
                body, content_type = HttpClient._encode_multipart(
                    {"delay": 0, "flag": False, "quoted": {"key": {"id": "x"}}},
                    {"file": ("audit.bin", value, "application/octet-stream")})
                parts = multipart_parts(body, content_type)
                self.assertEqual(parts[-1].get_payload(decode=True), original)
                self.assertEqual(parts[-1].get_filename(), "audit.bin")
                self.assertEqual(parts[0].get_payload(decode=True), b"0")
                self.assertEqual(parts[1].get_payload(decode=True), b"false")
                self.assertEqual(json.loads(parts[2].get_payload(decode=True)), {"key": {"id": "x"}})

    def test_existing_path_uses_file_field_and_preserves_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.png"
            content = bytes(range(256))
            path.write_bytes(content)
            for source in (str(path), path):
                with self.subTest(kind=type(source).__name__):
                    model = MediaMessage("5511999999999", "image", media=source)
                    self.client.messages.send_media("audit", model)
                    req = self.requests[-1]
                    parts = multipart_parts(req.data, req.get_header("Content-type"))
                    files = [p for p in parts if p.get_filename()]
                    self.assertEqual(len(files), 1)
                    self.assertEqual(files[0].get_param("name", header="content-disposition"), "file")
                    self.assertEqual(files[0].get_payload(decode=True), content)
                    self.assertEqual(model.media, source)
                    self.assertNotIn("media", [p.get_param("name", header="content-disposition") for p in parts])

    def test_urls_and_base64_use_json(self):
        for media in ("aGVsbG8=", "A" * 12000, "https://audit.invalid/a.png", "data:image/png;base64,aGVsbG8="):
            with self.subTest(length=len(media)):
                self.client.messages.send_media("audit", MediaMessage("1", "image", media=media))
                self.assertEqual(self.requests[-1].get_header("Content-type"), "application/json")
                self.assertEqual(json.loads(self.requests[-1].data)["media"], media)

    def test_all_four_upload_routes_accept_explicit_file(self):
        cases = [
            ("send_media", MediaMessage("1", "image", media="https://audit.invalid/ignored"), "media"),
            ("send_ptv", PtvMessage("1", video="ignored"), "video"),
            ("send_sticker", StickerMessage("1", sticker="ignored"), "sticker"),
            ("send_whatsapp_audio", AudioMessage("1", audio="ignored"), "audio"),
        ]
        for method, message, removed in cases:
            with self.subTest(method=method):
                getattr(self.client.messages, method)("audit", message, "instance-token",
                    file=("audit.bin", b"\x00\xff", "application/octet-stream"))
                req = self.requests[-1]
                parts = multipart_parts(req.data, req.get_header("Content-type"))
                self.assertEqual(req.get_header("Apikey"), "instance-token")
                self.assertEqual(parts[-1].get_param("name", header="content-disposition"), "file")
                self.assertEqual(parts[-1].get_payload(decode=True), b"\x00\xff")
                self.assertNotIn(removed, [p.get_param("name", header="content-disposition") for p in parts])

    def test_file_like_is_not_closed_by_client(self):
        stream = io.BytesIO(b"\x00\xff")
        self.client.messages.send_media("audit", MediaMessage("1", "image"), file=stream)
        self.assertFalse(stream.closed)
        req = self.requests[-1]
        self.assertEqual(multipart_parts(req.data, req.get_header("Content-type"))[-1].get_payload(decode=True), b"\x00\xff")

    def test_missing_explicit_file_fails_before_http(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                self.client.messages.send_media("audit", MediaMessage("1", "image"), file=Path(tmp) / "absent.png")
        self.assertEqual(self.requests, [])


class ServiceContractTests(unittest.TestCase):
    def setUp(self):
        self.client = EvolutionClient("https://audit.invalid", "synthetic-token")
        self.client.http = Mock()

    def test_webhook_envelope_names_and_extensions(self):
        self.client.webhooks.set("audit", url="https://audit.invalid/hook", by_events=True,
            events=["MESSAGES_UPSERT"], base64=True, headers={"X-Audit": "synthetic"})
        self.client.http.post.assert_called_once_with("webhook/set/audit", data={"webhook": {
            "enabled": True, "url": "https://audit.invalid/hook", "byEvents": True,
            "events": ["MESSAGES_UPSERT"], "base64": True, "headers": {"X-Audit": "synthetic"}}})

    def test_webhook_always_supplies_event_list(self):
        self.client.webhooks.set("audit", url="https://audit.invalid/hook")
        self.assertEqual(self.client.http.post.call_args.kwargs["data"]["webhook"]["events"], [])

    def test_webhook_disable_keeps_required_url(self):
        self.client.webhooks.set("audit", enabled=False, url="https://audit.invalid/hook")
        webhook = self.client.http.post.call_args.kwargs["data"]["webhook"]
        self.assertIs(webhook["enabled"], False)
        self.assertEqual(webhook["events"], [])

    def test_invalid_webhook_is_rejected_before_request(self):
        for kwargs in ({}, {"url": "https://audit.invalid", "events": "MESSAGES_UPSERT"},
                       {"url": "https://audit.invalid", "enabled": "true"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.client.webhooks.set("audit", **kwargs)
        self.client.http.post.assert_not_called()

    def test_proxy_enabled_port_and_optional_credentials(self):
        self.client.instances.set_proxy("audit", "proxy.audit.invalid", 8080)
        self.client.http.post.assert_called_once_with("proxy/set/audit", data={
            "enabled": True, "host": "proxy.audit.invalid", "port": "8080", "protocol": "http"})

    def test_proxy_can_be_disabled_and_keep_credentials(self):
        self.client.instances.set_proxy("audit", "proxy.audit.invalid", "8080",
            username="synthetic", password="synthetic", enabled=False)
        data = self.client.http.post.call_args.kwargs["data"]
        self.assertIs(data["enabled"], False)
        self.assertEqual(data["username"], "synthetic")
        self.assertEqual(data["password"], "synthetic")

    def test_presence_supplies_delay_and_preserves_explicit_duration(self):
        for delay in (0, 1500):
            with self.subTest(delay=delay):
                if delay:
                    self.client.chat.send_presence("audit", "1", "composing", delay=delay)
                else:
                    self.client.chat.send_presence("audit", "1", "composing")
                self.assertEqual(self.client.http.post.call_args.kwargs["data"]["delay"], delay)

    def test_negative_presence_delay_is_rejected(self):
        with self.assertRaises(ValueError):
            self.client.chat.send_presence("audit", "1", "composing", delay=-1)
        self.client.http.post.assert_not_called()

    def test_unread_requires_last_message_without_automatic_lookup(self):
        with self.assertRaisesRegex(ValueError, "last_message"):
            self.client.chat.mark_chat_unread("audit", "1@s.whatsapp.net")
        self.assertEqual(self.client.http.mock_calls, [])

    def test_unread_last_message_is_copied_and_keeps_authoritative_key(self):
        key = {"id": "synthetic", "remoteJid": "1@s.whatsapp.net", "fromMe": True}
        message = {"key": key, "messageTimestamp": 1234}
        self.client.chat.mark_chat_unread("audit", "1@s.whatsapp.net", last_message=message)
        data = self.client.http.post.call_args.kwargs["data"]
        self.assertEqual(data, {"chat": "1@s.whatsapp.net", "lastMessage": message})
        self.assertIsNot(data["lastMessage"], message)
        self.assertIsNot(data["lastMessage"]["key"], key)
        self.assertTrue(data["lastMessage"]["key"]["fromMe"])

    def test_unread_defaults_key_from_existing_arguments(self):
        self.client.chat.mark_chat_unread("audit", "1@s.whatsapp.net", True,
            last_message={"key": {"id": "synthetic"}})
        key = self.client.http.post.call_args.kwargs["data"]["lastMessage"]["key"]
        self.assertEqual(key, {"id": "synthetic", "remoteJid": "1@s.whatsapp.net", "fromMe": True})

    def test_unread_rejects_message_from_another_chat(self):
        with self.assertRaisesRegex(ValueError, "outro chat"):
            self.client.chat.mark_chat_unread("audit", "1@s.whatsapp.net", last_message={
                "key": {"id": "synthetic", "remoteJid": "2@s.whatsapp.net", "fromMe": False}})
        self.client.http.post.assert_not_called()

    def test_instance_segment_encoding_is_consistent_across_services(self):
        instance = "loja A/?#"
        encoded = "loja%20A%2F%3F%23"
        operations = [
            lambda: self.client.messages.send_text(instance, TextMessage("1", "Test")),
            lambda: self.client.chat.find_chats(instance),
            lambda: self.client.groups.fetch_all(instance),
            lambda: self.client.instances.connect(instance),
            lambda: self.client.labels.find(instance),
        ]
        for operation in operations:
            self.client.http.reset_mock()
            operation()
            self.assertIn("/" + encoded, self.client.http.mock_calls[0].args[0])


class ModelContractTests(unittest.TestCase):
    def test_zero_coordinates_are_valid(self):
        data = LocationMessage("1", 0.0, 0.0, "Test", "Test").to_dict()
        self.assertEqual(data["latitude"], 0.0)
        self.assertEqual(data["longitude"], 0.0)

    def test_poll_zero_is_valid(self):
        self.assertEqual(PollMessage("1", "Test", ["A", "B"], 0).to_dict()["selectableCount"], 0)

    def test_empty_reaction_removes_reaction_but_none_is_missing(self):
        key = {"id": "synthetic", "remoteJid": "1@s.whatsapp.net", "fromMe": True}
        self.assertEqual(ReactionMessage(key, "").to_dict()["reaction"], "")
        with self.assertRaises(ValueError):
            ReactionMessage(key, None).to_dict()

    def test_empty_required_text_is_still_rejected(self):
        for text in (None, "", False):
            with self.subTest(text=text), self.assertRaises(ValueError):
                TextMessage("1", text).to_dict()

    def test_poll_invalid_options_and_counts(self):
        for values in ([], ["A"] * 2, [""], [1], "AB", [str(i) for i in range(11)]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                PollMessage("1", "Test", values)
        for count in (1.5, "1", True, -1, 11):
            with self.subTest(count=count), self.assertRaises(ValueError):
                PollMessage("1", "Test", ["A", "B"], count)

    def test_media_enum_and_strings_are_both_supported(self):
        for kind in (MediaType.IMAGE, "image"):
            self.assertEqual(MediaMessage("1", kind).to_dict()["mediatype"], "image")
        with self.assertRaises(ValueError):
            MediaMessage("1", "invalid")

    def test_pix_requires_all_payment_fields(self):
        complete = {"name": "Test", "key_type": "random", "key": "synthetic"}
        for missing in complete:
            kwargs = dict(complete)
            kwargs.pop(missing)
            with self.subTest(missing=missing), self.assertRaises(ValueError):
                Button("pix", "Pagar", **kwargs)
        for key_type in ("random", PixKeyType.RANDOM):
            data = Button("pix", "Pagar", name="Test", key_type=key_type, key="synthetic").to_dict()
            self.assertEqual(data["keyType"], "random")

    def test_invalid_pix_key_type_and_empty_type_field_are_rejected(self):
        with self.assertRaises(ValueError):
            Button("pix", "Pagar", name="Test", key_type="invalid", key="synthetic")
        with self.assertRaises(ValueError):
            Button("reply", "Ver", id="")

    def test_button_message_limits(self):
        pix = Button("pix", "Pagar", name="Test", key_type="random", key="synthetic")
        with self.assertRaises(ValueError):
            ButtonMessage("1", "Test", [pix, pix])
        with self.assertRaises(ValueError):
            ButtonMessage("1", "Test", [Button("reply", "Ver", id=str(i)) for i in range(4)])
        self.assertEqual(len(ButtonMessage("1", "Test", [pix, Button("reply", "Ver", id="1")]).to_dict()["buttons"]), 2)

    def test_carousel_rejects_pix_and_accepts_copy_without_global_thumbnail(self):
        with self.assertRaises(ValueError):
            CarouselCard("Test", "https://audit.invalid/a.png", [
                Button("pix", "Pagar", name="Test", key_type="random", key="synthetic")])
        model = CarouselMessage("1", "Test", [CarouselCard("Test", "https://audit.invalid/a.png",
            [Button("copy", "Copiar", copy_code="synthetic")])])
        self.assertEqual(model.to_dict()["cards"][0]["buttons"][0]["type"], "copy")

    def test_status_requires_content_and_valid_type_and_font(self):
        with self.assertRaises(ValueError):
            StatusMessage("image", status_jid_list=["1"]).to_dict()
        with self.assertRaises(ValueError):
            StatusMessage("invalid", "Test", status_jid_list=["1"])
        for font in (0, 6, "1", True, 1.5):
            with self.subTest(font=font), self.assertRaises(ValueError):
                StatusMessage("text", "Test", all_contacts=True, background_color="#000", font=font)
        data = StatusMessage(StatusType.TEXT, "Test", all_contacts=True,
            background_color="#000", font=FontType.SERIF).to_dict()
        self.assertEqual(data["font"], 1)
        self.assertNotIn("number", data)

    def test_status_invalid_or_duplicate_audience_is_rejected(self):
        for audience in (["abc"], [""], ["@s.whatsapp.net"], ["1@"], ["1@a@b"], "5511", ["1", "1@s.whatsapp.net"]):
            with self.subTest(audience=audience), self.assertRaises(ValueError):
                StatusMessage("image", "Test", status_jid_list=audience)
        data = StatusMessage("image", "Test", status_jid_list=["+55 (11) 99999-9999", "123@g.us", "123@lid"]).to_dict()
        self.assertEqual(data["statusJidList"], ["5511999999999@s.whatsapp.net", "123@g.us", "123@lid"])


class TransportErrorTests(unittest.TestCase):
    def test_http_errors_preserve_metadata_without_changing_types(self):
        for status, kind in ((401, EvolutionAuthenticationError), (404, EvolutionNotFoundError), (429, EvolutionAPIError)):
            error = urllib.error.HTTPError("https://audit.invalid/test", status, "Synthetic",
                {"Retry-After": "10"}, io.BytesIO(b'{"response":{"message":["synthetic"]}}'))
            with self.subTest(status=status), patch("urllib.request.urlopen", side_effect=error) as opener:
                with self.assertRaises(kind) as caught:
                    HttpClient("https://audit.invalid", "synthetic").post("test", {"synthetic": True})
                exc = caught.exception
                self.assertEqual(exc.status, status)
                self.assertEqual(exc.corpo, {"response": {"message": ["synthetic"]}})
                self.assertEqual(exc.headers["Retry-After"], "10")
                self.assertEqual(exc.method, "POST")
                self.assertEqual(exc.url, "https://audit.invalid/test")
                opener.assert_called_once()
                if isinstance(exc, EvolutionAPIError):
                    self.assertEqual(exc.detalhes(), ["synthetic"])

    def test_network_errors_have_unknown_outcome_and_no_retry(self):
        errors = [TimeoutError(), ConnectionResetError(), http.client.RemoteDisconnected(),
                  http.client.IncompleteRead(b"{", 100), urllib.error.URLError("synthetic")]
        for error in errors:
            with self.subTest(kind=type(error).__name__), patch("urllib.request.urlopen", side_effect=error) as opener:
                with self.assertRaises(EvolutionConnectionError) as caught:
                    HttpClient("https://audit.invalid", "synthetic").post("test", {"synthetic": True})
                self.assertTrue(caught.exception.outcome_unknown)
                self.assertEqual(caught.exception.method, "POST")
                self.assertIs(caught.exception.__cause__, error)
                opener.assert_called_once()

    def test_truncation_while_reading_success_is_normalized(self):
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.side_effect = http.client.IncompleteRead(b"{", 100)
        with patch("urllib.request.urlopen", return_value=response), self.assertRaises(EvolutionConnectionError):
            HttpClient("https://audit.invalid", "synthetic").get("test")

    def test_truncated_http_error_keeps_status_and_unknown_outcome(self):
        stream = Mock()
        stream.read.side_effect = http.client.IncompleteRead(b"{", 100)
        error = urllib.error.HTTPError("https://audit.invalid/test", 500, "Synthetic", {}, stream)
        with patch("urllib.request.urlopen", side_effect=error), self.assertRaises(EvolutionConnectionError) as caught:
            HttpClient("https://audit.invalid", "synthetic").post("test")
        self.assertEqual(caught.exception.status, 500)
        self.assertTrue(caught.exception.outcome_unknown)

    def test_existing_response_types_are_preserved(self):
        for body, expected in ((b'{"ok":true}', {"ok": True}), (b"synthetic text", "synthetic text"), (b"", None)):
            with self.subTest(body=body), patch("urllib.request.urlopen", return_value=Response(body)):
                self.assertEqual(HttpClient("https://audit.invalid", "synthetic").get("test"), expected)


if __name__ == "__main__":
    unittest.main()
