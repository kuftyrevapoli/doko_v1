"""PostgreSQL persistence with atomic, optimistic revision control."""
import json
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb
from .approval import enforce_protected, apply as apply_approval, ApprovalError

OWNER = "doko-local-user"
MAX = 2_500_000
ARRAYS = ("templates", "drafts", "clauses", "suppliers", "users", "folders", "audit", "notices")
MAX_REVISION = 2**63 - 1


def valid_state(state):
    return (isinstance(state, dict) and
            all(isinstance(state.get(k), list) for k in ARRAYS) and
            len(state["templates"]) <= 1000 and len(state["drafts"]) <= 5000)


def dumps(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def workspace_json(state):
    if not valid_state(state):
        raise ValueError("Invalid workspace")
    serialized = dumps(state)
    if len(serialized.encode("utf-8")) > MAX:
        raise OverflowError("Workspace too large")
    return Jsonb(state, dumps=dumps)


class WorkspaceStore:
    name = "PostgreSQL"

    def __init__(self, dsn):
        if not isinstance(dsn, str) or not dsn.strip():
            raise ValueError("Set DOKO_DATABASE_URL to a PostgreSQL connection string")
        self._dsn = dsn
        # Serialize schema initialization if several local servers start together.
        with self.transaction() as db:
            db.execute("SELECT pg_advisory_xact_lock(683422501)")
            db.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))

    @contextmanager
    def transaction(self):
        # A connection is never shared across HTTP threads. Context exit commits
        # on success, rolls back on exception and closes the connection.
        with psycopg.connect(self._dsn, connect_timeout=5) as db:
            db.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
            db.execute("SET LOCAL statement_timeout = '10s'")
            db.execute("SET LOCAL lock_timeout = '5s'")
            yield db

    def read(self, owner=OWNER):
        with self.transaction() as db:
            row = db.execute(
                "SELECT revision, state FROM doko_workspaces WHERE owner_id=%s", (owner,)
            ).fetchone()
            return {"revision": row[0], "state": row[1]} if row else {"revision": 0, "state": None}

    def write(self, revision, state, owner=OWNER):
        if type(revision) is not int or not 0 <= revision < MAX_REVISION:
            raise ValueError("Invalid revision")
        value = workspace_json(state)
        with self.transaction() as db:
            if revision == 0:
                enforce_protected(None, state)
                row = db.execute("""INSERT INTO doko_workspaces(owner_id,revision,state,updated_at)
                    VALUES (%s,1,%s,CURRENT_TIMESTAMP)
                    ON CONFLICT (owner_id) DO NOTHING RETURNING revision""",
                    (owner, value)).fetchone()
                if row:
                    return True, row[0]
                current = db.execute("SELECT revision FROM doko_workspaces WHERE owner_id=%s", (owner,)).fetchone()
                return False, current[0] if current else 0
            current = db.execute("SELECT revision,state FROM doko_workspaces WHERE owner_id=%s FOR UPDATE",
                                 (owner,)).fetchone()
            if not current or current[0] != revision:
                return False, current[0] if current else 0
            enforce_protected(current[1], state)
            db.execute("UPDATE doko_workspaces SET revision=revision+1,state=%s,updated_at=CURRENT_TIMESTAMP WHERE owner_id=%s",
                       (value, owner))
            return True, revision+1

    def approval(self, revision, request, owner=OWNER):
        if type(revision) is not int or not 0 < revision < MAX_REVISION:
            raise ApprovalError("Необходимо сохранить рабочее пространство", 400)
        with self.transaction() as db:
            row = db.execute("SELECT revision,state FROM doko_workspaces WHERE owner_id=%s FOR UPDATE", (owner,)).fetchone()
            if not row or row[0] != revision:
                return False, {"revision": row[0] if row else 0}
            state = apply_approval(row[1], request)
            value = workspace_json(state)
            db.execute("UPDATE doko_workspaces SET revision=revision+1,state=%s,updated_at=CURRENT_TIMESTAMP WHERE owner_id=%s",
                       (value, owner))
            return True, {"revision": revision+1, "state": state}
