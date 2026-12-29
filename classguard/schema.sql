CREATE TABLE IF NOT EXISTS cg_users (
    username text PRIMARY KEY CHECK (username <> 'system'),
    role text NOT NULL CHECK (role IN ('admin','teacher')),
    salt bytea NOT NULL, password_hash bytea NOT NULL
);
CREATE TABLE IF NOT EXISTS cg_sessions (
    digest bytea PRIMARY KEY,
    username text NOT NULL REFERENCES cg_users ON DELETE CASCADE,
    expires_at timestamptz NOT NULL
);
CREATE TABLE IF NOT EXISTS cg_settings (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    retention_days integer NOT NULL DEFAULT 30 CHECK (retention_days BETWEEN 1 AND 365),
    min_level text NOT NULL DEFAULT 'review' CHECK (min_level IN ('review','high')),
    key_check bytea NOT NULL
);
-- Replay protection survives evidence deletion, including across a restart.
CREATE TABLE IF NOT EXISTS cg_seen (
    event_id text PRIMARY KEY,
    forget_after timestamptz NOT NULL DEFAULT now() + interval '1 day'
);
CREATE TABLE IF NOT EXISTS cg_notes (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id text UNIQUE NOT NULL REFERENCES cg_seen,
    happened_at double precision NOT NULL,
    expires_at timestamptz NOT NULL,
    device text NOT NULL,
    level text NOT NULL CHECK (level IN ('review','high')),
    outcome text CHECK (outcome IN ('real','harmless','unsure')),
    details bytea NOT NULL, audio bytea NOT NULL
);
CREATE INDEX IF NOT EXISTS cg_notes_expiry ON cg_notes (expires_at);
-- Keep a pseudonymous actor and numeric note ID after deletion. Never log audio or text.
CREATE TABLE IF NOT EXISTS cg_audit (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    at timestamptz NOT NULL DEFAULT clock_timestamp(),
    username text NOT NULL, action text NOT NULL, note_id bigint
);
CREATE OR REPLACE FUNCTION cg_reject_audit_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Append-only audit';
END;
$$;
CREATE OR REPLACE TRIGGER cg_immutable
    BEFORE UPDATE OR DELETE OR TRUNCATE ON cg_audit
    FOR EACH STATEMENT EXECUTE FUNCTION cg_reject_audit_change();
-- Dashboard metadata is deliberately limited to non-transcript fields.
ALTER TABLE cg_notes ADD COLUMN IF NOT EXISTS category text NOT NULL DEFAULT 'Uncategorised';
ALTER TABLE cg_notes ADD COLUMN IF NOT EXISTS review_by text;
ALTER TABLE cg_notes ADD COLUMN IF NOT EXISTS reviewed_at double precision;
ALTER TABLE cg_notes ADD COLUMN IF NOT EXISTS revision integer NOT NULL DEFAULT 0;
CREATE INDEX IF NOT EXISTS cg_notes_time ON cg_notes(happened_at DESC,id DESC);

