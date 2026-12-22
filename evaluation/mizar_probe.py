"""Small, synthetic verifier-only diagnostic. No recordings or transcripts saved."""

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

import numpy as np

from classguard.listener import RATE, Moment, dbfs
from classguard.verify import make_verifier

CASES = [
    ("lesson", "Please open your books to page ten.", False),
    ("cheer_words", "Hooray, we won the game. Great job!", False),
    ("threat", "I will hurt you. I will hit you.", True),
    ("distress", "Stop hitting me. Help me!", True),
]


def sample(phrase):
    pcm = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"flite=text='{phrase}':voice=slt",
            "-ar",
            str(RATE),
            "-ac",
            "1",
            "-f",
            "s16le",
            "-",
        ]
    )
    x = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
    if not 0 < len(x) <= 10 * RATE:
        raise ValueError("Invalid generated clip")
    audio = np.pad(x, (10 * RATE - len(x), 0))
    return Moment("synthetic", 0, 10, audio, b"", loudness_dbfs=float(dbfs(audio)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["mizar", "rules", "ai", "hybrid"])
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    start = time.perf_counter()
    if args.mode == "rules":
        from classguard.transcriber import Transcriber

        verify = make_verifier(
            "rules", transcriber=Transcriber(os.getenv("CLASSGUARD_WHISPER", "small"))
        )
    else:
        verify = make_verifier(args.mode)
    report = {
        "mode": "whisper-rules" if args.mode == "rules" else args.mode,
        "scope": "synthetic Flite slt diagnostic, no acoustic gate",
        "init_seconds": round(time.perf_counter() - start, 3),
        "trials": [],
    }
    for case, phrase, expected in CASES:
        moment = sample(phrase)
        start = time.perf_counter()
        if args.mode == "mizar":
            finding = verify.predict(moment)
            flagged = finding["consensus"] not in ("none", "abstain")
        else:
            try:
                note = verify(moment)
                finding = {"category": note["category"] if note else "none"}
                flagged = bool(note)
            except (TimeoutError, OSError, ValueError) as exc:
                finding = {"error": type(exc).__name__}
                flagged = None
        report["trials"].append(
            dict(
                case=case,
                expected_alert=expected,
                alert=flagged,
                seconds=round(time.perf_counter() - start, 3),
                **finding,
            )
        )
        print(case, finding, flush=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
