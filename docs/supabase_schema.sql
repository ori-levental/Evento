-- Evento Shared Cloud Database Schema for Supabase (PostgreSQL)
-- Paste and run once in Supabase Dashboard -> SQL Editor.

CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    password_salt TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS password_reset_codes (
    email TEXT PRIMARY KEY,
    code_hash TEXT NOT NULL,
    code_salt TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS user_sessions (
    session_token TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE INDEX IF NOT EXISTS idx_user_sessions_user ON user_sessions (user_id);

CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    organizer_id TEXT NOT NULL,
    name TEXT NOT NULL,
    event_type TEXT NOT NULL,
    event_date TEXT NOT NULL,
    expected_attendees INTEGER NOT NULL,
    public_rsvp_token TEXT NOT NULL DEFAULT '',
    public_rsvp_max_guests INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
ALTER TABLE events ADD COLUMN IF NOT EXISTS public_rsvp_token TEXT NOT NULL DEFAULT '';
ALTER TABLE events ADD COLUMN IF NOT EXISTS public_rsvp_max_guests INTEGER;
CREATE INDEX IF NOT EXISTS idx_events_organizer ON events (organizer_id);
CREATE INDEX IF NOT EXISTS idx_events_public_token ON events (public_rsvp_token);

CREATE TABLE IF NOT EXISTS event_collaborators (
    collaboration_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    owner_organizer_id TEXT NOT NULL,
    collaborator_email TEXT NOT NULL,
    role TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(event_id, collaborator_email)
);
CREATE INDEX IF NOT EXISTS idx_collab_event ON event_collaborators (event_id);
CREATE INDEX IF NOT EXISTS idx_collab_email ON event_collaborators (collaborator_email);

CREATE TABLE IF NOT EXISTS vendors (
    vendor_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    created_by TEXT NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    phone TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    quoted_price DOUBLE PRECISION NOT NULL DEFAULT 0,
    deposit DOUBLE PRECISION NOT NULL DEFAULT 0,
    payment_status TEXT NOT NULL DEFAULT 'not_paid',
    is_selected BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
ALTER TABLE vendors ADD COLUMN IF NOT EXISTS is_selected BOOLEAN NOT NULL DEFAULT FALSE;
CREATE INDEX IF NOT EXISTS idx_vendors_event ON vendors (event_id, category);

CREATE TABLE IF NOT EXISTS ai_messages (
    message_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'context_engine',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ai_messages_event_time ON ai_messages (event_id, created_at);

CREATE TABLE IF NOT EXISTS guests (
    guest_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    created_by TEXT NOT NULL,
    name TEXT NOT NULL,
    email TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    rsvp_status TEXT NOT NULL DEFAULT 'pending',
    plus_ones INTEGER NOT NULL DEFAULT 0,
    dietary_notes TEXT NOT NULL DEFAULT '',
    rsvp_token TEXT NOT NULL UNIQUE,
    max_guests INTEGER,
    attending_count INTEGER NOT NULL DEFAULT 0,
    declined_count INTEGER NOT NULL DEFAULT 0,
    maybe_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
ALTER TABLE guests ADD COLUMN IF NOT EXISTS max_guests INTEGER;
ALTER TABLE guests ADD COLUMN IF NOT EXISTS attending_count INTEGER NOT NULL DEFAULT 0;
ALTER TABLE guests ADD COLUMN IF NOT EXISTS declined_count INTEGER NOT NULL DEFAULT 0;
ALTER TABLE guests ADD COLUMN IF NOT EXISTS maybe_count INTEGER NOT NULL DEFAULT 0;
CREATE INDEX IF NOT EXISTS idx_guests_event ON guests (event_id);
CREATE INDEX IF NOT EXISTS idx_guests_token ON guests (rsvp_token);

CREATE TABLE IF NOT EXISTS event_tasks (
    task_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    created_by TEXT NOT NULL,
    title TEXT NOT NULL,
    due_date TEXT NOT NULL DEFAULT '',
    priority TEXT NOT NULL DEFAULT 'medium',
    status TEXT NOT NULL DEFAULT 'todo',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tasks_event ON event_tasks (event_id);

-- Enable Row Level Security (RLS) on all tables so direct anon/authenticated PostgREST access is blocked.
-- The Evento Python backend connects with service_role, which bypasses RLS safely.
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE password_reset_codes ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE events ENABLE ROW LEVEL SECURITY;
ALTER TABLE event_collaborators ENABLE ROW LEVEL SECURITY;
ALTER TABLE vendors ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE guests ENABLE ROW LEVEL SECURITY;
ALTER TABLE event_tasks ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon, authenticated;

-- Grant full access on all public tables to the backend service_role
GRANT USAGE ON SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO service_role;
