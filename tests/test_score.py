import json

import pytest

from classguard.engine import to_wav
from evaluation.score import metrics, records


def test_metrics_counts_events_and_clips_separately():
    result = metrics(
        [
            dict(expected_alert=e, alert=bool(n), alerts=n, duration=900)
            for e, n in [(False, 2), (True, 0), (True, 1), (False, 0)]
        ]
    )
    assert result["matrix_actual_by_predicted_normal_first"] == [[1, 1], [1, 1]]
    assert result["precision"] == result["recall"] == result["f1"] == 0.5
    assert result["false_alarms_per_hour"] == 4
    assert metrics([])["precision"] is None
    assert metrics([dict(expected_alert=True, alert=False)])["false_alarms_per_hour"] is None


def test_manifest_permission_and_disjoint_sets(tmp_path):
    path = tmp_path / "list.json"
    rows = [
        dict(file=f"{i}.wav", expected_alert=False, authorized=True, split=split, group=str(i))
        for i, split in enumerate(["tuning", "final"])
    ]
    for i, item in enumerate(rows):
        (tmp_path / item["file"]).write_bytes(to_wav(bytes([i]) * 32000))
    path.write_text(json.dumps(rows))
    assert len(records(path)) == 2
    for update in [{"file": "0.wav"}, {"group": "0"}, {"authorized": False}]:
        path.write_text(json.dumps([rows[0], dict(rows[1], **update)]))
        with pytest.raises(ValueError):
            records(path)


def test_errors_do_not_count_as_correct_negatives():
    r = metrics([dict(expected_alert=False, alert=None, duration=30)])
    assert r["errors"] == 1 and r["negative_seconds"] == 0
    assert r["matrix_actual_by_predicted_normal_first"] == [[0, 0], [0, 0]]
