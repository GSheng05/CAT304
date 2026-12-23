"""Bounded, local-first detection policies shared by the edge and verifier.

Scores are uncalibrated AudioSet scores, not probabilities of danger.
"""
import numpy as np

from . import notes
from .listener import CONCERN, HOP, RATE, Moment

BREAKAGE = ("Breaking", "Shatter")
BREAK_THRESHOLD = 0.15


def acoustic_trigger(scores, threshold):
    """Add a specialist breakage path to the original broad screen."""
    return max(scores.values(), default=0) >= threshold or max(
        (scores.get(k, 0) for k in BREAKAGE), default=0
    ) >= BREAK_THRESHOLD


def acoustic_note(moment):
    """Keep urgent rules and let plausible breakage reach human review."""
    note, _ = notes.assess("", moment.sounds, moment.loudness_dbfs, [], None)
    if note:
        return note
    score = max((moment.sounds.get(k, 0) for k in BREAKAGE), default=0)
    if score >= BREAK_THRESHOLD:
        return dict(level="review", category=notes.CATEGORIES["hazard"], quote="",
                    summary="Possible breakage; listen before drawing conclusions.",
                    reason=f"Breakage sound score {score:.2f}; uncalibrated acoustic proxy.",
                    source="YAMNet breakage rule")
    return None


class Utterances:
    """Collect only bounded speech windows in RAM, with overlap and end padding.

    The caller performs local inference. No transcript leaves this class's caller.
    """
    def __init__(self):
        self.reset()

    def reset(self):
        self.previous = b""
        self.frames = []
        self.quiet = 0
        self.voiced = 0

    def feed(self, raw, probability):
        if raw is None:
            self.reset()
            return None
        active = probability >= 0.5
        if active and not self.frames:
            self.frames = [self.previous] if self.previous else []
        self.previous = raw
        if self.frames or active:
            self.frames.append(raw)
            self.voiced += int(active)
            self.quiet = 0 if active else self.quiet + 1
            if self.quiet >= 2 or len(self.frames) >= 12:
                return self.finish(overlap=active)
        return None

    def finish(self, overlap=False):
        clip = b"".join(self.frames) if self.voiced >= 2 else None
        self.frames = self.frames[-2:] if overlap else []
        self.quiet = self.voiced = 0
        return clip


def speech_candidate(pcm, transcriber):
    """Return a speech candidate only for a local phrase match; discard text.

    For authorised opt-in operation, ordinary speech is processed on edge RAM,
    never transmitted simply because it is speech. The server rechecks audio.
    """
    audio = np.frombuffer(pcm, "<i2").astype(np.float32) / 32768
    text = transcriber.transcribe(audio)
    if notes.check_rules(text, {}):
        from .listener import dbfs
        return dict(context_blocks=len(pcm) // (2 * HOP), sounds={}, speech=1.,
                    db=float(dbfs(audio)), screen_ms=0., path="speech"), pcm
    return None


def semantic_snapshot(ring, clip):
    """Freeze up to eight seconds of pre-roll + the exact matched utterance.

    Utterances already includes up to one second of trailing quiet. A continuous
    six-second utterance has no guaranteed quiet tail. Never cross a capture gap.
    Only the utterance is transmitted initially; surrounding audio is requested
    after verification.
    """
    block = 2 * HOP
    if not clip or len(clip) % block or len(clip) > 12 * block:
        raise ValueError("Invalid utterance")
    count = len(clip) // block
    context = b"".join(list(ring)[-(count + 16):])
    if not context.endswith(clip):
        raise ValueError("Utterance no longer in capture ring")
    return context, len(context) // block - count, count


def speech_factory(model, threads, device="cpu"):
    from functools import partial
    from .transcriber import Transcriber
    transcriber = Transcriber(model, threads=threads, device=device)
    run = partial(speech_candidate, transcriber=transcriber)
    run.backend = transcriber.backend
    return run
