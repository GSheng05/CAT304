"""Keep the dashboard's data between starts. Used by live_dashboard.py.

    keep_data.py reset   delete everything (asks first)
    keep_data.py backup  back up the running dashboard now
    keep_data.py restore [FILE]   go back to a backup, the newest by default (asks first)
"""
import hashlib, os, re, secrets, shutil, socket, subprocess as sp, sys, tempfile, time
from contextlib import contextmanager
from pathlib import Path

import pgserver

HOME = Path(os.environ.get("CG_TEST_DATA") or Path.home() / "classguard-data")
BIN = Path(pgserver.__file__).parent / "pginstall" / "bin"
# Backups and the key are in separate folders. Without the key, recordings in a backup cannot be opened.
BACKUPS = Path(os.environ.get("CG_BACKUPS") or HOME.with_name("ClassGuard-backups"))
KEYS = BACKUPS.with_name("ClassGuard-key")
KEEP = 7  # backups. Older ones are deleted, because they can hold recordings that have expired


def make(folder):
    """A new empty database that only this user can open."""
    folder.mkdir(mode=0o700)
    (folder / "password").write_text(secrets.token_hex(24)); (folder / "password").chmod(0o600)
    pgserver.initdb(["-U", "cg_test", "-A", "scram-sha-256", "--pwfile", str(folder / "password"),
                     "--encoding=UTF8", "--locale=C"], pgdata=folder / "pgdata")


@contextmanager
def running(folder):
    data = folder / "pgdata"
    # Left running when the window was closed suddenly: stop it cleanly first.
    if sp.run([BIN / "pg_ctl", "-D", data, "status"], capture_output=True).returncode == 0:
        pgserver.pg_ctl(["-m", "fast", "-w", "stop"], pgdata=data)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0)); port = probe.getsockname()[1]
    pgserver.pg_ctl(["-w", "-o", f'-h 127.0.0.1 -p {port} -k ""', "-l", str(folder / "pg.log"), "start"], pgdata=data)
    try:
        yield f"postgresql://cg_test:{(folder / 'password').read_text()}@127.0.0.1:{port}/postgres"
    finally:
        pgserver.pg_ctl(["-m", "fast", "-w", "stop"], pgdata=data)


def live():
    """Settings of the running verification server."""
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            if b"classguard.verification_server" in (proc / "cmdline").read_bytes():
                env = dict(x.split("=", 1) for x in (proc / "environ").read_bytes().decode().split("\0") if "=" in x)
                if env.get("CG_DSN") and env.get("CG_ORIGIN", "").endswith(os.environ.get("CG_TEST_PORT", ":48800")):
                    return env
        except OSError:
            pass


def counts(dsn):
    import psycopg
    with psycopg.connect(dsn) as db:
        return [db.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                for t in ("cg_notes", "cg_users", "cg_audit", "cg_telegram")]


def load(folder, dump):
    """Fill a new database from a dump and check that every alert and recording opens."""
    with running(folder) as dsn:
        sp.run([BIN / "pg_restore", "--exit-on-error", "-d", dsn, dump], check=True)
        sys.path.insert(1, os.getcwd())
        from classguard.secure import Store
        store = Store(dsn, folder / "evidence.key")
        for row in store.db.execute("SELECT id,event_id,audio,details FROM cg_notes").fetchall():
            store._open(row["audio"], b"wav:" + row["event_id"].encode())
            store._open(row["details"], b"note:" + row["event_id"].encode())
        store.close()
        return counts(dsn)


