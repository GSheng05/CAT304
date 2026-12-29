# School upgrade and sensor transfer

Use the 29 December software baseline documented in [progress](product/PROGRESS.md). The split deployment still operates one room1 edge. Multi-school database tests do not qualify a fleet. Keep the operator API private. Keep Telegram disabled by leaving CG_TELEGRAM_TOKEN_FILE unset. External text includes incident metadata and clip mode exports recordings. Never use external delivery with classroom audio.

## Existing single-school deployment

1. Agree the legacy identity map with the school owner. The first migration makes one active default school, converts legacy admin to principal and grants existing teachers Room 1. Stop if these people or records span schools. Review old audit ownership, unmatched devices and retention before enabling access.
2. Stop capture, drain pending messages and stop the verification service. As the installation owner, use a private backup directory and a separate protected recovery location for the **original** evidence key. Record the previously deployed Git SHA. Confirm both backups can be recovered before changing code. Keep dumps and keys outside Git.

```sh
umask 077
pg_dump -Fc -d classguard -f "$BACKUP/classguard.dump"
pg_restore --list "$BACKUP/classguard.dump" >/dev/null
```

3. Pull the verified selina release with a clean checkout. Confirm the target SHA. Ensure cg_service exists. Run from repository root as database owner, stopping on the first error. For a fresh database use the bootstrap in [security](SECURITY.md) instead.

```sh
set -e
for script in schools-migration telegram-migration grants; do
  psql -X -v ON_ERROR_STOP=1 -d classguard -f "deploy/$script.sql"
done
psql -X -d classguard -c "SELECT count(*) FROM cg_notes WHERE school_id IS NULL OR room_id IS NULL"
psql -X -d classguard -c "SELECT count(*) FROM cg_users WHERE school_id IS NULL AND role <> 'operator'"
```

4. Investigate nonzero counts offline. Never assign unknown evidence by guessing. The first legacy import invalidates sessions. Rebuild the dashboard and start the server under cg_service with the original key. Check sign-in, assigned and unassigned staff, denied cross-school reads, audit, device placement and fresh telemetry before restarting capture. The Telegram migration is required even with messaging off.
5. On failure keep writers stopped. Restore into a **new empty database** under the owner with original roles available. Preserve the failed installation. Use the previous release and original key against the restored database in isolation. Check counts, role mapping, decryption, audit and access controls. Invalidate restored sessions before reconnecting clients. Switch configuration only after validation. Reconcile any writes since the backup separately.

```sh
createdb classguard_recovery
pg_restore --exit-on-error -d classguard_recovery "$BACKUP/classguard.dump"
psql -X -v ON_ERROR_STOP=1 -d classguard_recovery -c 'DELETE FROM cg_sessions'
```

## Moving room1

Stop the Jetson first. Drain MQTT and the server queue and wait beyond the 30-second event TTL. Verify no pending retries. Retain the original room and school for the audit check. As Operator use DELETE /api/devices/room1/room on the authenticated same-origin API. Confirm a null room and exactly one unlink entry at the previous school. Avoid direct SQL because it bypasses audit. A target school's authorised staff request a sensor and its principal approves. As Operator install room1 through PUT /api/sensor-requests/{id}. Check old incidents remain with their original school. Restart the Jetson, require a new heartbeat, then run a consented test. Never rerun schools-migration to move a device. The scope check protects in-flight verification. It cannot identify old audio first received after transfer or distinguish a return to the same room. Keep the stop and drain step.

## Disposable rehearsal

Use Linux or WSL2 with the demo dependencies, Node, OpenSSL and Playwright Chromium. Run from the repository root. Use CHROMIUM_PATH for a locally installed Chromium. The school option uses random credentials, a private temporary database, generated WAVs, disposable TLS and real HTTP account operations. The quickstart enables school provisioning by default. To exercise registration and invitation in the running UI, follow the [portal walkthrough](DASHBOARD.md). No Jetson, microphone, real students or external messaging are involved.

```sh
sh deploy/quickstart.sh --school --check --browser --realtime
.venv/bin/python -m tests.mqtt_transfer
.venv/bin/python -m evaluation.account_journey
.venv/bin/python -m evaluation.school_rehearsal
```

The migration rehearsal requires full Git history including a7bd773 and pgserver tools. Its repeated SQL pass tests accidental replay in isolation. Never use the generated broker credentials for deployment. See [physical checks](../HARDWARE-HANDOFF.md).
