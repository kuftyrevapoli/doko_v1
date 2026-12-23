"""Loopback-only development/local server for the Doko frontend."""
import json
import logging
import psycopg
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from pathlib import Path
from .access import Access
from .approval import ApprovalError, verify as verify_approval
from .storage import OWNER, MAX, MAX_REVISION, WorkspaceStore, dumps, valid_state
from .translation import ApiError, Translation
from .engine import EngineError, missing, render

ROOT = Path(__file__).resolve().parents[1]
TYPES = {"/index.html":"text/html", "/style.css":"text/css",
         **{"/" + name + ".js": "application/javascript"
            for name in ("app", "engine", "i18n", "translation", "upgrade", "workflow")}}
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; connect-src 'self'; font-src 'self'; "
       "frame-ancestors 'self' https://chatgpt.com; object-src 'none'; base-uri 'none'")


def generate(state, payload):
    if not state:
        raise ApiError(400, "Нет данных или шаблона")
    template = next((t for t in state.get("templates", []) if isinstance(t, dict)
                     and t.get("id") == payload.get("templateId")
                     and t.get("published") and not t.get("deleted")), None)
    if not template:
        raise ApiError(404, "Опубликованный шаблон не найден")
    answers = payload.get("answers")
    if not isinstance(answers, dict):
        raise ApiError(400, "Ожидаются ответы анкеты")
    fields, body = template.get("fields"), template.get("body")
    if (not isinstance(fields, list) or not all(isinstance(f, dict)
            and isinstance(f.get("key"), str) and f["key"] for f in fields)
            or not isinstance(body, str)):
        raise ApiError(400, "Некорректный шаблон")
    try:
        absent = missing(fields, answers)
        if absent:
            raise ApiError(422, "Заполните обязательные поля", fields=[f["key"] for f in absent])
        parts = [render(body, fields, answers)]
        for lang, item in (template.get("translations") or {}).items():
            if isinstance(item, dict) and item.get("source") == body and isinstance(item.get("text"), str):
                parts.append(lang.upper() + "\n" + render(item["text"], fields, answers))
        package = [{"title": p["title"], "document": render(p["body"], fields, answers)}
                   for p in (template.get("packages") or [])]
        return {"title":template.get("title"), "version":template.get("version"),
                "document":"\n\n".join(parts), "package":package}
    except (EngineError, TypeError, ArithmeticError, RecursionError, KeyError, AttributeError):
        raise ApiError(422, "Не удалось сформировать документ: проверьте шаблон и значения") from None


class DokoServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class Handler(BaseHTTPRequestHandler):
    server_version = "Doko/2.5.9"
    sys_version = ""

    def setup(self):
        super().setup()
        self.connection.settimeout(35)

    def log_message(self, fmt, *args):
        # Do not log request paths or document content.
        pass

    def reply(self, status, body, content_type, asset=False):
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache" if asset else "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", CSP)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def json(self, status, value):
        self.reply(status, dumps(value).encode("utf-8"), "application/json")

    def allowed(self):
        return (self.headers.get_all("Host") == [self.server.authority]
                and self.headers.get_all("Origin") in (None, [self.server.origin])
                and self.headers.get("Sec-Fetch-Site", "").lower() != "cross-site")

    def payload(self):
        if not self.headers.get("Content-Type", "").lower().startswith("application/json"):
            raise ApiError(400, "Ожидается application/json")
        lengths = self.headers.get_all("Content-Length", [])
        if self.headers.get("Transfer-Encoding") or len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit():
            raise ApiError(400, "Некорректный размер запроса")
        if len(lengths[0]) > 10 or int(lengths[0]) > MAX:
            raise ApiError(413, "Превышен лимит запроса")
        length = int(lengths[0])
        try:
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError("Incomplete")
            def no_constant(_):
                raise ValueError("Invalid JSON constant")
            data = json.loads(raw.decode("utf-8"), parse_constant=no_constant)
            # Reject non-finite values and unpaired surrogates before persistence.
            dumps(data).encode("utf-8")
            if not isinstance(data, dict):
                raise ValueError("Expected object")
        except (ValueError, UnicodeError, RecursionError, OSError):
            raise ApiError(400, "Некорректный JSON") from None
        return data

    def dispatch(self):
        login_return = (self.server.access.enabled and self.command=="GET"
                        and urlsplit(self.path).path in ("/auth/callback","/","/index.html")
                        and self.headers.get_all("Host")==[self.server.authority])
        if not self.allowed() and not login_return:
            raise ApiError(403, "Доступ разрешён только с локального адреса")
        parsed = urlsplit(self.path)
        if parsed.scheme or parsed.netloc or not self.path.startswith("/"):
            raise ApiError(400, "Некорректный адрес")
        path = parsed.path
        method = self.command
        self.owner = OWNER
        if self.server.access.enabled and not self.server.access.check(self, parsed):
            return
        if not path.startswith("/api/"):
            if method not in ("GET", "HEAD"):
                raise ApiError(405, "Метод не поддерживается")
            path = "/index.html" if path == "/" else path
            if path not in TYPES:
                raise ApiError(404, "Не найдено")
            asset = self.server.public / path[1:]
            if not asset.is_file() or asset.is_symlink():
                raise ApiError(404, "Не найдено")
            content = asset.read_bytes()
            if self.server.access.enabled and path == "/index.html":
                from html import escape
                meta = '<meta name="doko-owner" content="' + self.owner + '"><meta name="doko-idm" content="' + escape(self.server.access.idm) + '">'
                content = content.replace(b"<head>",b"<head>"+meta.encode(),1)
            self.reply(200, content, TYPES[path], asset=not self.server.access.enabled)
            return
        store = self.server.store
        translation = self.server.translation
        if (path, method) == ("/api/me", "GET"):
            self.json(200, {"authenticated": True, "storage": "PostgreSQL", "id": self.owner if self.server.access.enabled else "doko-loc"})
        elif (path, method) == ("/api/workspace", "GET"):
            self.json(200, store.read(self.owner))
        elif (path, method) == ("/api/workspace", "PUT"):
            b = self.payload()
            revision, state = b.get("revision"), b.get("state")
            if type(revision) is not int or not 0 <= revision < MAX_REVISION or not valid_state(state):
                raise ApiError(400, "Неверные данные рабочего пространства")
            try:
                ok, current = store.write(revision, state, self.owner)
            except OverflowError:
                raise ApiError(413, "Превышен лимит рабочего пространства") from None
            if not ok:
                raise ApiError(409, "Данные изменились в другом сеансе", revision=current)
            self.json(200, {"revision": current})
        elif (path, method) == ("/api/approval", "POST"):
            b = self.payload()
            try:
                ok, result = store.approval(b.get("revision"), b, self.owner)
            except OverflowError:
                raise ApiError(413, "Превышен лимит рабочего пространства") from None
            if not ok:
                raise ApiError(409, "Данные изменились в другом сеансе", revision=result["revision"])
            self.json(200, result)
        elif (path, method) == ("/api/approval/verify", "POST"):
            b = self.payload()
            state = store.read(self.owner)["state"] or {}
            drafts = [d for d in state.get("drafts", []) if isinstance(d, dict) and d.get("id") == b.get("draftId")]
            if len(drafts) != 1 or not drafts[0].get("approval"):
                raise ApiError(404, "Согласованная редакция не найдена")
            self.json(200, {"valid": verify_approval(drafts[0]), "checksum": drafts[0]["approval"].get("checksum")})
        elif (path, method) == ("/api/generate", "POST"):
            self.json(200, generate(store.read(self.owner)["state"], self.payload()))
        elif (path, method) == ("/api/translation/status", "GET"):
            self.json(200, {"configured": translation.configured})
        elif (path, method) == ("/api/translate", "POST"):
            if not translation.configured:
                raise ApiError(503, "Сервис перевода не настроен")
            self.json(200, translation.translate(self.payload()))
        else:
            raise ApiError(404, "Неизвестная операция")

    def handle_request(self):
        try:
            try:
                self.dispatch()
            except ApiError as e:
                self.json(e.status, e.payload)
            except ApprovalError as e:
                self.json(e.status, {"error": str(e)})
            except (psycopg.OperationalError, psycopg.InterfaceError, psycopg.errors.QueryCanceled, psycopg.errors.LockNotAvailable):
                logging.error("Doko PostgreSQL unavailable")
                self.json(503, {"error": "Хранилище временно недоступно; повторите попытку позже"})
            except (psycopg.DataError, psycopg.IntegrityError):
                self.json(400, {"error": "Данные не поддерживаются хранилищем"})
            except (psycopg.Error, OSError, ValueError, RecursionError):
                logging.error("Doko server or storage error")
                self.json(500, {"error": "Ошибка серверного хранилища"})
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass

    do_GET = do_HEAD = do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = handle_request


def create_server(port=4173, database_url=None, config=None):
    config = config or {}
    store = WorkspaceStore(database_url or config.get("DOKO_DATABASE_URL"))
    server = DokoServer(("127.0.0.1", port), Handler)
    server.authority = f"127.0.0.1:{server.server_address[1]}"
    server.origin = "http://" + server.authority
    try:
        server.access = Access(config, server.origin)
    except Exception:
        server.server_close()
        raise
    server.public = ROOT / "public"
    server.store = store
    server.translation = Translation(config.get("DOKO_TRANSLATION_URL", ""), config.get("DOKO_TRANSLATION_TOKEN", ""))
    return server

