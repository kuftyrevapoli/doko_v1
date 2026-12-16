"""Optional ADFS login for a loopback pilot. IDM requests stay in the corporate portal."""
import base64
import hashlib
from html import escape
from http.cookies import SimpleCookie, CookieError
import json
import secrets
from threading import Lock
import time
from urllib.parse import urlencode, urlsplit, parse_qs
from urllib.request import Request, build_opener, HTTPRedirectHandler

KEYS = ("DOKO_AUTH_MODE", "DOKO_ADFS_BASE", "DOKO_ADFS_ISSUER", "DOKO_ADFS_CLIENT_ID",
        "DOKO_ADFS_CLIENT_SECRET", "DOKO_ADFS_CLAIM", "DOKO_ADFS_ENTITLEMENT", "DOKO_IDM_URL")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def read_json(url, data=None):
    request = Request(url, data=urlencode(data).encode() if data else None,
                      headers={"Accept": "application/json"})
    with build_opener(NoRedirect()).open(request, timeout=10) as response:
        return json.loads(response.read(512 * 1024))


def https(value):
    parsed = urlsplit(value)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
            or any(c.isspace() or c == "\\" for c in value)):
        raise ValueError("Expected an HTTPS URL in ADFS/IDM settings")
    return value


def cookie(handler, key):
    jar = SimpleCookie()
    try:
        jar.load(handler.headers.get("Cookie", ""))
    except CookieError:
        return ""
    return jar[key].value if key in jar else ""


def token():
    return secrets.token_urlsafe(32)


