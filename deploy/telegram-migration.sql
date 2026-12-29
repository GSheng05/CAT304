-- Run as cg_owner on an existing installation before upgrading the server,
-- after schools-migration.sql. Safe to run again.
\set ON_ERROR_STOP on
BEGIN;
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
GRANT UPDATE(responder,responded_at) ON cg_notes TO cg_service;
GRANT UPDATE(telegram_mode) ON cg_settings, cg_schools TO cg_service;
GRANT SELECT, INSERT, UPDATE, DELETE ON cg_telegram, cg_telegram_queue TO cg_service;
COMMIT;
