import sqlite3
import time
import types

import numpy as np
import pytest
from fastapi.testclient import TestClient

from classguard import listener as ear
from classguard.engine import Engine
from classguard.notes import assess, check_rules
from classguard.server import Feed, create_app
from classguard.store import Store


class FakeVad:
    def probability(self, samples):
        return 0.9 if np.abs(samples).max() > 0.01 else 0.0

    def reset(self):
        pass


class FakeYamnet:
    labels = ["Speech", "Silence", *ear.CONCERN]

    def __init__(self):
        self.next = {}

    def scores(self, frame):
        return np.array([self.next.get(name, 0) for name in self.labels], dtype=np.float32)


class FakeModel:
    def __init__(self, **answer):
        self.answer, self.prompts = answer, []

    def ask(self, prompt):
        self.prompts.append(prompt)
        if "error" in self.answer:
            raise self.answer["error"]
        return {"summary": "s", "category": "none", "level": "none", "quote": "", **self.answer}


TALK = np.full(ear.HOP, 3000, dtype="<i2").tobytes()
QUIET = bytes(ear.HOP * 2)


@pytest.fixture
def listening():
    yamnet = FakeYamnet()
    return ear.Listener(FakeVad(), yamnet), yamnet


@pytest.fixture
def store(tmp_path):
    store = Store(tmp_path / "data")
    yield store
    store.close()


def feed(listener, blocks):
    return [m for i, b in enumerate(blocks) if (m := listener.feed(b, i / 2)[1])]


def test_silence_makes_no_moment(listening):
    assert feed(listening[0], [QUIET] * 200) == []
    assert len(listening[0].ring) == ear.BUFFER_BLOCKS


def test_speech_ends_after_a_quiet_second(listening):
    moment, = feed(listening[0], [QUIET] * 4 + [TALK] * 4 + [QUIET] * 6)
    assert len(moment.audio) == ear.HOP * 7  # lead-in + 4 talking + 2 quiet
    assert moment.context_pcm.endswith(TALK + QUIET * 2)


