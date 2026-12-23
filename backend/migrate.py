"""One-way, transactional import of a stopped Doko 2.x SQLite database."""
import argparse
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import psycopg

from .storage import MAX_REVISION, WorkspaceStore, workspace_json


def read_legacy(path):
    path = Path(path).resolve(strict=True)
    if not path.is_file():
        raise ValueError("Source must be an existing SQLite database file")
    # The original database is never modified or created by this tool.
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        for owner, revision, serialized, updated_at in db.execute(
                "SELECT owner_id, revision, state, updated_at FROM doko_workspaces ORDER BY owner_id"):
            if not isinstance(owner, str) or not owner or type(revision) is not int or not 1 <= revision <= MAX_REVISION:
                raise ValueError("Invalid legacy owner or revision")
            state = json.loads(serialized)
            timestamp = datetime.fromisoformat(updated_at)
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            yield owner, revision, state, timestamp


def migrate(path, store):
    inserted = unchanged = 0
    # All rows succeed together; no partial migration and no overwriting.
    with store.transaction() as db:
        for owner, revision, state, timestamp in read_legacy(path):
            value = workspace_json(state)
            row = db.execute("""INSERT INTO doko_workspaces(owner_id, revision, state, updated_at)
                VALUES (%s,%s,%s,%s) ON CONFLICT (owner_id) DO NOTHING RETURNING revision""",
                (owner, revision, value, timestamp)).fetchone()
            if row:
                inserted += 1
                continue
            # Compare through PostgreSQL JSONB equality, not Python's bool/int
            # equality; repeated migration of identical rows is a no-op.
            same = db.execute("""SELECT revision=%s AND state=%s AND updated_at=%s
                FROM doko_workspaces WHERE owner_id=%s""",
                (revision, value, timestamp, owner)).fetchone()
            if not same or not same[0]:
                raise ValueError("Target already contains a different workspace; no rows imported")
            unchanged += 1
    return inserted, unchanged


def main():
    from app import config
    parser = argparse.ArgumentParser(description="Import a legacy Doko SQLite database into PostgreSQL")
    parser.add_argument("source", type=Path, help="Path to a backup of the stopped SQLite database")
    args = parser.parse_args()
    try:
        # Reject a missing source before opening the target database.
        if not args.source.is_file():
            raise ValueError("Source database does not exist")
        result = migrate(args.source, WorkspaceStore(config().get("DOKO_DATABASE_URL")))
    except (OSError, sqlite3.Error, psycopg.Error, ValueError, OverflowError, RecursionError):
        # Errors must not leak connection strings or document data.
        print("Migration failed. Check the source, connection and target conflicts. No rows imported.")
        return 1
    print(f"Migration committed: {result[0]} imported, {result[1]} already present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