def key_name(path):
    """A short name for a key, so each backup can be matched to the key that opens it."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:8]


def backup(dsn, key, again=False):
    """Save today's backup outside Ubuntu. Returns its path, or None when today already has one."""
    name = key_name(key)
    target = BACKUPS / f"classguard-{time.strftime('%Y-%m-%d')}-{name}.dump"
    if target.exists() and not again:
        return None
    BACKUPS.mkdir(parents=True, exist_ok=True); KEYS.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(".part")
    with tempfile.TemporaryDirectory() as folder:
        dump = Path(folder) / "dump"
        sp.run([BIN / "pg_dump", "-Fc", "-f", dump, dsn], check=True)
        shutil.copyfile(dump, part)
        # Read back what was written, not the original.
        sp.run([BIN / "pg_restore", "-f", "/dev/null", part], check=True)
    os.replace(part, target)
    kept = KEYS / f"evidence-{name}.key"
    if not kept.exists():
        shutil.copyfile(key, kept)
    if key_name(kept) != name:
        raise OSError(f"{kept} is damaged. Delete it and back up again.")
    for old in dumps()[KEEP:]:
        old.unlink()
    return target


def dumps():
    """Our own backup files, newest first."""
    return sorted((p for p in BACKUPS.glob("classguard-*.dump")
                   if re.fullmatch(r"classguard-\d{4}-\d\d-\d\d-[0-9a-f]{8}\.dump", p.name)),
                  key=lambda p: (p.name[:21], p.stat().st_mtime), reverse=True)


def backup_now():
    env = live()
    if not env:
        raise SystemExit("Start the dashboard first. The backup is made while it runs.")
    try:
        target = backup(env["CG_DSN"], env["CG_KEY"], again=True)
    except (OSError, sp.SubprocessError) as exc:  # the full error would show the database password
        raise SystemExit(f"BACKUP FAILED ({type(exc).__name__}). Check the free space on drive C.")
    print(f"Backup saved: {target.name} ({target.stat().st_size / 1e6:.1f} MB)")


def restore(file=None):
    if live():
        raise SystemExit("Close the dashboard window first.")
    found = [Path(file)] if file else dumps()
    if not found or not found[0].exists():
        raise SystemExit("No backup was found.")
    dump = found[0]; name = dump.stem[-8:]
    key = next((k for k in (HOME / "evidence.key", KEYS / f"evidence-{name}.key") if k.exists() and key_name(k) == name), None)
    if not key:
        raise SystemExit(f"The key for this backup is missing: evidence-{name}.key")
    print(f"This goes back to {dump.name}. Anything newer will not be on the dashboard.")
    if input("Type RESTORE to continue: ") != "RESTORE":
        print("Nothing was changed."); return
    new = HOME.with_name(HOME.name + ".new")
    if new.exists():
        shutil.rmtree(new)  # an earlier attempt that did not finish
    make(new)
    shutil.copyfile(key, new / "evidence.key"); (new / "evidence.key").chmod(0o600)
    try:
        total = load(new, dump)
    except Exception as exc:  # damaged file, or a recording that does not open
        raise SystemExit(f"This backup could not be opened ({type(exc).__name__}). Nothing was changed.")
    if HOME.exists():
        sp.run([BIN / "pg_ctl", "-D", HOME / "pgdata", "-m", "fast", "-w", "stop"], capture_output=True)
        old = HOME.with_name(f"{HOME.name}-before-restore-{time.strftime('%Y%m%d-%H%M%S')}")
        HOME.rename(old); print("The data from before is kept in", old)
    new.rename(HOME)
    print(f"Restored {total[0]} alerts, {total[1]} accounts and {total[3]} Telegram connections. Start the dashboard.")


def reset():
    if live():
        raise SystemExit("Close the dashboard window first.")
    if not HOME.exists():
        print("There is no saved data."); return
    if input("This deletes all alerts, recordings and Telegram connections. Type RESET to continue: ") != "RESET":
        print("Nothing was deleted."); return
    sp.run([BIN / "pg_ctl", "-D", HOME / "pgdata", "-m", "fast", "-w", "stop"], capture_output=True)
    shutil.rmtree(HOME); print("Deleted. The next start will be empty.")


if __name__ == "__main__":
    {"reset": reset, "backup": backup_now, "restore": restore}[sys.argv[1]](*sys.argv[2:])
