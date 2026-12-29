# Product architecture and data boundaries

D15 adds fragment-based React role workspaces and four restricted read projections in the existing FastAPI application. Operator never starts the staff feed. The schema, inference pipeline and transport stay unchanged.

Read [engineering architecture](../../ARCHITECTURE.md), [security](../SECURITY.md), [hardware](../../HARDWARE-HANDOFF.md) and [engineering decisions](../../DECISIONS.md) alongside this delta. Baseline is recorded in [progress](PROGRESS.md).

## Existing system · DET-01, SEC-01, DAT-01, REL-01

```mermaid
flowchart TD
  A[Mic or approved WAV] --> B[Jetson edge: volatile PCM ring]
  B --> C[Acoustic gate]
  B --> D[Optional speech gate]
  C --> E[Private mTLS MQTT]
  D --> E
  E <--> F[Laptop verifier and policy]
  F --> G[(Local PostgreSQL)]
  G <--> H[FastAPI and WebSocket]
  H <--> I[Authenticated staff browser]
  F --> J[Evidence request via broker]
  J --> B
```

The diagram shows logical flows. All network traffic between edge and verifier uses the paired broker. A matching request releases the frozen context via the broker. Candidate rejection or expiry releases pending memory. The broker terminates TLS and must be trusted. Maintain the 30–60 second ring, bounded queues, loss counters, worker deadlines, reconnect and event deduplication. Protect against swap and dumps. No routine classroom audio upload or persistent transcript stream.

Silero ONNX CPU and YAMNet LiteRT CPU screen 16 kHz mono PCM16. Optional local Whisper screens bounded speech. The laptop rechecks candidates with Whisper Small and rules in operational local mode. Keep CPU default and existing auto/cuda safeguards. Distress ≥0.20 can trigger review, while nearby sound ≥0.10 may be shown with a phrase. These uncalibrated scores serve different purposes. Preserve stronger rules and the possibility of a later high alert following an early review. Evaluate correlation before introducing merge logic. Never collapse separate rooms or suppress escalation.

## Physical schema today

[Integrated ERD](../figures/08-erd.svg) reflects software b8b507e. School owns buildings, rooms belong to buildings and devices have a nullable room. cg_teacher_rooms holds explicit grants. cg_invites stores digests. cg_sensor_requests tracks decision and installation timestamps with no device foreign key. cg_notes retains the original school and room. Audit references survive deletion without foreign keys. Telegram links and delivery queue are optional. No parallel identities or new tables were added on selina. Before inference pin the room1 placement and recheck it under a device row lock before writing. See [transfer precautions](../SCHOOL-UPGRADE.md).

| Entity | Relationships and constraints |
|---|---|
| cg_schools | status, retention and severity policy, Telegram mode |
| cg_buildings, cg_rooms | names unique inside their parent, optional floor |
| cg_devices | unique name, status, last_seen, nullable room |
| cg_teacher_rooms | composite username and room key |
| cg_invites | token digest, school, email, expiry and usage |
| cg_sensor_requests | room, requester, decision actor, status and timestamps |
| cg_telegram, cg_telegram_queue | username to chat binding and note, username, kind key |

Core records

| Entity | Relationships and constraints |
|---|---|
| cg_users | username PK, salt/hash and role principal, teacher or operator, school_id, account status, optional unique email |
| cg_sessions | digest PK, user FK with cascading deletion, expiry |
| cg_settings | singleton retention, level and key check |
| cg_seen | event ID PK retained separately for replay suppression |
| cg_notes | identity PK, unique seen event FK, time, device, expiry, level, category, outcome, reviewer, review time, revision, separately sealed details and WAV |
| cg_audit | identity PK, time, username, action and optional numeric note reference retained after deletion, mutation trigger |

See [schema](../../classguard/schema.sql) and [store](../../classguard/secure.py). Metadata remains queryable. AES-256-GCM binds ciphertext to record and payload purpose using an externally held key. Logical expiry does not establish erasure of backups. Restrict runtime grants, run owner migrations separately and verify the key marker before service. Keep existing dashboard migration and category backfill instructions.

## Proposed evolution · ORG-01, API-01

Candidate model for review only. School → Building → Classroom → Sensor is mandatory. Floor is an optional grouping within a building. Campus denotes the school explorer. Propose time-bounded device assignments. A staff identity has explicit memberships with role, scope, validity and revocation. Bind each incident to its trusted source and scope at event time. Reassignment must not retroactively expose past evidence. Scope policy, audit, monitors, analytics, notifications, subscriptions, caches and background work together. Preserve historical review authorship. Choose tenancy and identity keys before DDL.

The current literal room1 in wire.py, verification_server.py and broker ACLs, one paired certificate identity per side, singleton settings and process-wide status cannot establish multi-school isolation. Plan trusted certificate-to-device binding, least-privilege topics, per-source health and scope-aware replay keys together. Reject unmapped sources. Document how the edge and laptop handle mixed versions. No public site should proxy private evidence or broker traffic.

