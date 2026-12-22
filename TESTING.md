# Test register · 22 December 2026

## Reproducing the checks

Start in the repository root on Linux x86-64. The clean run used Python 3.12, Node 24, an unprivileged account and OpenSSL. Run the first command once, then activate the environment. Use a local Chromium via CHROMIUM_PATH or install the Playwright browser before the browser tests.

```sh
sh deploy/quickstart.sh --check
. .venv/bin/activate
python -m pytest -q
npm --prefix dashboard run lint
npm --prefix dashboard run build
python -m playwright install chromium
python -m dashboard.tests.browser_smoke
python -m deploy.demo --check --browser --realtime --result data-run.json
python -m evaluation.score tuning.json --threshold .02 .1 .2 .3 .5
python -m evaluation.compare
```

The last two commands require the existing evaluation files and FFmpeg with Flite for generated speech. The demo creates temporary server identities and a SCRAM-protected PostgreSQL test cluster, performs a broker restart, and cleans up on normal exit. It uses a generated certificate with a verified CA for HTTPX and the WebSocket timing client. The isolated browser accepts the generated loopback certificate. This does not test the trust chain on a staff phone.

| Check | Actual result | Evidence |
|---|---|---|
| Baseline and expanded pytest | 31 before changes. 65 passed, zero skipped or failed, including 10 PostgreSQL tests. Clean install repeated all 65. | [Case list](evaluation/tests.json) |
| Capture and contract | Gap reset, bounded ring, VAD/sound selection, malformed and delayed packets, context length, duplicate and threshold handling passed. | [Tests](tests/test_split.py) |
| Privacy and roles | Encrypted readback, missing/wrong key handling, session and origin enforcement, review, deletion, expiry, audit protection and restricted PostgreSQL user tested. | [Tests](tests/test_secure.py) |
| Front end | ESLint and production build passed. Headless Chromium exercised two roles, responsive widths, live review, playback, audit, expiry, sign-out and SQLite fallback. | [Procedure](docs/DASHBOARD.md) |
| Split end to end | Three WAVs. Silence sent zero candidates. A synthetic tone sent one and was rejected. An impulse sent one and the rule accepted it. Browser review, exact 30 s WAV retrieval and deletion passed. | [Final run](evaluation/final_replay.json) |
| Mizar integration | Two generated candidates reached the Stage-3 model via MQTT. No record saved. Verification alone took 10.524 and 12.805 s on the final run. | [Final run](evaluation/final_mizar.json) |
| Clean installer | Fresh source export, new venv, both npm installs, build, PostgreSQL, MQTT, disposable credentials and three WAV smoke checks passed. | [Installer](deploy/quickstart.sh) |
| Pi dependency preflight | 14 wheels resolved for CPython 3.11 AArch64. No Pi execution. | [Wheel list](evaluation/arm64.json) |

The development environment emitted pytest/Starlette deprecation warnings. The clean run emitted one Starlette HTTPX deprecation warning. The Linux test database is a disposable pgserver 0.1.4 cluster using PostgreSQL 16.2. Deployment must use a maintained PostgreSQL installation.

## Timing evidence

| Milestone | First real-time rules run | Final rules run |
|---|---:|---:|
| Impulse onset to WebSocket refresh | 741.626 ms | 661.499 ms |
| Impulse onset to browser banner | 765.506 ms | 675.195 ms |
| Candidate creation to browser banner | 176.323 ms | 164.419 ms |

The onset is the start of the final half-second WAV block where the synthetic impulse begins. The replay waits the block duration before classification. Browser timing uses the DOM insertion of the alert banner. Both processes and the browser share a clock. The final trigger frame required 9.434 ms, candidate delivery 12.088 ms, queueing 0.077 ms, rules 1.802 ms, context return 89.962 ms and storage 43.842 ms. Scheduling and browser refresh account for additional time. This synthetic rule trigger was deliberately selected during development. Neither test measures microphone or Pi latency. [First real-time run](evaluation/realtime.json) · [Accelerated run](evaluation/split.json).

The first [Mizar transport run](evaluation/mizar_split.json) measured 9.792 and 8.618 seconds of verification. The repeat exceeded ten seconds on both clips. No AI alert was delivered in these probes, so AI onset-to-alert latency is unknown. To reproduce, provision [Mizar](docs/MODELS.md), install requirements-server.txt in its environment and pass its Python path to the demo.

```sh
python -m deploy.demo --check --probe-verifier mizar --server-python /path/to/modelenv/bin/python --result model-run.json
```

## Verification and screening must be reported separately

