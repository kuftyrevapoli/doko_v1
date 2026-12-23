CREATE TABLE IF NOT EXISTS doko_workspaces (
 owner_id TEXT PRIMARY KEY,
 revision BIGINT NOT NULL CHECK (revision > 0),
 state JSONB NOT NULL CHECK (jsonb_typeof(state) = 'object'),
 updated_at TIMESTAMPTZ NOT NULL
);
