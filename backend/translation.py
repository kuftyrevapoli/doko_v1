"""Optional external translation integration. No provider or credentials are bundled."""
import json
import re
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import URLError
from .storage import dumps, MAX


class ApiError(Exception):
    def __init__(self, status, message, **extra):
        self.status = status
        self.payload = {"error": message, **extra}
        super().__init__(message)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def markers(source):
    return re.findall(r"\{\{[\s\S]*?\}\}", source)


class Translation:
    def __init__(self, endpoint="", token=""):
        self.endpoint, self.token = endpoint, token
        try:
            url = urlsplit(endpoint)
            self.configured = bool(url.scheme == "https" and url.hostname and
                not url.username and not url.password and not url.fragment and token)
            _ = url.port
        except ValueError:
            self.configured = False

    def request(self, message):
        req = Request(self.endpoint, method="POST",
                      data=dumps(message).encode("utf-8"),
                      headers={"Content-Type": "application/json",
                               "Authorization": "Bearer " + self.token})
        try:
            with build_opener(NoRedirect()).open(req, timeout=30) as response:
                raw = response.read(MAX + 1)
            if len(raw) > MAX:
                raise ValueError("Translation response too large")
            return json.loads(raw)
        except (URLError, OSError, ValueError, UnicodeError):
            raise ApiError(502, "Сервис перевода недоступен или вернул некорректный ответ") from None

    def translate(self, payload):
        if not self.configured:
            raise ApiError(503, "Сервис перевода не настроен")
        source = payload.get("source")
        origin, target = payload.get("from"), payload.get("target")
        if (not isinstance(source, str) or not source.strip() or len(source) > 100000
                or origin not in ("ru", "en", "uz") or target not in ("ru", "en", "uz")):
            raise ApiError(400, "Неверные параметры перевода")
        original = markers(source)
        data = self.request({"source":source, "sourceLanguage":origin, "targetLanguage":target,
                             "markers": original, "preserveMarkers": True,
                             "style": "legal", "preserveStructure": True})
        text = data.get("text") if isinstance(data, dict) else None
        if not isinstance(text, str) or not text.strip() or len(text) > 200000:
            raise ApiError(502, "Сервис вернул некорректный перевод")
        if markers(text) != original:
            raise ApiError(422, "Перевод не сохранил переменные и условия")
        return {"text": text}
