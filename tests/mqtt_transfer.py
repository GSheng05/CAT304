"""Local mTLS integration. Run python -m tests.mqtt_transfer after npm ci in deploy."""
import os
import queue
import secrets
import socket
import subprocess
import tempfile
import time
import threading
from contextlib import ExitStack, closing, contextmanager
from pathlib import Path
from unittest.mock import patch

from classguard.secure import Store
from classguard.server import Feed
from classguard.verification_server import Processor
from classguard.verify import make_verifier
from classguard.wire import HOP, Link
from tests.test_schools import make_school
from tests.test_secure import temporary_postgres


@contextmanager
def broker():
    with subprocess.Popen(["node", "deploy/broker.mjs"]) as process:
        try:
            yield
        finally:
            process.terminate()


def run():
    with ExitStack() as stack:
        work = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        tls = work / "tls"
        subprocess.run(["sh", "deploy/certs.sh", tls], check=True)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        stack.enter_context(patch.dict(os.environ, CG_HOST="127.0.0.1", CG_TLS=str(tls), CG_PORT=str(port)))
        key = work / "key"
        key.write_bytes(secrets.token_bytes(32))
        key.chmod(0o600)
        db = stack.enter_context(closing(Store(stack.enter_context(temporary_postgres()), key)))
        school, _ = make_school(db, "Fixture", "room1", secrets.token_urlsafe(20))
        processor = Processor(db, Feed(), make_verifier("acoustic"), "acoustic")
        received = queue.Queue()
        server = stack.enter_context(closing(Link("server", processor.receive)))
        edge = stack.enter_context(closing(Link("edge", lambda h, _: received.put(h))))
        worker = threading.Thread(target=processor.run, args=(server,))
        worker.start()
        stack.callback(worker.join)
        stack.callback(processor.stopped.set)
        event, pcm = secrets.token_hex(16), bytes(2 * HOP)
        with broker():
            assert edge.ready.wait(12) and server.ready.wait(12)
            at = time.time()
            assert edge.send("candidate", event, at, pcm, context_blocks=1,
                             sounds={"Screaming": .95}, speech=0, db=-12, screen_ms=8)
            assert received.get(timeout=5)["kind"] == "request"
        deadline = time.monotonic() + 5
        while (edge.ready.is_set() or server.ready.is_set()) and time.monotonic() < deadline:
            time.sleep(.02)
        assert not edge.ready.is_set() and not server.ready.is_set()
        with broker():
            assert edge.ready.wait(12) and server.ready.wait(12)
            for _ in range(2):
                assert edge.send("evidence", event, at, pcm)
                assert received.get(timeout=5)["kind"] == "done"
            ids = db.recent_ids(school)
            assert len(ids) == 2 and processor.status["checked"] == 1
            with db._tx() as tx:
                assert tx.execute("SELECT id FROM cg_notes WHERE event_id=%s", (event,)).fetchone()["id"] == ids[0]
            assert db.audio(ids[0], "room1", school).startswith(b"RIFF")
            print("PASS: broker restart between candidate and evidence, duplicate retry, scoped WAV")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    run()
