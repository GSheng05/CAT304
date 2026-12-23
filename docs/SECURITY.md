# Access, storage and privacy for the split prototype

The controls below apply to `python -m classguard.verification_server`. The original
single-process laptop fallback uses a different database and has no login. Keep
it isolated on loopback and use synthetic material only.

## Before capturing audio

Use generated audio for a demonstration. Before a staged recording, obtain
project and institutional approval, explain purpose and retention, document
voluntary participation and a withdrawal channel, and exclude bystanders.
For any classroom trial involving minors, resolve school, ethics, guardian
consent and student assent requirements with the institution before capture.
Document the applicable privacy requirements and the responsible data owner.
This prototype has no compliance certification. Staff must check every alert.
No alert establishes guilt or triggers an automatic disciplinary decision.

## Deployment boundaries

Use a dedicated local PostgreSQL database (14 or later), an up-to-date server,
one Uvicorn worker, and a trusted, restricted network. Keep PostgreSQL off the
classroom network. Prefer a local socket with peer authentication. If using
TCP, limit it to loopback with SCRAM. Keep DSNs and service credentials in
protected service configuration. Disable system core dumps and swap for
processes handling audio. Avoid audio, transcript, request-body and SQL
parameter logs. Keep model execution offline and restrict outbound connections
to the required local endpoints. Test the actual firewall and devices before use.

Set `CG_KEY` to an absolute path outside the repository, dashboard and database.
Create the raw 32-byte AES key once under the server account, in a private
directory. The following example refuses to overwrite an existing file.

```sh
umask 077
mkdir -p "$HOME/.classguard"
export CG_KEY="$HOME/.classguard/evidence.key"
python -c 'import os, secrets; open(os.environ["CG_KEY"], "xb").write(secrets.token_bytes(32))'
```

Limit access to the service account (0600 on Unix, a private ACL on Windows).
Keep any recovery copy separately under accountable offline custody. The
service checks a sealed marker on startup. A missing or wrong key stops startup.
Do not regenerate a lost key for a populated database. Automated key rotation
is absent. Before changing keys, stop capture, plan an approved migration or
allow all evidence to expire, and test restoration privately.

Set `CG_DSN` for a dedicated installation owner and run the following once per
assigned operator with a unique pseudonymous staff ID. The first call installs
the schema. Passwords are prompted and must be 12–256 characters.

```sh
python -m classguard.verification_server --create-user staff01 --role admin
python -m classguard.verification_server --create-user staff02 --role teacher
```

For ongoing operation, switch `CG_DSN` to a separate unprivileged service role.
In a dedicated database with the default public schema, have the installation
owner apply these grants to the pre-provisioned service role. Keep schema
creation and ownership away from the application. Use the installation owner
only for deliberate provisioning or schema changes.

```sql
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO cg_service;
GRANT SELECT ON cg_users, cg_settings TO cg_service;
GRANT UPDATE(retention_days,min_level) ON cg_settings TO cg_service;
GRANT SELECT, INSERT, DELETE ON cg_sessions, cg_seen, cg_notes TO cg_service;
GRANT UPDATE(outcome,expires_at) ON cg_notes TO cg_service;
GRANT SELECT, INSERT ON cg_audit TO cg_service;
```

To revoke access, the installation owner can remove the affected account from
`cg_users`. Its sessions cascade on deletion. Preserve the staff ID assignment
history privately and never reuse IDs. The dashboard has no account-management UI.

## What each staff member can do

| Action | Teacher | Administrator |
| --- | --- | --- |
| View latest 100 incidents, receive live updates | Yes | Yes |
| Retrieve a clip and mark a review outcome | Yes | Yes |
| Delete evidence | No | Yes |
| Inspect latest 200 audit entries | No | Yes |
| Change severity threshold and retention | No | Yes |

All accounts have access to the same single classroom. Separate installations
or implement room assignments before serving multiple rooms. For a second
device, configure HTTPS with a trusted certificate matching the exact origin.
Set `CG_ORIGIN` to the browser's normalized origin, without a trailing slash
or a default port. Use `CG_BIND` for the LAN address, `CG_WEB_CERT` for the
certificate chain and `CG_WEB_KEY` for the protected private key. Restrict
firewall access to staff devices. HTTP is limited to loopback testing.

