"""Upgrading an old database, and the service role's limits."""
from pathlib import Path

import psycopg
import pytest

from tests.test_secure import temporary_postgres

ROOT = Path(__file__).parents[1]
SCHEMA = (ROOT / "classguard/schema.sql").read_text(encoding="utf8")


def test_upgrade_keeps_data_and_limits_service():
    old = SCHEMA.split("-- Schools, rooms and sensors.")[0]
    script = (ROOT / "deploy/schools-migration.sql").read_text(encoding="utf8")
    script = script.replace("\\set ON_ERROR_STOP on", "").replace("\\ir ../classguard/schema.sql", SCHEMA)
    with temporary_postgres() as dsn, psycopg.connect(dsn, autocommit=True) as db:
        db.execute(old)
        db.execute("INSERT INTO cg_settings(key_check,retention_days) VALUES ('x',14)")
        db.execute("INSERT INTO cg_users VALUES ('boss','admin','s','h')")
        db.execute("INSERT INTO cg_seen(event_id) VALUES ('e1')")
        db.execute("""INSERT INTO cg_notes(event_id,happened_at,expires_at,device,level,details,audio)
                      VALUES ('e1',0,now()+interval '1 day','room1','high','d','a')""")
        db.execute("INSERT INTO cg_audit(username,action) VALUES ('boss','login')")
        db.execute(script)
        db.execute(script)  # running it twice must be harmless

        one = lambda sql: db.execute(sql).fetchone()
        assert one("SELECT count(*), min(retention_days) FROM cg_schools") == (1, 14)
        assert one("SELECT school_id, role FROM cg_users") == (1, "principal")
        assert one("SELECT school_id, room_id IS NOT NULL FROM cg_notes") == (1, True)
        assert one("SELECT school_id FROM cg_audit") == (1,)

        db.execute("CREATE ROLE cg_service")
        db.execute((ROOT / "deploy/grants.sql").read_text(encoding="utf8"))
        db.execute("SET ROLE cg_service")
        db.execute("UPDATE cg_schools SET status='suspended'")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute("UPDATE cg_users SET role='operator'")
