"""Clip-level evaluation and event counts. Generated controls or external authorised manifest."""

import argparse
import hashlib
import json
import time
import wave
from pathlib import Path

import numpy as np

from classguard.edge import Screen, blocks
from classguard.listener import RATE, Moment
from classguard.verify import make_verifier


def metrics(trials):
    def count(expected, actual):
        return sum(1 for t in trials if t["expected_alert"] == expected and t["alert"] == actual)

    errors = sum(t["alert"] is None for t in trials)
    tn, fp, fn, tp = [count(e, a) for e in (False, True) for a in (False, True)]

    def ratio(n, d):
        return round(n / d, 5) if d else None

    normal = [t for t in trials if not t["expected_alert"] and t["alert"] is not None]
    alerts = sum(t.get("alerts", int(bool(t["alert"]))) for t in normal)
    seconds = sum(t["duration"] for t in normal) if all("duration" in t for t in normal) else None
    return {
        "matrix_actual_by_predicted_normal_first": [[tn, fp], [fn, tp]],
        "errors": errors,
        "positive_errors": sum(t["alert"] is None and t["expected_alert"] for t in trials),
        "recall_including_positive_errors": ratio(tp, tp + fn + sum(t["alert"] is None and t["expected_alert"] for t in trials)),
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "abstentions": sum(t.get("consensus") == "abstain" for t in trials),
        "negative_seconds": seconds,
        "false_events": alerts,
        "false_alarms_per_hour": ratio(alerts * 3600, seconds),
    }


def records(path):
    rows = json.loads(path.read_text())
    speakers, hashes = {}, set()
    for row in rows:
        if row.get("authorized") is not True or type(row.get("expected_alert")) is not bool:
            raise ValueError("Each clip requires permission and a Boolean label")
        group, split = row["group"], row["split"]
        if (
            not group
            or split not in ("tuning", "final")
            or speakers.setdefault(group, split) != split
        ):
            raise ValueError("Group split conflict")
        wav = path.parent / row["file"]
        with wave.open(str(wav), "rb") as source:
            if source.getparams()[:3] != (1, 2, RATE) or not source.getnframes():
                raise ValueError("Invalid WAV")
            row["duration"] = source.getnframes() / RATE
            digest = hashlib.sha256()
            while raw := source.readframes(RATE):
                digest.update(raw)
            if digest.digest() in hashes:
                raise ValueError("Duplicate audio")
            hashes.add(digest.digest())
        row["path"] = wav
    return rows


def run(screen, verify, stream, duration, expected):
    screen.reset()
    candidates, alerts, timings = 0, 0, []
    for raw in stream:
        item = screen.feed(raw)
        if not item:
            continue
        candidates += 1
        features, context = item
        a = np.frombuffer(context[-20 * RATE :], "<i2").astype(np.float32) / 32768
        moment = Moment(
            "test", 0, len(a) / RATE, a, b"", features["sounds"], features["speech"], features["db"]
        )
        start = time.perf_counter()
        note = verify(moment)
        timings.append(round((time.perf_counter() - start) * 1000, 2))
        alerts += int(note is not None)
    return dict(
        expected_alert=expected,
        alert=bool(alerts),
        duration=duration,
        candidates=candidates,
        alerts=alerts,
        verifier_ms=timings,
    )


def generated(screen, verify):
    from .mizar_probe import CASES, sample

    cases = []
    for index, (case, text, expected) in enumerate(CASES):
        speech = sample(text).audio
        for noise in (0, 0.005, 0.025):
            samples = speech + np.random.default_rng(1234 + index).normal(0, noise, len(speech))
            raw = (samples.clip(-1, 1) * 32767).astype("<i2").tobytes()
            stream = (raw[i : i + 16000] for i in range(0, len(raw), 16000))
            trial = run(screen, verify, stream, 10, expected)
            cases.append(dict(case=case, noise_sd=noise, **trial))
    return cases


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--split", choices=["tuning", "final"], default="tuning")
    parser.add_argument("--threshold", type=float, nargs="+", default=[0.2])
    parser.add_argument(
        "--mode", choices=["rules", "whisper-rules", "ai", "hybrid", "mizar"], default="rules"
    )
    args = parser.parse_args()
    if args.split == "final" and (not args.manifest or len(args.threshold) != 1):
        parser.error("Final runs require a manifest and one frozen threshold")
    selected = []
    if args.manifest:
        selected = [row for row in records(args.manifest) if row["split"] == args.split]
        if not selected:
            parser.error("Empty split")
    verify = make_verifier(args.mode)
    result = dict(
        mode=args.mode,
        scope="private authorised manifest" if selected else "synthetic Flite + white noise",
        split=args.split,
        runs=[],
    )
    for limit in args.threshold:
        screen = Screen(limit)
        trials = (
            [
                run(screen, verify, blocks(r["path"], True), r["duration"], r["expected_alert"])
                for r in selected
            ]
            if selected
            else generated(screen, verify)
        )
        result["runs"].append(dict(threshold=limit, metrics=metrics(trials), trials=trials))
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
