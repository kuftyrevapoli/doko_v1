"""Persistent, revisioned SQLite workspace; compatible with Doko 2.4.2."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

OWNER = "doko-local-user"
MAX = 2_500_000
ARRAYS = ("templates", "drafts", "clauses", "suppliers", "users", "folders", "audit", "notices")


def valid_state(state):
    return (isinstance(state, dict) and
            all(isinstance(state.get(k), list) for k in ARRAYS) and
            len(state["templates"]) <= 1000 and len(state["drafts"]) <= 5000)


def dumps(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


class WorkspaceStore:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db:
            db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))

    def connect(self):
        return sqlite3.connect(self.path, timeout=5)

    def read(self, owner=OWNER):
        with closing(self.connect()) as db:
            row = db.execute("SELECT revision, state FROM doko_workspaces WHERE owner_id=?", (owner,)).fetchone()
        return {"revision": row[0], "state": json.loads(row[1])} if row else {"revision": 0, "state": None}

    def write(self, revision, state, owner=OWNER):
        serialized = dumps(state)
        if len(serialized.encode("utf-8")) > MAX:
            raise OverflowError("Workspace too large")
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT revision FROM doko_workspaces WHERE owner_id=?", (owner,)).fetchone()
            current = row[0] if row else 0
            if current != revision:
                return False, current
            db.execute("""INSERT INTO doko_workspaces(owner_id,revision,state,updated_at)
                VALUES (?,?,?,?) ON CONFLICT(owner_id) DO UPDATE SET
                revision=excluded.revision,state=excluded.state,updated_at=excluded.updated_at""",
                (owner, current + 1, serialized, datetime.now(timezone.utc).isoformat()))
            return True, current + 1