The same four synthetic English phrases were passed directly to each verifier without screening. Rows in the [matrices](evaluation/comparison.json) are actual negative, positive. Columns are predicted negative, positive. Abstentions produce no alert. Earlier failed Qwen attempts are excluded from the completed comparison and discussed in [model methods](docs/MODELS.md).

| Direct method | TN / FP / FN / TP | Precision | Recall | F1 | Median verifier time |
|---|---|---:|---:|---:|---:|
| Mizar agreement | 2 / 0 / 2 / 0 | Undefined | 0 | 0 | 6.758 s |
| Whisper and rules | 2 / 0 / 0 / 2 | 1 | 1 | 1 | 2.664 s |
| Whisper and Qwen3 | 2 / 0 / 0 / 2 | 1 | 1 | 1 | 15.551 s |
| Hybrid | 2 / 0 / 0 / 2 | 1 | 1 | 1 | 9.772 s |

Mizar abstained four times. The identical binary scores of the other methods describe only four scripted examples. In [the acoustic gate experiment](evaluation/gate.json), each phrase was replayed clean and with two levels of additive white noise. None of the 12 variants triggered at thresholds 0.02, 0.10, 0.20, 0.30 or 0.50. All six positive variants were missed at every setting. No negative alerts occurred during just 60 seconds of negative input per setting. These variants share one synthetic voice and the same base phrases.

## Environmental audio diagnostic

[ESC-50](https://github.com/karolpiczak/ESC-50/tree/33c8ce9eb2cf0b1c2f8bcf322eb349b6be34dbb6) by Karol J. Piczak, ACM Multimedia 2015, is used for noncommercial research. See the [license and individual attributions](https://github.com/karolpiczak/ESC-50/blob/33c8ce9eb2cf0b1c2f8bcf322eb349b6be34dbb6/LICENSE). No dataset audio is distributed here. The script converts each five-second source to mono 16 kHz PCM in memory. Glass breaking is the positive sound proxy. Clapping, laughing, keyboard typing, footsteps and wooden door knocks are negative controls. There are eight examples per class per fold. These labels cannot establish whether anyone is in danger.

The 0.20 gate forwarded seven glass clips and three laughs on fold 5. The original rules missed all glass clips and flagged one laugh. After inspecting that fold, we added a research-only comparator which requires Breaking or Shatter at 0.40 after the gate. We then evaluated the unchanged comparator on separate fold 4. No threshold was fitted on fold 4.

| Fold 4 · 48 clips | TN / FP / FN / TP | Precision | Recall | F1 | False events per hour |
|---|---|---:|---:|---:|---:|
| Edge candidate gate | 36 / 4 / 4 / 4 | 0.50 | 0.50 | 0.50 | 72 candidates |
| Gate then existing alert rules | 39 / 1 / 7 / 1 | 0.50 | 0.125 | 0.20 | 18 alerts |
| Gate then experimental breakage rule | 40 / 0 / 6 / 2 | 1.00 | 0.25 | 0.40 | 0 alerts |

Each rate divides false events by only 200 seconds of selected negative clips and multiplies by 3,600. One extra false event changes the result by 18 per hour. These figures cannot estimate the rate during an ordinary lesson. The experimental comparator missed six glass breaks and is excluded from the deployed policy.

```sh
python -m evaluation.environmental /path/to/ESC-50 dev.json --fold 5
python -m evaluation.environmental /path/to/ESC-50 heldout.json --fold 4
```

[Development results](evaluation/esc50_dev.json) · [Held-out results](evaluation/esc50_holdout.json)

## Future authorised trials

Keep the original WAVs and a JSON manifest outside Git. Each row must declare a private WAV path relative to the manifest, Boolean expected_alert, tuning or final split, group and explicit authorized flag. Group by speaker, source session and all derivatives to avoid leakage. Use one expected binary event label per clip. Never include names. A technical flag cannot substitute for consent.

```json
[
  {"file":"t01.wav","expected_alert":false,"split":"tuning","group":"a","authorized":true},
  {"file":"f01.wav","expected_alert":true,"split":"final","group":"b","authorized":true}
]
```

Use python -m evaluation.score /private/results.json --manifest /private/list.json --mode rules --split final --threshold .2 after freezing the threshold. The reader rejects duplicated PCM and cross-split groups. Precision is TP/(TP+FP), recall is TP/(TP+FN), and F1 is 2TP/(2TP+FP+FN). Empty denominators are null. Hourly rates count all false alert events over negative exposure. Keep development and final trials separate. Collect continuous negative exposure, staged high-energy positives, real ambient noise, simultaneous voices, different distances and accents, and actual end-to-end latency distributions. No field or multilingual validation has been completed.
