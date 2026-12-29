-- Run as cg_owner on an existing installation: back up first and stop the service.
-- psql -d classguard -f deploy/schools-migration.sql   then telegram-migration.sql and grants.sql.
\set ON_ERROR_STOP on
BEGIN;
-- The audit log refuses UPDATE, so old rows get school 1 as the column is added.
ALTER TABLE cg_audit ADD COLUMN IF NOT EXISTS school_id integer DEFAULT 1;
ALTER TABLE cg_audit ALTER COLUMN school_id DROP DEFAULT;
\ir ../classguard/schema.sql

-- Never backfill new null-scope records or regrant rooms after initial setup.
DO $migration$
BEGIN
IF NOT EXISTS (SELECT FROM cg_schools) THEN
DELETE FROM cg_sessions;
INSERT INTO cg_schools(id,name,status,retention_days,min_level) OVERRIDING SYSTEM VALUE
    SELECT 1,'Default School','active',retention_days,min_level FROM cg_settings
    WHERE NOT EXISTS (SELECT FROM cg_schools);
PERFORM setval(pg_get_serial_sequence('cg_schools','id'), max(id)) FROM cg_schools;
INSERT INTO cg_buildings(school_id,name) VALUES (1,'Main Building') ON CONFLICT DO NOTHING;
INSERT INTO cg_rooms(building_id,name)
    SELECT id,'Room 1' FROM cg_buildings WHERE school_id=1 AND name='Main Building'
    ON CONFLICT DO NOTHING;
INSERT INTO cg_devices(name,room_id)
    SELECT 'room1',r.id FROM cg_rooms r JOIN cg_buildings b ON b.id=r.building_id
    WHERE b.school_id=1 AND b.name='Main Building' AND r.name='Room 1'
    ON CONFLICT DO NOTHING;
UPDATE cg_users SET school_id=1 WHERE school_id IS NULL AND role <> 'operator';
-- Existing teachers keep seeing room1. Skipped once any room has been assigned.
INSERT INTO cg_teacher_rooms(username,room_id)
    SELECT u.username,d.room_id FROM cg_users u JOIN cg_devices d ON d.name='room1'
    WHERE u.role='teacher' AND u.school_id=1 AND d.room_id IS NOT NULL
    AND NOT EXISTS (SELECT FROM cg_teacher_rooms);
UPDATE cg_notes n SET school_id=1, room_id=d.room_id
    FROM cg_devices d WHERE d.name=n.device AND n.school_id IS NULL;
END IF;
END
$migration$;
COMMIT;
