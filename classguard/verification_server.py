"""Run one local verification worker and one authenticated web application."""

import argparse
import getpass
import os
import queue
import threading
import time
from urllib.parse import urlsplit

import numpy as np
from psycopg.conninfo import conninfo_to_dict

from .engine import to_wav
from .listener import HOP, RATE, Moment
from .secure import Store, create_app
from .server import Feed
from .verify import make_verifier
from .wire import TTL, Link


def moment_from(h, pcm):
    return Moment(
        "room1",
        h["at"] - len(pcm) / (RATE * 2),
        h["at"],
        np.frombuffer(pcm, "<i2").astype(np.float32) / 32768,
        b"",
        h["sounds"],
        h["speech"],
        h["db"],
    )


class Processor:
    def __init__(self, store, feed, verify, mode):
        self.store, self.feed, self.verify = store, feed, verify
        self.pending, self.finished = {}, {}
        self.inbox = queue.Queue(maxsize=12)
        self.last_seen = 0
        self.stopped = threading.Event()
        self.status = dict(
            listening=False, broker=False, verifier=mode, checked=0, missed=0, ai=None, error=None
        )

    def receive(self, h, pcm):
        self.last_seen = time.monotonic()
        if h["kind"] != "heartbeat":
            try:
                self.inbox.put_nowait((h, pcm, time.time()))
            except queue.Full:
                self.status["missed"] += 1

    def expire(self, now):
        for records in (self.pending, self.finished):
            for event, item in list(records.items()):
                if now - item[0] >= TTL:
                    del records[event]
                    if records is self.pending:
                        self.status["missed"] += 1

    def handle(self, link, h, pcm, received):
        k, event, at = h["kind"], h["event"], h["at"]
        if time.time() - at >= TTL:
            return
        if event in self.finished:
            link.send("done", event, at)
            return
        if k == "candidate":
            if event not in self.pending:
                if len(self.pending) >= 8:
                    self.status["missed"] += 1
                    return
                start = time.time()
                note = self.verify(moment_from(h, pcm))
                end = time.time()
                self.status.update(
                    checked=self.status["checked"] + 1,
                    error=None,
                    last_verify_ms=round((end - start) * 1000, 3),
                )
                if end - at >= TTL:
                    self.status["missed"] += 1
                    return
                if note and (
                    note["level"] == "high" or self.store.settings()["min_level"] == "review"
                ):
                    note["timing_ms"] = dict(
                        screen_frame=h["screen_ms"],
                        candidate=(received - at) * 1000,
                        queue=(start - received) * 1000,
                        verify=(end - start) * 1000,
                    )
                    self.pending[event] = (at, pcm, note, end, h["context_blocks"])
                else:
                    self.finish(link, event, at)
                    return
            if self.pending[event][:2] == (at, pcm):
                link.send("request", event, at)
        elif k == "evidence" and event in self.pending:
            original, candidate, note, requested, count = self.pending[event]
            if original != at or len(pcm) != count * 2 * HOP or not pcm.endswith(candidate):
                return
            note["delay"] = round(time.time() - at, 3)
            note["timing_ms"]["context"] = (time.time() - requested) * 1000
            begin = time.perf_counter()
            saved = self.store.add(event, note, at, "room1", to_wav(pcm))
            if saved:
                self.status["last_store_ms"] = (time.perf_counter() - begin) * 1000
                self.feed.publish({"type": "refresh"})
            self.finish(link, event, at)

    def finish(self, link, event, at):
        self.pending.pop(event, None)
        self.finished[event] = (at,)
        link.send("done", event, at)

    def run(self, link):
        last = None
        while not self.stopped.is_set():
            self.expire(time.time())
            ready = link.ready.is_set()
            self.status.update(
                broker=ready, listening=ready and time.monotonic() - self.last_seen < 10
            )
            if last != self.status:
                last = self.status.copy()
                self.feed.publish({"type": "status", "status": last})
            try:
                message = self.inbox.get(timeout=0.25)
            except queue.Empty:
                continue
            try:
                self.handle(link, *message)
            except Exception as exc:
                self.status.update(error=f"Verification failed ({type(exc).__name__})")
                self.status["missed"] += 1
            finally:
                self.inbox.task_done()
                del message


def local_dsn(dsn):
    # Require explicit loopback or a local PostgreSQL socket. Bind TCP hostaddr
    # as well to prevent an inherited PGHOSTADDR redirecting this connection.
    from psycopg.conninfo import make_conninfo

    cfg = conninfo_to_dict(dsn)
    host = cfg.get("host", "")
    if cfg.get("service") or os.getenv("PGSERVICE"):
        raise ValueError("Use an explicit local PostgreSQL connection")
    if (
        host.startswith("/")
        and "," not in host
        and not (cfg.get("hostaddr") or os.getenv("PGHOSTADDR"))
    ):
        return dsn
    if host not in ("127.0.0.1", "::1") or cfg.get("hostaddr", host) != host:
        raise ValueError("PostgreSQL must be on the verification server")
    return make_conninfo(dsn, hostaddr=host)


def main():
    import uvicorn

    p = argparse.ArgumentParser()
    p.add_argument("--create-user")
    p.add_argument("--role", choices=("teacher", "admin"), default="teacher")
    p.add_argument(
        "--verifier", choices=("mizar", "rules", "whisper-rules", "ai", "hybrid"), default="mizar"
    )
    args = p.parse_args()
    store = Store(local_dsn(os.environ["CG_DSN"]), os.environ["CG_KEY"])
    try:
        if args.create_user:
            store.create_user(args.create_user, getpass.getpass("New password: "), args.role)
            return
        origin = os.environ.get("CG_ORIGIN", "http://127.0.0.1:8000")
        site = urlsplit(origin)
        host = os.environ.get("CG_BIND", "127.0.0.1")
        tls = {}
        if site.scheme == "https":
            tls = dict(ssl_certfile=os.environ["CG_WEB_CERT"], ssl_keyfile=os.environ["CG_WEB_KEY"])
        elif host != "127.0.0.1":
            p.error("Network dashboards require HTTPS")
        feed = Feed()
        worker = Processor(store, feed, make_verifier(args.verifier), args.verifier)
        app = create_app(store, feed, worker.status, origin)
        link = Link("server", worker.receive)
        thread = threading.Thread(target=worker.run, args=(link,), daemon=True)
        thread.start()
        try:
            uvicorn.run(
                app,
                host=host,
                port=site.port or (443 if tls else 80),
                proxy_headers=False,
                access_log=False,
                **tls,
            )
        finally:
            worker.stopped.set()
            link.close()
            thread.join(timeout=35)
    finally:
        store.close()


if __name__ == "__main__":
    main()
