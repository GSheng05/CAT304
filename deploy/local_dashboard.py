"""Test dashboard for this computer only, with fixed passwords and temporary data.

    CLASSGUARD_WHISPER=/path/to/whisper-small python -m deploy.local_dashboard

Build the website first (npm --prefix dashboard ci, then run build), and install the
broker's packages (npm --prefix deploy ci). Alerts and accounts are deleted when it stops.

Never use these passwords on a real server. They are public and easy to guess, so this
only listens on 127.0.0.1. For the same reason, do not forward its port to a network.

It makes two-day test certificates in ~/classguard-test. A Jetson can use the ones in
~/classguard-test/edge through an SSH tunnel (ssh -R). For Telegram, save your own test
bot's token in ~/classguard-test/telegram-token.txt.
"""
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import time
from contextlib import ExitStack, closing
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from classguard.secure import Store, _derive
from deploy.demo import stop
from tests.test_secure import temporary_postgres

WEB, MQTT = 48800, 48883
FOLDER = Path.home() / "classguard-test"
ACCOUNTS = {"admin": ("principal", "admin123"), "teacher": ("teacher", "teacher123")}


def certificates():
    tls = FOLDER / "tls"
    # They last two days. Keep them until then, so a Jetson's copy stays valid.
    if tls.exists() and time.time() - (tls / "ca.crt").stat().st_mtime > 40 * 3600:
        shutil.rmtree(tls)
    if not tls.exists():
        subprocess.run(["sh", "deploy/certs.sh", str(tls)], check=True)
    edge = FOLDER / "edge"
    edge.mkdir(mode=0o700, exist_ok=True)
    for name in ("ca.crt", "edge.crt", "edge.key"):
        shutil.copy(tls / name, edge / name)
    return tls


def telegram_token():
    path = FOLDER / "telegram-token.txt"
    words = path.read_text(encoding="utf-8-sig", errors="ignore").split() if path.exists() else []
    return next((w for w in words if re.fullmatch(r"\d+:[A-Za-z0-9_-]{30,}", w)), None)


def main():
    FOLDER.mkdir(mode=0o700, exist_ok=True)
    tls = certificates()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    with ExitStack() as stack:
        root = Path(stack.enter_context(TemporaryDirectory()))
        dsn = stack.enter_context(temporary_postgres())
        key = root / "evidence.key"
        key.write_bytes(secrets.token_bytes(32))
        key.chmod(0o600)
        with closing(Store(dsn, key)) as store:
            for name, (role, password) in ACCOUNTS.items():
                # ClassGuard requires 12 characters, so set the short test password directly.
                store.create_user(name, secrets.token_urlsafe(24), role)
                salt = os.urandom(16)
                with store._tx() as db:
                    db.execute("UPDATE cg_users SET salt=%s, password_hash=%s WHERE username=%s",
                               (salt, _derive(password, salt), name))
        url = f"http://127.0.0.1:{WEB}"
        env = dict(os.environ, CG_TLS=str(tls), CG_PORT=str(MQTT), CG_HOST="127.0.0.1")
        web = dict(env, CG_ORIGIN=url, CG_BIND="127.0.0.1", CG_DSN=dsn, CG_KEY=str(key))
        token = telegram_token()
        if token:
            private = root / "telegram.token"
            private.write_text(token)
            private.chmod(0o600)
            web["CG_TELEGRAM_TOKEN_FILE"] = str(private)
        for command, settings in ((["node", "deploy/broker.mjs"], env),
                                  ([sys.executable, "-m", "classguard.verification_server", "--verifier", "local"], web)):
            process = subprocess.Popen(command, env=settings)
            stack.callback(stop, process)
        for _ in range(240):
            if process.poll() is not None:
                raise SystemExit("The server stopped while starting")
            try:
                if httpx.get(url + "/api/me", trust_env=False).status_code == 401:
                    break
            except httpx.TransportError:
                time.sleep(.5)
        print("Telegram alerts:", "on" if token else "off")
        for name, (role, password) in ACCOUNTS.items():
            print(f"Sign in as {name} ({role}), password {password}")
        print("DASHBOARD READY", url, flush=True)
        process.wait()


if __name__ == "__main__":
    main()
