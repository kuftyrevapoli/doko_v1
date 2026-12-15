CREATE TABLE IF NOT EXISTS doko_workspaces (
 owner_id TEXT PRIMARY KEY,
 revision INTEGER NOT NULL,
 state TEXT NOT NULL,
 updated_at TEXT NOT NULL
);
