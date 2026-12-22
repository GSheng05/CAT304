"""Offline ESC-50 diagnostic. Supply an authorised local dataset checkout."""

import argparse
import csv
import json
import subprocess
from pathlib import Path

from classguard.edge import Screen
from classguard.verify import make_verifier

from .score import metrics, run

CATEGORIES = {
    "glass_breaking",
    "clapping",
    "laughing",
    "keyboard_typing",
    "footsteps",
    "door_wood_knock",
}
REV = "33c8ce9eb2cf0b1c2f8bcf322eb349b6be34dbb6"


def selected(path, fold="5"):
    with path.open(encoding="utf-8") as f:
        return [
            row
            for row in csv.DictReader(f)
            if row["fold"] == fold and row["category"] in CATEGORIES
        ]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--fold", choices=["4", "5"], default="5")
    args = p.parse_args()
    screen, verify = Screen(0.2), make_verifier("rules")
    rows = selected(args.root / "meta/esc50.csv", args.fold)
    if len(rows) != 48:
        raise ValueError("Expected the full six-category subset")
    trials = []
    for row in rows:
        path = args.root / "audio" / row["filename"]
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-i",
                str(path),
                "-ac",
                "1",
                "-ar",
                "16000",
                "-f",
                "s16le",
                "-",
            ]
        )
        if len(raw) != 160000:
            raise ValueError("Unexpected clip length")
        blocks = (raw[i : i + 16000] for i in range(0, len(raw), 16000))
        # Separate research comparator. Never used by the live incident policy.
        breaking = []

        def compare(moment):
            breaking.append(max(moment.sounds.get(k, 0) for k in ("Breaking", "Shatter")) >= 0.4)
            return verify(moment)

        trial = run(screen, compare, blocks, 5, row["category"] == "glass_breaking")
        trial["breakage_hits"] = sum(breaking)
        trials.append(dict(clip=row["filename"], category=row["category"], **trial))
    gate = [dict(t, alert=bool(t["candidates"]), alerts=t["candidates"]) for t in trials]
    impact = [dict(t, alert=bool(t["breakage_hits"]), alerts=t["breakage_hits"]) for t in trials]
    report = dict(
        scope=f"ESC-50 fold {args.fold} acoustic proxy. Glass breaking positive. No classroom labels.",
        upstream=REV,
        threshold=0.2,
        gate=metrics(gate),
        breakage_only=metrics(impact),
        rules_after_gate=metrics(trials),
        trials=trials,
    )
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