-- Schools, rooms and sensors. Every statement here is safe to run again.
CREATE TABLE IF NOT EXISTS cg_schools (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL,
    kind text NOT NULL DEFAULT 'school' CHECK (kind IN ('school','university')),
    address text NOT NULL DEFAULT '',
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','active','suspended','rejected')),
    retention_days integer NOT NULL DEFAULT 30 CHECK (retention_days BETWEEN 1 AND 365),
    min_level text NOT NULL DEFAULT 'review' CHECK (min_level IN ('review','high')),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS cg_buildings (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    school_id integer NOT NULL REFERENCES cg_schools,
    name text NOT NULL,
    UNIQUE (school_id, name)
);
CREATE TABLE IF NOT EXISTS cg_rooms (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    building_id integer NOT NULL REFERENCES cg_buildings,
    name text NOT NULL,
    floor text NOT NULL DEFAULT '',
    UNIQUE (building_id, name)
);
ALTER TABLE cg_users ADD COLUMN IF NOT EXISTS school_id integer REFERENCES cg_schools;
ALTER TABLE cg_users ADD COLUMN IF NOT EXISTS full_name text NOT NULL DEFAULT '';
ALTER TABLE cg_users ADD COLUMN IF NOT EXISTS email text;
ALTER TABLE cg_users ADD COLUMN IF NOT EXISTS status text NOT NULL DEFAULT 'active'
    CHECK (status IN ('pending','active','disabled'));
CREATE UNIQUE INDEX IF NOT EXISTS cg_users_email ON cg_users (lower(email));
-- 'admin' was renamed to 'principal'. Existing accounts are moved over.
ALTER TABLE cg_users DROP CONSTRAINT IF EXISTS cg_users_role_check;
UPDATE cg_users SET role='principal' WHERE role='admin';
ALTER TABLE cg_users ADD CONSTRAINT cg_users_role_check
    CHECK (role IN ('principal','teacher','operator'));
CREATE TABLE IF NOT EXISTS cg_teacher_rooms (
    username text NOT NULL REFERENCES cg_users ON DELETE CASCADE,
    room_id integer NOT NULL REFERENCES cg_rooms,
    PRIMARY KEY (username, room_id)
);
CREATE TABLE IF NOT EXISTS cg_invites (
    token_digest bytea PRIMARY KEY,
    school_id integer NOT NULL REFERENCES cg_schools,
    email text NOT NULL,
    role text NOT NULL DEFAULT 'teacher' CHECK (role = 'teacher'),
    expires_at timestamptz NOT NULL,
    used_at timestamptz
);
CREATE TABLE IF NOT EXISTS cg_sensor_requests (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    room_id integer NOT NULL REFERENCES cg_rooms,
    requested_by text NOT NULL REFERENCES cg_users,
    status text NOT NULL DEFAULT 'requested'
        CHECK (status IN ('requested','approved','installed','rejected')),
    decided_by text REFERENCES cg_users,
    requested_at timestamptz NOT NULL DEFAULT now(),
    decided_at timestamptz,
    installed_at timestamptz
);
CREATE TABLE IF NOT EXISTS cg_devices (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL UNIQUE,
    room_id integer REFERENCES cg_rooms,
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('active','disabled')),
    last_seen timestamptz
);
ALTER TABLE cg_notes ADD COLUMN IF NOT EXISTS school_id integer REFERENCES cg_schools;
ALTER TABLE cg_notes ADD COLUMN IF NOT EXISTS room_id integer REFERENCES cg_rooms;
CREATE INDEX IF NOT EXISTS cg_notes_school ON cg_notes (school_id, happened_at DESC);
-- No foreign key: audit entries must never depend on other rows.
ALTER TABLE cg_audit ADD COLUMN IF NOT EXISTS school_id integer;

-- Optional Telegram alerts. body holds only the alert type, room and time.
CREATE TABLE IF NOT EXISTS cg_telegram (
    username text PRIMARY KEY REFERENCES cg_users ON DELETE CASCADE,
    chat_id bigint UNIQUE NOT NULL,
    linked_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS cg_telegram_queue (
    note_id bigint NOT NULL REFERENCES cg_notes ON DELETE CASCADE,
    username text NOT NULL REFERENCES cg_telegram ON DELETE CASCADE,
    body text NOT NULL,
    state text NOT NULL DEFAULT 'waiting' CHECK (state IN ('waiting','sent','failed')),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (note_id, username)
);
-- What Telegram messages contain, for each school. 'clip' adds the recording.
ALTER TABLE cg_settings ADD COLUMN IF NOT EXISTS telegram_mode text NOT NULL DEFAULT 'text'
    CHECK (telegram_mode IN ('text','clip'));
ALTER TABLE cg_schools ADD COLUMN IF NOT EXISTS telegram_mode text NOT NULL DEFAULT 'text'
    CHECK (telegram_mode IN ('text','clip'));
-- 'clip' in the queue: the text has arrived and the recording is still to be sent.
ALTER TABLE cg_telegram_queue DROP CONSTRAINT IF EXISTS cg_telegram_queue_state_check;
ALTER TABLE cg_telegram_queue ADD CONSTRAINT cg_telegram_queue_state_check
    CHECK (state IN ('waiting','clip','sent','failed'));
-- Who said they are going to an incident. Used by the dashboard and Telegram.
ALTER TABLE cg_notes ADD COLUMN IF NOT EXISTS responder text;
ALTER TABLE cg_notes ADD COLUMN IF NOT EXISTS responded_at double precision;
-- 'reminder' tells people that nobody is responding. message_id lets a sent message be updated.
ALTER TABLE cg_telegram_queue ADD COLUMN IF NOT EXISTS kind text NOT NULL DEFAULT 'alert'
    CHECK (kind IN ('alert','reminder'));
ALTER TABLE cg_telegram_queue ADD COLUMN IF NOT EXISTS message_id bigint;
ALTER TABLE cg_telegram_queue DROP CONSTRAINT IF EXISTS cg_telegram_queue_pkey;
ALTER TABLE cg_telegram_queue ADD CONSTRAINT cg_telegram_queue_pkey PRIMARY KEY (note_id,username,kind);