Before migration inventory rows and grants, obtain a protected backup, stage additive schema changes, backfill only verified mappings, quarantine ambiguous records, reconcile counts and decryption, test isolation and restore, then cut over with a documented rollback. Avoid changing existing ciphertext bindings without an explicit key migration. No tenancy scheme, infrastructure service or schema change is approved here.

## Target logical ERD · proposed implementation of mandatory relationships

```mermaid
erDiagram
  SCHOOL ||--o{ BUILDING : contains
  BUILDING ||--o{ CLASSROOM : contains
  SCHOOL ||--o{ MEMBERSHIP : scopes
  USER ||--o{ MEMBERSHIP : holds
  USER ||--o{ SESSION : starts
  SCHOOL ||--o{ INVITATION : issues
  MEMBERSHIP ||--o{ STAFF_ASSIGNMENT : receives
  CLASSROOM ||--o{ STAFF_ASSIGNMENT : authorises
  CLASSROOM ||--o{ SENSOR_REQUEST : requests
  SENSOR_REQUEST ||--o{ REQUEST_EVENT : records
  SENSOR_REQUEST ||--o| INSTALLATION : fulfils
  SENSOR ||--o{ INSTALLATION : binds
  CLASSROOM ||--o{ INSTALLATION : hosts
  SENSOR ||--o{ HEALTH_SAMPLE : reports
  INSTALLATION ||--o{ INCIDENT : locates
  INCIDENT ||--o{ CASE_EVENT : tracks
  INCIDENT ||--o| EVIDENCE : protects
  USER ||--o{ NOTIFICATION : receives
```

- School application links pending school and principal. Keep decision, actor, timestamp and reason. Membership and school states are independent. Invitation holds school, inviter, intended recipient, token hash, expiry and redemption time. Consume once transactionally. Rate-limit issue and acceptance. Enforce password hashing and authenticated changes.
- Validate parentage server-side with tenant-consistent keys. Unique device identity and one active installation per device. Record installation time, operator, location, verified device identity and request. Separate inventory/maintenance from observed connectivity. Record fresh/unknown explicitly. Never infer availability from assignment.
- Preserve candidate and verification timestamps separately from staff actions. Rejected audio remains volatile. Give accepted cases a revision, assignee and status. Timeline links actor, action, time, reason, outcome and protected notes. Keep private content out of general audit and logs. Protect sensitive note text and define its deletion policy before writing it.
- Scope audit and policy records explicitly. Notification uniqueness per recipient, event and type. Store read state separately. Enforce authorisation on opening a target after reassignment. Reports and exports use the same permitted population as lists. Minimise export contents and protect temporary files. External delivery stays disabled unless configured and tested.

## Accounts integration review · pending v2

The [draft inventory](API_CONTRACT.md) describes a future boundary within the existing application. Person 2 owns accounts.py. Coordinate the single pre-mount registration and shared session dependency with the secure.py owner, schema and grants with Person 1, and fixtures with Person 3. Keep cg_users usernames and audit attribution readable across any stable-ID migration. A draft room maps to the logical CLASSROOM, and device to SENSOR. No second classroom, device, authentication or incident store.

| Transaction boundary | Invariant and producer |
|---|---|
| School and Principal | Create both pending together. Keep a decision history linked to the Operator, timestamp and reason. Track Principal activation separately. Invalidate users’ sessions and stop scoped delivery on suspension. |
| Invitation and membership | Bind school, intended recipient and expiry to a unique hash. Recheck revocation and school eligibility on consumption. Account creation and single use succeed together. Resolve authorised room membership independently. |
| Staff and rooms | Tenant-consistent foreign keys, stable staff identity and distinct assignment intervals. Replace all validated room_ids or none. Re-evaluate sessions, caches, subscriptions and notification targets. |
| Request and installation | Enforce one open request per room and unique active device binding under concurrency. Preserve decision and installation events independently. Resolve device_name against trusted inventory. A new binding starts with unknown connectivity until a relevant fresh heartbeat. Never reuse prior placement health. |

Account workflows emit scoped administrative audit and notification events only on successful changes, with stable event IDs for retry. Coordinate failure logging separately. The audit owner sets query and retention policy. The notification owner handles deduplication and read state. Device/MQTT supplies real identity and health. Incident owners retain actions and evidence. Reporting owns aggregates and exports. Share only validated scope and necessary identifiers. Confirm these boundaries before allocating work. No new service or migration is authorised.

## Migration review · software b8b507e, outside selina

The candidate schools migration assumes one default school, a Main Building and room1, recasts admin as principal and assigns legacy teachers to the default room. Those assumptions require an explicit owner-reviewed mapping before cutover. Reconcile unmapped devices and sessions, preserve encrypted data and test rollback on disposable copies. Keep external messaging and the fixed-password test launcher outside normal operation. No approval for external audio transfer.