class Access:
    def __init__(self, cfg, origin):
        self.active = cfg.get("DOKO_AUTH_MODE", "local").lower()
        if self.active not in ("adfs", "local"):
            raise ValueError("DOKO_AUTH_MODE must be adfs or local")
        self.enabled = self.active == "adfs"
        if not self.enabled:
            if any(cfg.get(k) for k in KEYS[1:]) and "DOKO_AUTH_MODE" not in cfg:
                raise ValueError("Set DOKO_AUTH_MODE explicitly")
            return
        for k in KEYS[1:]:
            if k != "DOKO_ADFS_CLIENT_SECRET" and not cfg.get(k, "").strip():
                raise ValueError("Missing setting " + k)
        self.idm = https(cfg["DOKO_IDM_URL"])
        base = https(cfg["DOKO_ADFS_BASE"]).rstrip("/")
        if urlsplit(base).query or urlsplit(base).fragment:
            raise ValueError("Invalid ADFS base")
        import jwt
        self.jwt = jwt
        self.client, self.issuer = cfg["DOKO_ADFS_CLIENT_ID"], cfg["DOKO_ADFS_ISSUER"]
        self.secret = cfg.get("DOKO_ADFS_CLIENT_SECRET")
        self.claim, self.entitlement = cfg["DOKO_ADFS_CLAIM"], cfg["DOKO_ADFS_ENTITLEMENT"]
        self.callback = origin + "/auth/callback"
        self.base = base
        self.pending, self.sessions, self.lock = {}, {}, Lock()

    def begin(self):
        state, nonce, verifier, binding = token(), token(), token(), token()
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        with self.lock:
            self.prune()
            if len(self.pending) >= 128:
                raise ValueError("Too many pending requests")
            self.pending[state] = (time.time()+300, binding, nonce, verifier)
        params = dict(client_id=self.client, response_type="code", redirect_uri=self.callback,
                      scope="openid", state=state, nonce=nonce, code_challenge_method="S256",
                      code_challenge=challenge, response_mode="query")
        return self.base+"/oauth2/authorize/?"+urlencode(params), binding

    def prune(self):
        for collection in (self.pending, self.sessions):
            for key in list(collection):
                if collection[key][0] <= time.time():
                    del collection[key]

    def finish(self, query, binding):
        params = parse_qs(query, max_num_fields=24)
        if "error" in params or any(len(params.get(k, [])) != 1 for k in ("state", "code")):
            raise ValueError("Invalid callback")
        with self.lock:
            self.prune()
            entry = self.pending.pop(params["state"][0], None)
        if not entry or not secrets.compare_digest(entry[1], binding):
            raise ValueError("Invalid state")
        body = dict(client_id=self.client, grant_type="authorization_code", code=params["code"][0],
                    redirect_uri=self.callback, code_verifier=entry[3])
        if self.secret:
            body["client_secret"] = self.secret
        raw = read_json(self.base+"/oauth2/token/",body)["id_token"]
        header = self.jwt.get_unverified_header(raw)
        if header.get("alg") != "RS256" or not header.get("kid"):
            raise ValueError("Unexpected signing method")
        keys = read_json(self.base+"/discovery/keys")["keys"]
        key = next(k for k in keys if k.get("kid")==header["kid"] and k.get("use","sig")=="sig" and k.get("kty")=="RSA")
        claims = self.jwt.decode(raw, self.jwt.PyJWK.from_dict(key,algorithm="RS256").key,
                                 algorithms=["RS256"],issuer=self.issuer,audience=self.client,
                                 options={"require":["sub","exp","iat","iss","aud","nonce"],"strict_aud":True})
        if not secrets.compare_digest(entry[2],claims["nonce"]) or not claims["sub"]:
            raise ValueError("Invalid nonce or subject")
        grants = claims.get(self.claim)
        if self.entitlement not in (grants if isinstance(grants,list) else [grants]):
            return None
        sid = token()
        owner = hashlib.sha256(json.dumps([self.issuer,claims["sub"]]).encode()).hexdigest()
        with self.lock:
            self.prune()
            self.sessions[sid] = (min(time.time()+3600, int(claims["exp"])), owner)
        return sid

    def page(self,h,status,message):
        html = ('<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                '<title>Doko</title><link rel="stylesheet" href="/style.css"><main style="max-width:480px;margin:12vh auto;padding:24px">'
                '<h1>Doko</h1><p>'+escape(message)+'</p><div class="button-row">'
                '<a class="btn primary" href="/auth/login">Войти через ADFS</a>'
                '<a class="btn" rel="noreferrer noopener" target="_blank" href="'+escape(self.idm)+'">Запросить доступ в IDM</a>'
                '</div></main></html>')
        h.reply(status,html.encode(),"text/html")

    def redirect(self,h,target,key,value,age):
        h.send_response(303)
        h.send_header("Cache-Control","no-store")
        h.send_header("Referrer-Policy","no-referrer")
        h.send_header("Location",target)
        h.send_header("Set-Cookie",f"{key}={value}; Max-Age={age}; HttpOnly; SameSite=Lax; Path=/")
        h.send_header("Content-Length","0")
        h.end_headers()

    def check(self,h,parsed):
        path = parsed.path
        sid = cookie(h,"doko_session")
        if path=="/style.css":
            return True
        if path=="/auth/login" and h.command=="GET":
            url,binding=self.begin()
            self.redirect(h,url,"doko_state",binding,300)
            return False
        if path=="/auth/callback" and h.command=="GET":
            try:
                new=self.finish(parsed.query,cookie(h,"doko_state"))
            except Exception:
                self.page(h,401,"Не удалось подтвердить вход через ADFS. Попробуйте ещё раз.")
                return False
            with self.lock:
                self.sessions.pop(sid,None)
            if new:
                self.redirect(h,"/","doko_session",new,3600)
            else:
                self.page(h,403,"Вход подтверждён, но прав на Doko нет. Запросите их в IDM и после выдачи войдите снова.")
            return False
        with self.lock:
            self.prune()
            if path=="/auth/logout" and h.command=="POST":
                self.sessions.pop(sid,None)
                self.redirect(h,"/","doko_session","",0)
                return False
            session=self.sessions.get(sid)
        if not session:
            if path in ("/","/index.html"):
                self.page(h,200,"Войдите с корпоративной учётной записью. Доступ к Doko запрашивается в IDM.")
            else:
                h.json(401,{"error":"Требуется вход через ADFS"})
            return False
        h.owner=session[1]
        if path.startswith("/api/") and (h.command not in ("GET","HEAD") or "X-Doko-Owner" in h.headers) and h.headers.get("X-Doko-Owner")!=h.owner:
            h.json(403,{"error":"Обновите страницу после смены учётной записи"})
            return False
        return True
