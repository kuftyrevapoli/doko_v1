"""Isolate each integration test in a disposable PostgreSQL schema."""
import os
import uuid

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

TEST_DSN = os.environ.get("DOKO_TEST_DATABASE_URL")


def temporary_dsn(test):
    # Never fall back to the application's database URL.
    if not TEST_DSN:
        test.skipTest("Set DOKO_TEST_DATABASE_URL to a dedicated test database")
    schema = "doko_test_" + uuid.uuid4().hex
    identifier = sql.Identifier(schema)
    with psycopg.connect(TEST_DSN, connect_timeout=5) as db:
        db.execute(sql.SQL("CREATE SCHEMA {}").format(identifier))

    def cleanup():
        with psycopg.connect(TEST_DSN, connect_timeout=5) as db:
            db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(identifier))

    test.addCleanup(cleanup)
    return make_conninfo(TEST_DSN, options=f"-c search_path={schema}")