def test_long_speech_is_split_without_losing_audio(listening):
    moments = feed(listening[0], [TALK] * 40 + [QUIET] * 2)
    assert len(moments) == 3
    assert all(len(m.audio) <= ear.HOP * (ear.MAX_BLOCKS + 1) for m in moments)
    assert sum(len(m.audio) // ear.HOP - 1 for m in moments) == 42


def test_scream_is_passed_on_quickly(listening):
    listener, yamnet = listening
    feed(listener, [QUIET] * 3)
    yamnet.next = {"Screaming": 0.8}
    assert len(feed(listener, [TALK] * 3)) == 1


def test_lost_audio_clears_the_buffer(listening):
    listener, _ = listening
    feed(listener, [TALK] * 3)
    listener.reset()
    assert not listener.ring and not listener.open


@pytest.mark.parametrize("text,level", [
    ("Please help me!", "high"), ("I'll hurt you after class", "high"), ("I’ll hurt you", "high"),
    ("Tolong, tolong!", "high"), ("救命啊", "high"), ("Leave me alone.", "review"),
    ("Help me, please", "high"), ("He's going to hit me, help me", "high"),
])
def test_phrase_rules(text, level):
    assert check_rules(text, {})[0] == level


@pytest.mark.parametrize("text", ["This homework is killing me", "Can you help me with question three", "Could you please help me?",
                                  "Help me with this one", "I will help you", "Open your books", ""])
def test_ordinary_phrases_do_not_match(text):
    assert check_rules(text, {"Shout": 0.4}) is None


def test_ai_cannot_cancel_a_rule():
    note, ok = assess("help me", {}, -30, [], FakeModel())
    assert ok and note["level"] == "high" and note["source"] == "rule"


def test_rules_still_work_when_the_ai_is_down():
    note, ok = assess("help me", {}, -30, [], FakeModel(error=OSError("down")))
    assert ok is False and note["level"] == "high" and "did not answer" in note["reason"]
    assert assess("good morning", {}, -30, [], FakeModel(error=OSError())) == (None, False)


def test_bad_ai_answers_are_rejected():
    assert assess("hello", {}, -30, [], FakeModel(level="extreme")) == (None, False)


def test_invented_quotes_are_removed():
    ai = dict(level="review", category="threat")
    assert assess("Give me your money.", {}, -30, [], FakeModel(quote="I will kill you", **ai))[0]["quote"] == ""
    assert assess("Give me your money.", {}, -30, [], FakeModel(quote="give me your money", **ai))[0]["quote"]


def test_ai_is_skipped_when_there_is_nothing_to_read():
    model = FakeModel()
    assert assess("", {"Typing": 0.9}, -30, [], model) == (None, None)
    assert model.prompts == []


def test_storage_is_encrypted_and_expires(store):
    note = {"level": "high", "category": "c", "summary": "s", "transcript": "very private words"}
    saved = store.add(note, time.time(), "room", b"RIFF-private-audio", {})
    assert store.audio(saved["id"]) == b"RIFF-private-audio"
    raw = b"".join(p.read_bytes() for p in store.folder.rglob("*") if p.is_file())
    assert b"private" not in raw
    old = store.add(note, time.time() - 31 * 86400, "room", b"x", {})
    assert store.purge() == 1 and not store._clip(old["id"]).exists()
    assert [n["id"] for n in store.recent()] == [saved["id"]]


def test_missing_key_does_not_create_a_new_one(store):
    (store.folder / "secret.key").unlink()
    with pytest.raises(RuntimeError):
        Store(store.folder)


def engine_for(store, listener, text, model):
    sent = []
    transcriber = types.SimpleNamespace(transcribe=lambda audio: text)
    return Engine(listener, transcriber, model, store, sent.append, {}), sent


def test_ordinary_speech_is_never_saved_or_shown(store, listening):
    engine, sent = engine_for(store, listening[0], "secret lunch plans", FakeModel())
    moment, = feed(listening[0], [TALK] * 4 + [QUIET] * 2)
    assert engine.analyse(moment) is None
    assert store.recent() == [] and list((store.folder / "clips").iterdir()) == []
    assert "secret" not in str(sent)


def test_flagged_speech_is_saved_with_its_recording(store, listening):
    engine, sent = engine_for(store, listening[0], "I will hurt you", FakeModel())
    moment, = feed(listening[0], [TALK] * 4 + [QUIET] * 2)
    saved = engine.analyse(moment)
    assert sent[-1] == {"type": "note", "note": saved}
    assert store.audio(saved["id"])[44:] == moment.context_pcm


def test_backlog_is_counted(store, listening):
    engine, _ = engine_for(store, listening[0], "", None)
    for _ in range(8):
        engine._queue("moment")
    assert engine.moments.qsize() == 6 and engine.status["missed"] == 2


def test_api(store, tmp_path):
    saved = store.add({"level": "high", "category": "c"}, time.time(), "room", b"RIFF", {})
    app = create_app(store, Feed(), {"listening": True}, tmp_path / "none")
    with TestClient(app, base_url="http://127.0.0.1:8000") as web:
        url = f"/api/notes/{saved['id']}"
        assert web.get("/api/notes").json()["notes"][0]["id"] == saved["id"]
        assert web.put(url + "/review/harmless").json()["outcome"] == "harmless"
        assert web.put(url + "/review/nonsense").status_code == 422
        assert web.get(url + "/audio").content == b"RIFF"
        for headers in ({"origin": "https://evil.example"}, {"host": "evil.example"}, {"sec-fetch-site": "cross-site"}):
            assert web.get("/api/notes", headers=headers).status_code == 403
        with web.websocket_connect("ws://127.0.0.1:8000/ws", headers={"origin": "http://127.0.0.1:8000"}):
            pass
        with pytest.raises(Exception):
            with web.websocket_connect("ws://127.0.0.1:8000/ws", headers={"origin": "https://evil.example"}) as socket:
                socket.receive_json()
        assert web.delete(url).status_code == 204
        assert web.get(url + "/audio").status_code == 404
    with sqlite3.connect(store.folder / "classguard.db") as db:
        assert [row[0] for row in db.execute("SELECT action FROM access_log")] == ["reviewed as harmless", "played", "deleted"]
