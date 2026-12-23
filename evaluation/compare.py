"""Summarise verifier-only results. Never infer hourly rates from isolated phrases."""

import json
from pathlib import Path
from statistics import median

from .score import metrics


def main():
    root = Path(__file__).parent
    summaries = {}
    reference = None
    for name in ("cpu", "compare_rules", "compare_ai", "compare_hybrid"):
        report = json.loads((root / f"mizar_{name}.json").read_text())
        trials = report["trials"]
        order = [(t["case"], t["expected_alert"]) for t in trials]
        if reference is None:
            reference = order
        if order != reference or not order:
            raise ValueError("Unmatched probes")
        secs = [t["seconds"] for t in trials if t["alert"] is not None]
        summaries[report["mode"]] = dict(
            metrics(trials),
            median_seconds=round(median(secs), 4) if secs else None,
            under_10_seconds=sum(s < 10 for s in secs),
        )
    (root / "comparison.json").write_text(
        json.dumps(
            {
                "scope": "Four synthetic phrases bypassing the acoustic gate. Times are verification only.",
                "results": summaries,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
