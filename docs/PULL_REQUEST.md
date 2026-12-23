# Dashboard release · selina

## Scope

Responsive staff workspace, server-side incident and audit queries, retained-record analytics, review attribution and revision checks, explicit operating states, and local synthetic browser evidence.

## Upgrade

Existing databases require the owner-run migration and category backfill in [DASHBOARD.md](DASHBOARD.md). Back up the database and key before upgrading. Keep edge and server versions aligned.

## Verification

See [TESTING.md](../TESTING.md) and the [screenshots](screenshots/). Hardware and classroom acceptance remain pending.

## Review

Review the migration, metadata privacy trade-off and synthetic demonstration evidence before merging. No merge into main has been performed.

## Jetson migration follow-up

Supervisor-directed change of the edge computer only. Review the documented compatibility matrix, CPU-first preflight, optional ASR backend selection and hardware acceptance checklist. Historical detections and dashboard evidence remain intact. Upgrade both peers. Jetson model and GPU/microphone/thermal performance remain unverified.
