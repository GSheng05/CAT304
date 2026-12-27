"""Bounded, local-first detection policies shared by the edge and verifier.

Scores are uncalibrated AudioSet scores, not probabilities of danger.
"""
import re

import numpy as np

from . import notes
from .listener import CONCERN, HOP, RATE, Moment

BREAKAGE = ("Breaking", "Shatter")
BREAK_THRESHOLD = 0.15
# Sounds which may mean distress but are also common in ordinary lessons. Alone
# they are only ever "review". Every label must already be in CONCERN.
DISTRESS = ("Crying, sobbing", "Wail, moan", "Whimper", "Groan", "Shout", "Yell", "Bellow",
            "Children shouting", "Slap, smack", "Bang", "Thump, thud")
# Provisional. Equal to the default edge trigger; tune on staged recordings.
DISTRESS_THRESHOLD = 0.2
# A sound this strong is named next to words that already raised an alert.
HEARD_WITH_WORDS = 0.1
# Too ordinary to alert on alone, but worth a higher priority next to a distress sound.
DISTRESS_WORDS = re.compile(
    r"\bi need help\b(?! (?:with|on|to|in|for|finding|understanding|solving)\b)"
    r"|(?:^|[.!?,] *)(?:please,? )?help(?: us)?(?=[.!?,]|$)"
    r"|\b(?:stop it|please stop|go away|get away from me|get off)\b"
    r"|\b(?:it hurts|you(?:'re| are) hurting (?:me|him|her|them)|don't hurt|do not hurt)\b"
    r"|\bi(?:'m| am) (?:so |really )?(?:scared|hurt)\b"
)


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
    label, score = distress_sound(moment.sounds)
    if score >= DISTRESS_THRESHOLD:
        return dict(level="review", category=notes.CATEGORIES["distress"], quote="",
                    summary=f"Possible distress sound ({label}); listen before drawing conclusions.",
                    reason=f"{label} sound score {score:.2f}; uncalibrated acoustic proxy.",
                    source="YAMNet distress rule")
    return None


def distress_sound(sounds):
    """Return the strongest (label, score) among the ambiguous distress sounds."""
    return max(((k, sounds.get(k, 0)) for k in DISTRESS), key=lambda item: item[1])


def name_sound(note, sounds):
    """Say in a phrase alert which concerning sound was heard with the words."""
    label, score = max(sounds.items(), key=lambda item: item[1], default=("", 0))
    if score < HEARD_WITH_WORDS:
        return note
    return dict(note, summary=f"{note['summary']} Also heard: {label}.",
                reason=note["reason"] + f"\nSound: {label} scored {score:.2f} near the words.")


def raise_with_words(note, text, sounds):
    """Raise to high when a distress sound and concerning words occur together.

    note is the phrase-rule result, or None. Ordinary words never raise anything.
    """
    if note:
        note = name_sound(note, sounds)
    label, score = distress_sound(sounds)
    if score < DISTRESS_THRESHOLD:
        return note
    if note:
        if note["level"] == "high":
            return note
        return dict(note, level="high",
                    reason=note["reason"] + f"\nRaised to high: {label} scored {score:.2f} at the same time.")
    match = DISTRESS_WORDS.search(text.lower().replace("\u2019", "'"))
    if not match:
        return None
    phrase = match.group(0).strip(" .!?,")
    return dict(level="high", category=notes.CATEGORIES["distress"], quote="",
                summary=f'Possible distress. {label} with the words "{phrase}".',
                reason=f'Rule: {label} scored {score:.2f} and the phrase "{phrase}" was heard.',
                source="YAMNet distress rule and words")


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


def speech_candidate(pcm, transcriber, sounds=None):
    """Return a speech candidate only for a local phrase match; discard text.

    sounds are the YAMNet peaks around the words. They travel with the candidate,
    and let milder words count when a distress sound was heard with them.

    For authorised opt-in operation, ordinary speech is processed on edge RAM,
    never transmitted simply because it is speech. The server rechecks audio.
    """
    audio = np.frombuffer(pcm, "<i2").astype(np.float32) / 32768
    text = transcriber.transcribe(audio)
    sounds = sounds or {}
    if notes.check_rules(text, {}) or raise_with_words(None, text, sounds):
        from .listener import dbfs
        return dict(context_blocks=len(pcm) // (2 * HOP), sounds=sounds, speech=1.,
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
    from .transcriber import Transcriber
    transcriber = Transcriber(model, threads=threads, device=device)

    def run(pcm, sounds=None):
        return speech_candidate(pcm, transcriber, sounds)

    run.backend = transcriber.backend
    return run
