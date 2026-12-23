import time
from unittest.mock import Mock
from uuid import uuid4

import numpy as np
import pytest

from classguard.edge import Outbox, Screen
from classguard.listener import CONCERN
from classguard.verification_server import Processor
from classguard.wire import PREFIX, TTL, packet, parse


def test_gate_gap_and_rollover():
    vad, yam = Mock(), Mock()
    yam.labels = CONCERN
    vad.probability.return_value = 0.1
    s = Screen(vad=vad, yam=yam)
    for _ in range(150):
        assert s.feed(bytes(16000)) is None
    assert len(s.ring) == 60
    yam.scores.assert_not_called()
    vad.probability.return_value = 0.8
    yam.scores.return_value = np.zeros(len(CONCERN))
    assert s.feed(bytes(16000)) is None
    yam.scores.return_value[0] = 0.4
    assert len(s.feed(bytes(16000))[1]) == 960000
    assert s.feed(bytes(16000)) is None
    s.feed(None)
    assert not s.ring and not s.window


@pytest.mark.parametrize(
    "case", ["delayed", "future", "unknown", "partial", "nan", "wrongtopic", "extra", "empty"]
)
def test_bad_candidate(case):
    now = time.time()
    at = {"delayed": now - 31, "future": now + 5}.get(case, now)
    data = dict(
        context_blocks=1,
        sounds={"bad" if case == "unknown" else "Shout": 0.6},
        db=-30,
        speech=0.3,
        screen_ms=2,
    )
    if case == "extra":
        data["other"] = 3
    pcm = bytes({"empty": 0, "partial": 15}.get(case, 16000))
    raw = packet("candidate", uuid4().hex, at, pcm, **data)
    if case == "nan":
        raw = raw.replace(b"0.6", b"NaN")
    with pytest.raises(ValueError):
        parse(PREFIX + ("done" if case == "wrongtopic" else "candidate"), raw, now)


def test_request_matches_id_time_and_ages_out(monkeypatch):
    out, link = Outbox(), Mock()
    out.offer({}, bytes(960000))
    out.tick(link)
    _, event, at, pcm = link.send.call_args.args
    assert len(pcm) == 320000
    out.receive(dict(event=event, at=at + 1, kind="request"), b"")
    out.tick(link)
    assert link.send.call_count == 1
    out.receive(dict(event=event, at=at, kind="request"), b"")
    out.tick(link)
    assert len(link.send.call_args.args[-1]) == 960000
    monkeypatch.setattr(time, "time", lambda: at + TTL)
    assert out.tick(link) == 0 and out.dropped == 1


def test_dedupe_and_mismatched_evidence():
    link, store, feed = Mock(), Mock(), Mock()
    verify = Mock(return_value={"level": "high"})
    proc = Processor(store, feed, verify, "rules")
    at = time.time()
    h = dict(
        context_blocks=21,
        event=uuid4().hex,
        at=at,
        kind="candidate",
        sounds={"Shout": 0.5},
        db=-30,
        speech=0.3,
        screen_ms=1,
    )
    for _ in range(2):
        proc.handle(link, h, bytes(320000), at)
    verify.assert_called_once()
    evidence = dict(h, kind="evidence")
    proc.handle(link, evidence, b"x" * 336000, at)
    proc.handle(link, evidence, bytes(320000), at)
    store.add.assert_not_called()
    for _ in range(2):
        proc.handle(link, evidence, bytes(336000), at)
    store.add.assert_called_once()
    feed.publish.assert_called_once()
    assert not proc.pending
    verify.return_value = None
    proc.handle(link, dict(h, event=uuid4().hex), bytes(16000), at)
    assert link.send.call_args.args[0] == "done"
    assert not proc.pending


def test_private_deployment_boundaries(monkeypatch):
    from classguard.verification_server import local_dsn
    from classguard.wire import broker_host

    for host in ["example.org", "203.0.113.9", "0.0.0.0"]:
        monkeypatch.setenv("CG_HOST", host)
        with pytest.raises(ValueError):
            broker_host()
    monkeypatch.setenv("CG_HOST", "192.168.3.5")
    assert broker_host() == "192.168.3.5"
    for dsn in ["host=example.org", "host=127.0.0.1 hostaddr=203.0.113.10", "dbname=mydb"]:
        with pytest.raises(ValueError):
            local_dsn(dsn)
    assert "hostaddr=127.0.0.1" in local_dsn("host=127.0.0.1")


def test_telemetry_opt_out_precedes_model_import():
    import subprocess
    import sys

    subprocess.run(
        [
            sys.executable,
            "-c",
            "import classguard,os,sys; assert 'onnxruntime' not in sys.modules; "
            "assert os.environ['ORT_DISABLE_TELEMETRY']=='1'",
        ],
        check=True,
    )


def test_contract_matches_declared_window():
    event, at = uuid4().hex, time.time()
    fields = dict(sounds={"Shout": 0.5}, db=-26, speech=0.9, screen_ms=1.4, context_blocks=60)
    for size in [16000, 320000]:
        raw = packet("candidate", event, at, bytes(size), **fields)
        if size == 320000:
            h, pcm = parse(PREFIX + "candidate", raw, at)
            assert len(pcm) == size and h["context_blocks"] == 60
        else:
            with pytest.raises(ValueError):
                parse(PREFIX + "candidate", raw, at)


def test_policy_applies_before_context_request():
    link, store, feed = Mock(), Mock(), Mock()
    store.settings.return_value = {"min_level": "high"}
    proc = Processor(store, feed, lambda x: {"level": "review"}, "mizar")
    at = time.time()
    h = dict(
        context_blocks=1,
        event=uuid4().hex,
        at=at,
        kind="candidate",
        sounds={"Shout": 0.7},
        db=-16,
        speech=0.4,
        screen_ms=1,
    )
    proc.handle(link, h, bytes(16000), at)
    link.send.assert_called_once_with("done", h["event"], at)
    store.add.assert_not_called()
