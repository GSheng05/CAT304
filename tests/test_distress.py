import time
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import numpy as np
import pytest

from classguard.detection import DISTRESS, DISTRESS_THRESHOLD, acoustic_note
from classguard.listener import CONCERN, URGENT, Moment
from classguard.verification_server import Processor
from classguard.verify import make_verifier


def moment(sounds, speech=0.):
    return Moment("test", 0, 1, np.zeros(16000, dtype=np.float32), b"", sounds, speech, -20)


def local(text, sounds):
    return make_verifier("local", transcriber=SimpleNamespace(transcribe=lambda _: text))(moment(sounds, .9))


def test_edge_can_already_send_every_distress_label():
    # The message check rejects unknown labels, so these must stay in step.
    assert set(DISTRESS) <= set(CONCERN)
    assert not set(DISTRESS) & set(URGENT)


@pytest.mark.parametrize("label", DISTRESS)
def test_sound_alone_is_review(label):
    note = acoustic_note(moment({label: DISTRESS_THRESHOLD}))
    assert (note["level"], note["category"]) == ("review", "Possible distress")
    assert label in note["summary"]
    assert acoustic_note(moment({label: DISTRESS_THRESHOLD - .01})) is None


def test_stronger_sound_rules_win():
    assert acoustic_note(moment({"Screaming": .3, "Shout": .9}))["level"] == "high"
    assert acoustic_note(moment({"Breaking": .2, "Bang": .9}))["category"] == "Possible hazard"


@pytest.mark.parametrize("text", ["I need help", "Help!", "Please, help.", "Stop it!", "It hurts", "I’m scared"])
def test_concerning_words_with_distress_sound_are_high(text):
    note = local(text, {"Crying, sobbing": .3})
    assert (note["level"], note["category"], note["transcript"]) == ("high", "Possible distress", text)
    assert local(text, {}) is None
    assert local(text, {"Crying, sobbing": .1}) is None


@pytest.mark.parametrize("text", ["", "Open your books to page twelve", "I need help with question three",
                                  "This will help you remember", "Can you help?"])
def test_ordinary_words_do_not_raise_a_sound(text):
    assert local(text, {"Shout": .4})["level"] == "review"


def test_review_phrase_is_raised_and_keeps_its_category():
    assert local("Leave me alone", {})["level"] == "review"
    note = local("Leave me alone", {"Yell": .4})
    assert (note["level"], note["category"]) == ("high", "Possible bullying")
    assert local("I will hurt you", {"Yell": .4})["category"] == "Possible threat"


def test_repeated_distress_sounds_make_one_review_item():
    store, link = Mock(), Mock()
    store.settings.return_value = {"min_level": "review"}
    store.add.return_value = True
    level = ["review"]
    verify = lambda _: dict(level=level[0], category="Possible distress")
    p = Processor(store, Mock(), verify, "local")
    now = time.time()

    def send(at):
        h = dict(event=uuid4().hex, at=at, sounds={"Shout": .3}, speech=0., db=-20., screen_ms=1.,
                 context_blocks=1, onset_at=at - 1)
        pcm = bytes(16000)
        p.handle(link, dict(h, kind="candidate"), pcm, now)
        p.handle(link, dict(h, kind="evidence"), pcm, now)

    send(now - 20)
    send(now - 14)
    assert store.add.call_count == 1 and p.status["duplicate_paths"] == 1
    level[0] = "high"
    send(now - 8)  # an escalation is always kept
    assert store.add.call_count == 2
    p.recent_incidents.clear()  # expired
    level[0] = "review"
    send(now - 2)
    assert store.add.call_count == 3
