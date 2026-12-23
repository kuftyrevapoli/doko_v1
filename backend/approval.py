"""Server-authoritative completion in the local integration simulator.

The digest detects alteration of the sealed revision; it is not an electronic
signature and does not provide protection against a privileged DB operator.
"""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import hmac
import json
from uuid import uuid4


class ApprovalError(Exception):
    def __init__(self, message, status=422):
        super().__init__(message)
        self.status = status


EDITION_KEYS = ("title", "body", "richBody", "layout", "fields", "answers",
                "packages", "translations", "sourceLanguage")
LOCKED_KEYS = EDITION_KEYS + ("id", "category", "templateId", "templateVersion",
                             "sourceDocumentId", "transfer", "transferHistory", "approval",
                             "versions", "deleted", "author", "ownerId", "access", "folder")
OUTCOMES = {"success", "failed", "unknown"}


def now():
    return datetime.now(timezone.utc).isoformat()


def text(value, label, limit=300):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ApprovalError("Укажите корректное значение: " + label)
    return value.strip()


def _edition(source):
    return {k: deepcopy(source[k]) for k in EDITION_KEYS if k in source}


def _digest(record):
    return sha256(json.dumps(record, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


def verify(draft):
    approval = draft.get("approval")
    if not isinstance(approval, dict) or not isinstance(approval.get("protected"), dict):
        return False
    record = approval["protected"]
    checksum = approval.get("checksum")
    return (isinstance(checksum, str) and hmac.compare_digest(_digest(record), checksum)
            and record.get("draftId") == draft.get("id")
            and _digest(record.get("edition")) == _digest(_edition(draft))
            and record.get("externalId") == draft.get("transfer", {}).get("externalId")
            and record.get("versionId") == draft.get("transfer", {}).get("versionId")
            and draft.get("transfer", {}).get("state") == "completed")


def enforce_protected(old_state, new_state):
    """Normal workspace writes must not create, replace or delete a seal."""
    old_drafts = [d for d in (old_state or {}).get("drafts", []) if isinstance(d, dict)]
    new_drafts = [d for d in new_state.get("drafts", []) if isinstance(d, dict)]
    approved = {d.get("id"): d for d in old_drafts if d.get("approval")}
    for d in new_drafts:
        t = d.get("transfer")
        if (d.get("approval") or isinstance(t, dict) and t.get("state") == "completed") and d.get("id") not in approved:
            raise ApprovalError("Завершение согласования выполняется только специальной операцией", 403)
    for did, old in approved.items():
        matches = [d for d in new_drafts if d.get("id") == did]
        if (len(matches) != 1 or not verify(old) or not verify(matches[0])
                or any(_digest(matches[0].get(k)) != _digest(old.get(k)) for k in LOCKED_KEYS)):
            raise ApprovalError("Согласованная редакция защищена от изменения и удаления", 423)


def _manager(state):
    role = state.get("role")
    return role in ("Эксперт", "Администратор") or any(
        isinstance(r, dict) and r.get("name") == role and r.get("base") in ("Эксперт", "Администратор")
        for r in state.get("customRoles", []))


def _actor(state):
    users = [u for u in state.get("users", []) if isinstance(u, dict) and u.get("active") and u.get("role") == state.get("role")]
    return next((u.get("name") for u in users if u.get("id") == state.get("demoUser")), None) or (users[0].get("name") if users else None) or state.get("role")


def _notify(state, draft, message, date):
    if state.get("settings", {}).get("notice"):
        recipient = draft.get("ownerId") or next((u.get("id") for u in state.get("users", []) if isinstance(u, dict) and u.get("name") == draft.get("author")), None)
        state["notices"].insert(0, {"id": str(uuid4()), "text": message, "date": date, "read": False,
             "recipientId": recipient, "recipient": draft.get("author"), "draftId": draft["id"]})


def _audit(state, draft, action, date):
    state["audit"].insert(0, {"id": str(uuid4()), "action": action, "obj": draft.get("title", ""),
                              "actor": _actor(state), "date": date})


def _history(draft, event):
    draft.setdefault("transferHistory", []).insert(0, event)


def _find(state, request):
    did = text(request.get("draftId"), "идентификатор драфта")
    matches = [d for d in state.get("drafts", []) if isinstance(d, dict) and d.get("id") == did and not d.get("deleted")]
    if len(matches) != 1:
        raise ApprovalError("Драфт не найден", 404)
    d = matches[0]
    t = d.get("transfer") or {}
    if (request.get("target") not in ("Oracle", "BPM") or request.get("target") != t.get("target")
            or not request.get("externalId") or request.get("externalId") != t.get("externalId")
            or not request.get("versionId") or request.get("versionId") != t.get("versionId")):
        raise ApprovalError("Не удалось сопоставить проект и переданную редакцию")
    return d, t


def _outcome(request):
    result = request.get("outcome")
    if result not in OUTCOMES:
        raise ApprovalError("Некорректный результат передачи")
    return result


def _send(state, d, result, date, *, reconcile=False):
    if not verify(d):
        raise ApprovalError("Целостность согласованной редакции не подтверждена")
    a = d["approval"]
    a["signingState"] = result
    a["attempts"].append({"id": str(uuid4()), "date": date, "state": result, "reconciliation": reconcile})
    if result == "success":
        a["sentAt"] = date
    _history(d, {"type": "signing", "date": date, "state": result,
          "externalId": a["protected"]["externalId"], "versionId": a["protected"]["versionId"], "target": a["protected"]["target"]})
    _audit(state, d, "Передача защищенной редакции на подписание (демо): " + result, date)
    message = {"success": "Согласование завершено. Редакция передана на подписание (демо): ",
               "failed": "Согласование завершено. Ошибка передачи на подписание: ",
               "unknown": "Согласование завершено. Результат передачи на подписание неизвестен: "}[result]
    _notify(state, d, message + d.get("title", ""), date)
    d["updated"] = date


def apply(state, request):
    """Mutate an isolated, current workspace while its DB row is locked."""
    if not _manager(state):
        raise ApprovalError("Действие доступно в демонстрационной роли эксперта или администратора", 403)
    d, t = _find(state, request)
    date = now()
    action = request.get("action")
    if action == "complete":
        if d.get("approval") or t.get("state") != "success":
            raise ApprovalError("Завершение возможно только после успешной передачи")
        number = text(request.get("number"), "номер документа", 150)
        event_id = text(request.get("eventId"), "идентификатор события")
        result = _outcome(request)
        # 2.5.8 already stored versionId and snapshot; a legacy accepted version
        # can be found in the saved history if it still exists.
        version = t.get("edition")
        if not isinstance(version, dict) or version.get("id") != t["versionId"]:
            version = next((v for v in d.get("versions", []) if isinstance(v, dict) and v.get("id") == t["versionId"]), None)
        if (not isinstance(version, dict) or not isinstance(version.get("body"), str)
                or not isinstance(t.get("snapshot"), str) or not t["snapshot"].strip()):
            raise ApprovalError("Переданная редакция недоступна. Завершение согласования заблокировано")
        edition = _edition(version)
        if not isinstance(edition.get("title"), str) or not edition["title"].strip():
            raise ApprovalError("Переданная редакция некорректна")
        record = {"draftId": d["id"], "target": t["target"], "externalId": t["externalId"],
                  "versionId": t["versionId"], "number": number, "eventId": event_id,
                  "approvedAt": date, "edition": edition, "submittedText": t["snapshot"]}
        checksum = _digest(record)
        # Preserve unsent edits as a distinct local version; the approved
        # document then displays exactly the previously submitted revision.
        current = _edition(d)
        if current != edition:
            d.setdefault("versions", []).insert(0, {"id": str(uuid4()), "date": date, "localBeforeApproval": True, **current})
        for key in EDITION_KEYS:
            if key in edition:
                d[key] = deepcopy(edition[key])
            else:
                d.pop(key, None)
        # A very old accepted version may have already fallen out of the history.
        if not any(isinstance(v, dict) and v.get("id") == t["versionId"] for v in d.get("versions", [])):
            d.setdefault("versions", []).append(deepcopy(version))
        d["transfer"] = {**t, "state": "completed"}
        d["approval"] = {"protected": record, "checksum": checksum, "signingState": "pending", "attempts": []}
        _history(d, {"type": "approval", "id": event_id, "date": date, "target": t["target"],
                     "externalId": t["externalId"], "versionId": t["versionId"], "number": number, "state": "completed"})
        _audit(state, d, "Согласование завершено (демо)", date)
        _send(state, d, result, date)
    elif action == "retry":
        if not verify(d) or d["approval"]["signingState"] != "failed":
            raise ApprovalError("Повтор доступен только после подтвержденного отказа передачи")
        _send(state, d, _outcome(request), date)
    elif action == "reconcile":
        if not verify(d) or d["approval"]["signingState"] != "unknown":
            raise ApprovalError("Нет неопределенной передачи для сверки")
        result = _outcome(request)
        if result == "unknown":
            raise ApprovalError("Укажите подтвержденный результат сверки")
        _send(state, d, result, date, reconcile=True)
    else:
        raise ApprovalError("Неизвестная операция", 400)
    return state
