# Draft PR · Separate ClassGuard acoustic screening from local verification

Target branch `main`. Proposed branch `dev/classguard-split-prototype`. Based on `a641faad70a07ef51fd701535ed0a8c671f81ac7`.

## Scope

- Introduce candidate-only edge processing, a private MQTT exchange and a local verifier with explicit model selection.
- Protect evidence with PostgreSQL, AES-GCM, retention controls and accountable staff access. Keep the SQLite laptop comparison.
- Extend the React dashboard with sign-in, review, audit, settings, live refresh and responsive layouts.
- Add reproducible demonstrations, model and acoustic diagnostics, deployment templates and report figures.

## Verification

65 tests passed, including the original 31. Dashboard lint, build, Chromium role and fallback checks, fresh installation, broker restart, end-to-end WAV round-trip and deletion passed. See [TESTING.md](../TESTING.md) for results and reproduction.

## Review required

This is a controlled prototype. The demo explicitly uses rules. Experimental Mizar did not distinguish the four spoken probes. All quiet synthetic positives were missed by the acoustic gate. Physical Pi, phone, Wi-Fi, operational privacy and field validation are pending. No supervisor approval for a model substitution is implied.

## Rollback

Stop the new services. Use the retained single-process laptop comparison only with synthetic material on loopback. Preserve any existing evidence under the approved retention and key custody process. No automatic SQLite migration is performed.