Passwords use per-user salts and scrypt (N=32768, r=8, p=3). Fifteen failed
logins in a rolling minute temporarily block logins across the single process.
This simple limit can inconvenience other users. Successful login rotates the
browser session. Only the SHA-256 digest of a random 256-bit token is stored.
Cookies are HttpOnly, SameSite Strict and Secure with the __Host- prefix over
HTTPS. Sessions expire after eight hours or logout. Writes and WebSockets
require an exact Origin match. The server rechecks an active session before
WebSocket deliveries and every 15 seconds while idle. Lock unattended devices.

## Evidence lifecycle

1. Routine audio circulates in RAM. A selected candidate can include unrelated
   speech. Only a positive decision at or above the selected severity requests
   the longer context. Neither the confidence nor the label establishes a fact.
2. The store rechecks severity and atomically inserts the evidence, event ID and
   audit entry. Details and WAV bytes use separate AES-256-GCM seals with fresh
   96-bit nonces and purpose plus event ID as associated data. Event identifiers,
   device, times, severity and review outcome remain queryable in plaintext.
3. A playback log means the server released audio to a signed-in client.
   It does not prove the person listened. Reviews, deletion, policy changes,
   provisioning, logins, logout and expiry are recorded. Application grants and
   a trigger prohibit normal audit updates, deletes and truncation. A database
   owner can change these protections. The log is not independently immutable.
4. Expired rows disappear from reads at the deadline. A background task removes
   them at startup and every minute while connected. Reducing retention
   shortens existing deadlines immediately. Increasing it applies to new records.
   Retention defaults to 30 days and supports 1–365 days. A disconnected database
   requires operator intervention and restart before normal purge resumes.
5. Manual deletion removes the note and recording in the same transaction.
   Replay IDs persist until at least 24 hours from insertion and until the
   corresponding evidence is removed. Audit rows retain the pseudonymous actor,
   time, action and numeric incident reference. Set a separate governance and
   disposal schedule for these rows before a real pilot. No automatic audit
   cleanup is implemented. Deletion is logical. PostgreSQL WAL, backups, storage
   snapshots and previously downloaded copies require separate disposal controls.

## Verification and references

Run `python -m pytest tests/test_secure.py -q` with `pgserver==0.1.4` on a supported
test host. The fixture creates a temporary SCRAM-protected PostgreSQL cluster,
isolates cases by schema and stops the cluster after testing. Never use this
test cluster or its bundled PostgreSQL version for deployment.

- [OWASP password storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- [OWASP session management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
- [OWASP CSRF prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
- [Authenticated encryption API](https://cryptography.io/en/latest/hazmat/primitives/aead/)

## Network boundary and test observation

Use CG_HOST with a numeric loopback, RFC 1918 or private IPv6 ULA address. The client validates the private CA and IP certificate identity. Use an explicit Unix socket directory or numeric 127.0.0.1 or ::1 in CG_DSN. A remote database or named service is refused. The broker handles plaintext inside its process. Allow only trusted local hosts and clients.

An early synthetic replay was interrupted by a blocked Microsoft telemetry request. No audio content was established in that request. The package now sets ORT_DISABLE_TELEMETRY before importing ONNX Runtime and also disables the platform telemetry API, opts out of Hugging Face telemetry and sets DO_NOT_TRACK. The longer synthetic replay then completed twice. Direct candidate processing has no cloud recording destination. Local application checks cannot prove that every dependency or deployment service is offline. Restrict egress at the host and confirm with authorised monitoring before any real capture. See [ONNX Runtime privacy](https://github.com/microsoft/onnxruntime/blob/main/docs/Privacy.md).

## Opt-in speech screening in revision 2

The default edge is acoustic-only. Local ASR (`--semantic-model` or `CG_EDGE_ASR`) processes bounded voiced windows on the edge itself (including ordinary speech), off by default. This is expanded local data processing and requires explicit approval and consent before real capture. Text stays in RAM; only phrase-matched utterance audio, at most six seconds, crosses private mutual-TLS MQTT. Candidate packet never includes transcripts. Server rechecks locally; only if accepted does it request the exact frozen context, at most eight seconds before the utterance plus the utterance with up to one second trailing quiet. Adjacent routine words may therefore be included in confirmed evidence: this is a deliberate minimisation/interpretability trade-off, not routine streaming. Accepted text and audio are retained only according to existing encrypted evidence controls. Acoustic evidence may include adjacent speech from the RAM ring. No guaranteed memory zeroing, no continuous transmission, no cloud inference. Block outbound network after public setup. Inference deadlines and child-process recycling reduce native model hangs but do not guarantee recovery under OS/hardware failure. Kernel buffers, swap/crash dumps and physical compromise remain residual risks. Confirm no external audio egress with independent device/network audit.
