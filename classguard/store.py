"""Encrypted storage for flagged moments only (SQLite, no server needed).

Text and audio are encrypted with AES-256-GCM. The key is created in the data
folder on first run; anyone with that folder can read the recordings.
"""
import json
import os
from pathlib import Path
import sqlite3
from threading import Lock
import time

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

OUTCOMES = ("real", "harmless", "unsure")


class Store:
    def __init__(self, folder, retention_days=30):
        self.folder, self.retention = Path(folder), retention_days * 86400
        (self.folder / "clips").mkdir(parents=True, exist_ok=True)
        key_file = self.folder / "secret.key"
        if not key_file.exists():
            if (self.folder / "classguard.db").exists():
                raise RuntimeError(f"{key_file} is missing, so saved notes cannot be read")
            with open(os.open(key_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as stream:
                stream.write(AESGCM.generate_key(256))
        self.cipher = AESGCM(key_file.read_bytes())
        self.lock = Lock()
        self.db = sqlite3.connect(self.folder / "classguard.db", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        with self.lock, self.db:
            self.db.execute("PRAGMA secure_delete = ON")
            self.db.execute("""CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT, happened_at REAL NOT NULL, device TEXT NOT NULL,
                level TEXT NOT NULL, details BLOB NOT NULL, outcome TEXT, settings TEXT NOT NULL)""")
            self.db.execute("""CREATE TABLE IF NOT EXISTS access_log (
                at REAL NOT NULL, action TEXT NOT NULL, note_id INTEGER NOT NULL)""")

    def _seal(self, data, purpose):
        nonce = os.urandom(12)
        return nonce + self.cipher.encrypt(nonce, data, purpose)

    def _open(self, data, purpose):
        return self.cipher.decrypt(data[:12], data[12:], purpose)

    def _clip(self, note_id):
        return self.folder / "clips" / f"{int(note_id)}.cga"

    def _log(self, action, note_id):
        self.db.execute("INSERT INTO access_log VALUES (?, ?, ?)", (time.time(), action, note_id))

    def add(self, note, happened_at, device, wav, settings):
        details = {key: value for key, value in note.items() if key != "level"}
        with self.lock, self.db:
            note_id = self.db.execute(
                "INSERT INTO notes (happened_at, device, level, details, settings) VALUES (?, ?, ?, ?, ?)",
                (happened_at, device, note["level"], self._seal(json.dumps(details).encode(), b"note"),
                 json.dumps(settings))).lastrowid
            self._clip(note_id).write_bytes(self._seal(wav, b"clip%d" % note_id))
        return self.get(note_id)

    def _public(self, row):
        return {"id": row["id"], "happened_at": row["happened_at"], "device": row["device"],
                "level": row["level"], "outcome": row["outcome"], **json.loads(self._open(row["details"], b"note"))}

    def get(self, note_id):
        with self.lock:
            row = self.db.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        if row is None:
            raise KeyError(note_id)
        return self._public(row)

    def recent(self, limit=100):
        with self.lock:
            rows = self.db.execute("SELECT * FROM notes WHERE happened_at >= ? ORDER BY happened_at DESC, id DESC LIMIT ?",
                                   (time.time() - self.retention, limit)).fetchall()
        return [self._public(row) for row in rows]

    def audio(self, note_id):
        with self.lock, self.db:
            if self.db.execute("SELECT 1 FROM notes WHERE id = ?", (note_id,)).fetchone() is None:
                raise KeyError(note_id)
            self._log("played", note_id)
            return self._open(self._clip(note_id).read_bytes(), b"clip%d" % note_id)

    def review(self, note_id, outcome):
        if outcome not in OUTCOMES:
            raise ValueError(outcome)
        with self.lock, self.db:
            if not self.db.execute("UPDATE notes SET outcome = ? WHERE id = ?", (outcome, note_id)).rowcount:
                raise KeyError(note_id)
            self._log("reviewed as " + outcome, note_id)
        return self.get(note_id)

    def delete(self, note_id, action="deleted"):
        with self.lock, self.db:
            self._clip(note_id).unlink(missing_ok=True)
            if not self.db.execute("DELETE FROM notes WHERE id = ?", (note_id,)).rowcount:
                raise KeyError(note_id)
            self._log(action, note_id)

    def purge(self):
        with self.lock:
            rows = self.db.execute("SELECT id FROM notes WHERE happened_at < ?",
                                   (time.time() - self.retention,)).fetchall()
        for row in rows:
            self.delete(row["id"], "expired")
        return len(rows)

    def close(self):
        with self.lock:
            self.db.close()
