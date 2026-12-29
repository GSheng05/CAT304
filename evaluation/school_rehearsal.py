"""Exercise the reviewed upstream SQL on throwaway synthetic PostgreSQL only.

Run python -m evaluation.school_rehearsal after fetching the pinned software commit.
No server DSN, key, live data or migration target is accepted from the caller.
"""
import importlib.util
import json
import os
import secrets
import subprocess
import tempfile
import time
from contextlib import closing
from pathlib import Path

import pgserver
import psycopg
from psycopg.conninfo import conninfo_to_dict

from tests.test_secure import temporary_postgres

LEGACY = "a7bd7736e32744848187a56f0d1e707cc9bae297"
BIN = Path(pgserver.__file__).parent / "pginstall" / "bin"
ROOT = Path(__file__).resolve().parents[1]


def legacy_store(folder):
    # Exercise the exact old writer and reader, including encrypted evidence.
    for name in ("secure.py", "schema.sql"):
        (folder / name).write_bytes(subprocess.check_output(
            ["git", "show", f"{LEGACY}:classguard/{name}"], cwd=ROOT
        ))
    spec = importlib.util.spec_from_file_location("classguard.legacy", folder / "secure.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Store


def snapshot(db):
    # Compare legacy fields exactly in memory. Never emit rows, hashes or keys.
    return {
        table: db.execute(f"SELECT {columns} FROM {table} ORDER BY 1").fetchall()
        for table, columns in {
            "cg_audit": "id,at,username,action,note_id",
            "cg_notes": "id,event_id,happened_at,expires_at,device,level,outcome,details,"
                        "audio,category,review_by,reviewed_at,revision",
            "cg_seen": "event_id,forget_after",
            "cg_settings": "singleton,retention_days,min_level,key_check",
            "cg_users": "username,salt,password_hash",
        }.items()
    }


def inspect_scope(db):
    checks = {
        "unmapped_notes": """SELECT count(*) FROM cg_notes n
            LEFT JOIN cg_rooms r ON r.id=n.room_id
            LEFT JOIN cg_buildings b ON b.id=r.building_id
            WHERE n.school_id IS NULL OR n.school_id IS DISTINCT FROM b.school_id""",
        "unmapped_staff": """SELECT count(*) FROM cg_users
            WHERE role <> 'operator' AND school_id IS NULL""",
        "invalid_assignments": """SELECT count(*) FROM cg_teacher_rooms t
            JOIN cg_users u USING(username) JOIN cg_rooms r ON r.id=t.room_id
            JOIN cg_buildings b ON b.id=r.building_id
            WHERE u.role <> 'teacher' OR u.school_id IS DISTINCT FROM b.school_id""",
        "legacy_sessions_remaining": "SELECT count(*) FROM cg_sessions WHERE expires_at>now()",
    }
    return {name: db.execute(sql).fetchone()[0] for name, sql in checks.items()}


def rehearse():
    with tempfile.TemporaryDirectory() as temp, temporary_postgres() as dsn:
        folder = Path(temp)
        Store = legacy_store(folder)
        key = folder / "key"
        key.write_bytes(secrets.token_bytes(32))
        key.chmod(0o600)
        with closing(Store(dsn, key)) as store:
            for role in ("admin", "teacher"):
                password = secrets.token_urlsafe(20)
                store.create_user(role, password, role)
            store.login("teacher", password, "")
            for device in ("room1", "unknown-fixture"):
                store.add(device, {"level": "high", "summary": "fixture"},
                          time.time(), device, b"synthetic")

        params = conninfo_to_dict(dsn)
        env = {"PG" + k.upper(): v for k, v in params.items() if k != "dbname"}
        env["PATH"] = os.defpath

        def run(binary, *args):
            subprocess.run([BIN / binary, *args], env=env, check=True, capture_output=True)

        dump = folder / "legacy.dump"
        with psycopg.connect(dsn, autocommit=True) as db:
            db.execute("CREATE ROLE cg_service")
            before = snapshot(db)
            roles = db.execute("SELECT username,role FROM cg_users ORDER BY 1").fetchall()
            run("pg_dump", "-Fc", "-f", dump, "postgres")
            for attempt in range(2):
                for script in ("schools-migration.sql", "telegram-migration.sql", "grants.sql"):
                    run("psql", "-X", "-v", "ON_ERROR_STOP=1", "-d", "postgres",
                        "-f", ROOT / "deploy" / script)
                if snapshot(db) != before:
                    raise RuntimeError("Legacy rows changed during migration")
                scope = inspect_scope(db)
                if attempt and scope != first:
                    raise RuntimeError("Repeated migration changed scope totals")
                if scope["legacy_sessions_remaining"] or scope["invalid_assignments"]:
                    raise RuntimeError("Unsafe migrated session or classroom scope")
                first = scope
            changed = sum(
                a != b for a, b in zip(roles, db.execute(
                    "SELECT username,role FROM cg_users ORDER BY 1"
                ).fetchall(), strict=True)
            )
            db.execute("CREATE DATABASE rollback_test")
        run("pg_restore", "--exit-on-error", "-d", "rollback_test", dump)
        restored = psycopg.conninfo.make_conninfo(dsn, dbname="rollback_test")
        with psycopg.connect(restored) as db:
            if snapshot(db) != before or roles != db.execute(
                "SELECT username,role FROM cg_users ORDER BY 1"
            ).fetchall():
                raise RuntimeError("Backup did not restore the original rows and roles")
            db.execute("DELETE FROM cg_sessions")
        with closing(Store(restored, key)) as store:
            for note_id in store.recent_ids():
                if (store.detail(note_id)["summary"] != "fixture"
                        or store.audio(note_id, "teacher") != b"synthetic"):
                    raise RuntimeError("Restored evidence mismatch")
        return {"legacy": LEGACY, "target": "working tree", "synthetic_only": True, "migration_passes": 2,
                "preserved_rows": {k: len(v) for k, v in before.items()},
                "role_changes": changed, "review_required": scope,
                "rollback_verified": True, "deployment_approved": False}


if __name__ == "__main__":
    print(json.dumps(rehearse(), indent=2))
