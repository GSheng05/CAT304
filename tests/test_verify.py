from types import SimpleNamespace

import numpy as np
import pytest

from classguard.listener import Moment
from classguard.verify import LABELS, MizarVerifier, _choice, make_verifier


def moment():
    return Moment("unit", 1, 2, np.zeros(16000, dtype=np.float32), b"")


def test_selection():
    with pytest.raises(ValueError):
        make_verifier("cloud")
    clip = moment()
    assert make_verifier("rules")(clip) is None
    clip.sounds["Screaming"] = 0.9
    note = make_verifier("rules")(clip)
    assert note["confidence_score"] is None and note["transcript"] == ""


def test_no_mizar_substitution(monkeypatch, tmp_path):
    monkeypatch.setenv("CLASSGUARD_MIZAR_ROOT", str(tmp_path))
    with pytest.raises(RuntimeError, match="CLASSGUARD_MIZAR_ROOT"):
        make_verifier("mizar")


def test_order_check():
    assert _choice("a)", LABELS) == "none"
    assert _choice("a)", LABELS[::-1]) == "fight"
    assert _choice("possibly a fight", LABELS) == "abstain"
    backend = SimpleNamespace(ask=lambda x, order: order[0], rank=lambda x: "fight")
    check = MizarVerifier(backend)
    assert check.predict(moment())["consensus"] == "abstain"
    assert check(moment()) is None
    backend.ask = lambda x, order: "fight"
    assert check(moment())["level"] == "review"
    clip = moment()
    clip.audio[:] = np.nan
    with pytest.raises(ValueError):
        check(clip)


def verify(mode, text, answer):
    return make_verifier(
        mode,
        transcriber=SimpleNamespace(transcribe=lambda x: text),
        model=SimpleNamespace(ask=lambda prompt: answer),
    )(moment())


def test_verifier_independence():
    null = dict(category="none", level="none", quote="", summary="")
    assert verify("ai", "I will hurt you", null) is None
    assert verify("hybrid", "I will hurt you", null)["level"] == "high"
    assert verify("rules", "I will hurt you", null)["level"] == "high"
    assert verify("hybrid", "Good afternoon", null) is None


def test_ai_evidence():
    answer = dict(category="fight", level="review", quote="He hit me", summary="Possible fight")
    assert verify("ai", "Hello", answer)["quote"] == ""
    assert verify("ai", "He hit me", answer)["quote"] == "He hit me"
    for bad in (None, {}, dict(answer, level="unknown"), dict(answer, category="none")):
        with pytest.raises(ValueError):
            verify("hybrid", "Hello", bad)


def test_no_empty_prompt_and_no_silent_fallback():
    def fail(_):
        raise TimeoutError()

    verify_ai = make_verifier(
        "ai", transcriber=SimpleNamespace(transcribe=lambda x: ""), model=SimpleNamespace(ask=fail)
    )
    assert verify_ai(moment()) is None
    verify_hybrid = make_verifier(
        "hybrid",
        transcriber=SimpleNamespace(transcribe=lambda x: "Help me"),
        model=SimpleNamespace(ask=fail),
    )
    with pytest.raises(TimeoutError):
        verify_hybrid(moment())
