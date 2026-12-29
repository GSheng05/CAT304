# Shared API contract · SEC-01 and API-01

## Additive reads · D15

Keep the existing account router, names, session checks and response envelopes. The following paths are implemented on selina. Document review proposals remain unconfirmed.

| GET path | Authorisation and output |
|---|---|
| /api/platform/alerts?days= | Active Operator only. schools (active and suspended, up to 200) with total, high, unreviewed, responded, response_seconds (median) and latest. No incident content. |
| /api/platform/alerts/{school_id}?days=&limit=&offset= | Active Operator only. school, total and alerts with id, category, level, happened_at, outcome, response_seconds, building and room. Never recordings, words, sounds or staff names. Audited against the school, at most once per 10 minutes. |
| /api/platform/devices | Active Operator only. devices contains up to 200 devices with name, status, room_id, room, building, school and nullable last_seen. |
| /api/platform/system | Active Operator only. database, broker, verifier, degraded and queue_depth only. Unknown values can be null. |
| /api/platform/audit | Active Operator only. entries contains the latest 100 school registration, decision, request transition and unlink events. Excludes incidents and invitation events. |
| /api/campus | Active Principal or Teacher. Up to 200 rooms in school, restricted by assignment for teachers. id, name, floor, building_name, school_name, devices (active bindings) and attention (up to five latest retained unresolved IDs). Recheck access on every incident read. |

These bounded lists are partial views. No new mutations, tables, certificate identities or external messages.

## Existing executable contract

Authority is [secure.py](../../classguard/secure.py) and the [React client](../../dashboard/src/api.js). Paths below use /api unless stated. JSON requests, same origin, HttpOnly SameSite Strict session, Secure on HTTPS, eight-hour lifetime. Host, scheme and Origin checks apply. Login is limited after 15 recent failures in a process-wide minute window. No-store responses. Never persist a session token in browser storage.

| Method and path | Inputs | Response and permission |
|---|---|---|
| POST /login, POST /logout | JSON username/password for login | Actor {username,role,school_id,status,school_status} and cookie, logout 204 and clear cookie |
| GET /me | session | Actor |
| GET /monitor | optional after ≥0 | {ids,more,status}, initial latest 100, ascending catch-up pages of ≤100 after cursor |
| GET /incidents | q, category, level, outcome, start, end, sort, limit, offset | Staff {notes,total}, metadata search on category/device/id, note payloads currently include decrypted details |
| GET /notes | — | Staff {notes,status}, latest retained feed, never historical totals |
| GET /notes/{id}, /notes/{id}/history | id | Staff Note, or {entries:[{at,username,action}]} newest 50 reviews |
| GET /notes/{id}/audio | id | Staff audio/wav, attributed access |
| PUT /notes/{id}/review/{outcome} | real, harmless, unsure and optional revision query | Staff updated Note, stale revision 409. Always send observed revision from UI |
| DELETE /notes/{id} | id | Principal 204, refresh |
| GET /analytics | start, end, optional day_offset_minutes (−720 to 840, default 0) | Staff {start,end,groups:[{category,level,outcome,day,n}]}. `day` is the Unix timestamp at the start of the day in the requested fixed offset. |
| GET /audit | q, actor_name, action, start, end, limit, offset | Principal {entries:[{at,username,action,note_id}],total} |
| GET, PUT /settings | PUT {retention_days:1..365,min_level:review or high} | Principal policy, shorter retention can purge immediately, lengthening never restores |
| WS /ws (no /api) | same-origin session, revalidated | refresh or status messages, HTTP monitor reconciliation, invalid session closes 1008 |

Unix seconds, start inclusive and end exclusive for incidents and analytics. Page limit 1–100, default 25 incidents or 50 audit, offset ≥0. Search/category/action ≤100 chars, actor_name ≤64. Sort newest/oldest/priority. Outcomes pending, real, harmless, unsure, unresolved, reviewed. Unset filter is empty string. Note includes id, happened_at, device, level, category, outcome (nullable), expires_at, review_by, reviewed_at, revision and available details such as summary, reason, source, sounds and transcript. No embedded audio. Status includes mode, broker, database, verifier, edge, last heartbeat, error and counters. Treat absent fields as unknown. Failures include 401 session/login, 403 role/origin, 404 unavailable, 409 conflict, 415 content type, 422 validation, 429 throttle. A failed read must not render empty success.

## Other modules · earlier design candidates only

These relative examples belong to the incident, notification and reporting owners. The proposed /api/v2 namespace has no approval. Existing routes above remain authoritative. Confirm any paging and error changes separately.

| Candidate operation | Proposed interface |
|---|---|
| GET /incidents, GET /incidents/{id}, GET /incidents/{id}/audio | authorised filters → minimal summary page, separately gated detail and WAV |
| POST /incidents/{id}/actions | action, expected_revision, optional assignee, note, outcome → updated case, timeline and revision |
| GET /notifications, PATCH /notifications/{id} | cursor or read flag → scoped entries, unread count and safe target |
| GET /analytics, /reports, /exports, /audit, /system | range, scope, filters, permitted format → dated groups, report, CSV/optional PDF, event page or diagnostics |

Derive scope from trusted session and source bindings, including WebSocket routing, monitor cursors and report queries. Use atomic transitions, idempotent delivery keys and audited mutations. Never put raw invitation secrets in analytics, URL query logs or audit. Preserve MQTT payload limits and backward compatibility. Approve namespace, ownership, payload fixtures, migration order and typed client error cases before shared edits.

## Integrated accounts · D14, 29 December 2026

Use [the merged router](../../classguard/accounts.py) under /api and its existing HttpOnly session. See [24 observed responses](../../evaluation/team-integration/accounts.json) from the restricted service role. This section supersedes earlier proposals where they describe current behaviour. No confirmed replacement API v2 document accompanied the handoff. Preserve existing verbs, enums, error details, collection wrappers and timestamp formats.

| Operation | Current behaviour |
|---|---|
| POST /schools, GET /schools, GET /schools/{id}, PUT /schools/{id}/status | Public submission. Operator listing, detail and transitions. Pending → active or rejected. Active ↔ suspended. Approval activates the pending principal. |
| POST, GET /invites and DELETE /invites/{id} | School principal. Treat id as opaque. Return raw invitation once, link /#/invite/TOKEN. Never log the token or persist it in client storage. |
| POST /invites/accept | Public redemption, 201 with null room_id. Invalid 400, used 409, expired 410, suspended school 403. Names confer no assignment. |
| GET, PUT /profile and PUT /profile/password | Session self. Wrong current password returns 401. Other sessions are not yet revoked. |
| GET /staff and PUT /staff/{username}/status or /rooms | Principal controls same-school teacher. Status active or disabled. Replace room_ids atomically, empty removes all. Unknown or foreign rooms return 404. |
| GET, POST /buildings and /rooms, PUT each /{id} | Principal manages own campus. Teachers read assigned scope only. |
| POST, GET /sensor-requests | Assigned teacher or school principal can request. Duplicate open request 409. Teacher lists personal school requests, principal school list, operator deployment list. List includes timestamps and lacks device_name. |
| PUT /sensor-requests/{id} | Requested → approved or rejected by principal. Approved → installed by operator with device_name. Suspended 403, conflicting room 409. Installation creates missing device or links inventory. PUT decided_by names installer on install, list preserves principal. |
| DELETE /devices/{name}/room | Active operator only. 200 {device_name,room_id:null}. Missing 404, already unlinked 409, wrong role 403. Clear last_seen and audit once against former school, preserve historical evidence. |
| PUT or DELETE /notes/{id}/respond | Scoped staff response or withdrawal, separate from review. See [optional phone alerts](../TELEGRAM.md) for integration. |

Staff means active principal within school or active teacher within assignment. Operator receives only the D17 oversight fields and no other incident access. No portal must infer online status from installation. Read [permissions](ROLE_PERMISSIONS.md) for scope exceptions.

## Historical accounts reconciliation · proposed changes pending team confirmation

**Review 02 is not API Contract v2.** Inputs are Person 2’s `classguard_accounts_schools_api_contract.md` (Draft v1, Stage 1) and `ClassGuard_API_Contract_Revision_Requirements.md` (§§1–7). Neither is an approved server contract. Use this inventory for design review only. Reconcile the returned v2 with Persons 1–3 and record approval before integration. Versioning a document does not create a URL prefix.

At faed1d9, no accounts.py, school tables, matching account routes or corresponding production client calls were found. The 21 operations below are **draft only**. Keep the live /api/me, login, logout, monitor, incident, settings and WebSocket interfaces intact. Retire earlier speculative school-applications, invitations, people, classrooms, PATCH /me and separate decision/installation paths from active planning. Do not create parallel resources. Activation, status proof, inventory registration and any extra endpoints need explicit decisions.

### Draft v1 compatibility inventory

Paths include /api. Braces in paths are parameters. Outputs list v1 keys. Collections retain their named array. O = authorised Operator administration, S = active Principal in own active school, C = active Teacher in currently assigned rooms of active school, A = active signed-in user for self. Apply [role restrictions and unresolved exceptions](ROLE_PERMISSIONS.md) before projecting data. All writes require attributed, redacted audit events including actor or application identity, action, target, time and result. Read permissions include filters, counts and linked records.

| Draft operation | Scope and input | Success shape to preserve |
|---|---|---|
| POST /api/schools | Public · school_name, kind, address, principal_username, principal_name, principal_email, password | 201 school{id,name,kind,status}, principal{username,role,status}, both pending |
| GET /api/schools | O · optional status, propose adding rejected to pending/active/suspended | 200 schools[{id,name,kind,address,status,created_at}] |
| PUT /api/schools/{id}/status | O · status, suspension unresolved | 200 id,status |
| POST /api/invites | S · email, expires_in_hours (default 168) | 201 id,email,role,expires_at,invite_token,invite_path once |
| GET /api/invites | S | 200 invites[{id,email,role,expires_at,used_at}] |
| DELETE /api/invites/{id} | S · revoke, preserve history | 200 deleted,id |
| POST /api/invites/accept | Valid invitation · token, username, full_name, password, building_name, room_name, floor | 201 username,role,school_id,status,room_id · unassigned representation open |
| GET /api/profile | A | 200 username,role,school_id,full_name,email,status · Operator school nullability open |
| PUT /api/profile | A · full_name,email only | 200 updated,full_name,email |
| PUT /api/profile/password | A · current_password,new_password | 200 updated |
| GET /api/staff | S · own teachers | 200 staff[{username,full_name,email,role,status,rooms:[{id,building_name,name}]}] |
| PUT /api/staff/{username}/status | S · own teacher status | 200 username,status |
| GET /api/buildings | S or C · relevant parents only | 200 buildings[{id,name}] |
| POST /api/buildings | S · name | 201 id,name |
| PUT /api/buildings/{id} | S · name | 200 id,name |
| GET /api/rooms | S or C | 200 rooms[{id,building_id,building_name,name,floor}] |
| POST /api/rooms | S · building_id,name,floor | 201 id,building_id,name,floor |
| PUT /api/rooms/{id} | S · building_id,name,floor | 200 id,building_id,name,floor |
| POST /api/sensor-requests | C · room_id, v1 also allows Principal, disputed | 201 id,room_id,status,requested_by |
| GET /api/sensor-requests | C own within assignment, S school, O deployment subset pending agreement | 200 requests[{id,school_id,school_name,room_id,building_name,room_name,requested_by,status,device_name,decided_by}] |
| PUT /api/sensor-requests/{id} | S · status approved/rejected, O · installed with device_name | 200 id,status,device_name,decided_by |

### P0 decisions required before binding a client

- **Identity.** Derive role and tenant from server session and current membership. Never trust browser role or school. Validate the entire target chain. Preserve current 12–256 character provisioning policy and password storage. Verify current password before changing it. Agree password-change revocation policy, first Operator CLI, login throttling per account and address, registration and invite issue/redemption limits, retry interval and CSRF controls with Person 1. Retain existing same-origin protections. Registration status requires narrow proof or an approved receipt. No public ID lookup.
- **Schools.** Proposed pending → active or rejected. Active school approval still requires Principal activation before access. Proposed active → suspended → active requires express authority. Rejected has no onward transition pending policy. Record created_at and decision actor/time/reason. Propose requiring a reason for rejection and suspension, optional for approval, subject to v1 status-only client migration. Deny invalid transitions atomically. Suspension invalidates sessions and blocks operations, including invitations. Reactivation requires fresh authentication.
- **Invitations.** Browser fragment `/#/invite/<token>` is distinct from the acceptance API. Clear the fragment promptly. Send token only in JSON to acceptance. Return the raw value only at creation, persist hash only. Never log tokens, passwords or evidence. Bound positive expiry with team-approved maximum. Represent pending, expired, revoked and used, with expiry, nullable use/revocation times. Check recipient, school and validity while atomically creating the account and consuming the invite. Names are preferences at most. Confirm preference versus Principal preassignment and nullable room_id before modifying fixtures. Never create a grant from typed names.
- **Staff.** Preserve username routes while agreeing stable identity keys. Principal may deactivate or reactivate own teachers only. Inactive invalidates all sessions and sockets immediately. Active again never restores them. Validate every proposed room before replacing assignments as one transaction. Re-evaluate subscriptions and permissions immediately.
- **Requests.** No deployed enum exists here. Keep Draft v1 `requested` displayed as Pending. Proposed requested → approved → installed or requested → rejected. Rejection is terminal. Prevent duplicate open requests per room and conflicting bindings. Validate approved request, inventory identity, tenant and location together. Write binding, transition, history and audit atomically. Retain decided_by as v1’s decision actor (installer on installed response). Preserve requested_by/requested_at, approved_by/approved_at or rejected_by/rejected_at, reason, installed_by/installed_at and stable device ID separately. Preserve device_name. Future events are null until they occur. Use UTC ISO 8601 for new timestamps, retain existing Unix seconds on live routes.
- **Failures.** Current FastAPI HTTP errors can return detail, validation returns empty 422 and origin checks can return empty 403. React uses status, including session-ended handling on 401. Keep these behaviours. Draft v1 uses 400 input/weak password/expired invitation, 401 absent or inactive session, 403 wrong role or blocked school with valid identity, 404 missing or outside scope, 409 duplicate or used invitation, 429 throttled. Propose 400 invalid/revoked token, 409 stale or invalid transition, Retry-After on 429 and a sanitised `{"error":{"code":"INVALID_INPUT","message":"Invalid input","fields":{}}}` where agreed. Resolve 400 versus 422 and the earlier flat code/message/field_errors/request_id proposal. Support bodyless failures. No global error conversion.

### P1 extensions for v2 review

| Candidate | Scope and boundary |
|---|---|
| GET /api/schools/{id}, GET/PUT /api/school | O metadata only for plural detail. S own details and allowlisted edits for singular form. No policy or status edit via profile. |
| GET /api/staff/{username}, PUT /api/staff/{username}/rooms | S school teacher detail and atomic room_ids replacement. Resolve empty list and conflicts. |
| GET /api/buildings/{id}, GET /api/rooms/{id} | S or C with same list scope. Room summary or separate campus projection may include authorised device and incident summaries. Unknown floor remains unspecified. |
| GET /api/sensor-requests/{id} | Same scope as list. Include separate decisions and installation history. |
| GET /api/devices and /api/devices/{id} | O inventory, S school and C assigned status projections only. Confirm registration with device owner and reuse installation mutation. Include stable ID, assignment, last_seen and observed state. |
| Optional search, filter and pagination | Preserve default named collections. The earlier items,total,limit,offset proposal with stable ordering and cap 100 needs opt-in or negotiated versioning. Never silently truncate v1 lists. |

No P1 spelling, payload or status is final. Require v2 success and failure examples, nullable fields, scope, validation, time conventions, audit and migration rules per operation, plus matching Person 3 fixtures. See [delivery sequence](IMPLEMENTATION_PLAN.md).

## 29 December · upstream compatibility observations

Read-only comparison with software at b8b507e. The live selina contract above remains unchanged. The team branch already registers Person 2’s router before the static mount, includes the draft families, school detail, staff room replacement and device unlink. Reconcile that implementation with the owners before writing any overlapping handlers. These observations do not approve v2.

| Area | Observed on software | Integration requirement |
|---|---|---|
| Identity | Actor adds status, school_id and school_status. Principal replaces admin. Operator has no incident feed. School activation also activates its pending Principal. | Keep legacy two-field sessions distinct. Do not map an Operator to Teacher or promote a local admin. Clarify activation policy before wiring registration. |
| Staff and invitations | disabled instead of inactive, expiration 1–720 hours, expired invite 410, optional preferences, room_id null on acceptance. Invite ID derived from digest, unused invite deleted on revoke. | Agree opaque IDs, audit redaction and revocation history. Do not expose digests in new clients. Preserve legacy status-only errors and allow for detail.error on that branch. |
| Sensors | requested, approved, rejected and installed. Principal creation supported. Operator list broader than deployment subset. List uses stored decision actor and update reports acting user. | Resolve self-approval, assignment loss, device binding history, actor semantics and scope with Q09. Never infer health or installation actor from list status. |

### Executed comparison · b8b507e only

[Candidate results](../../evaluation/account-journey.json) record response keys from a synthetic PostgreSQL journey using an isolated archive. All 21 draft operations and PUT staff room replacement were exercised. This is path and example coverage, not complete equivalence. The installed request list omitted device_name and returned the Principal as decided_by while the PUT returned the Operator. Do not replace either history field with the other. The candidate created a device on installation with no heartbeat. Confirm inventory validation and installer attribution before enabling controls. Expired invitations return 410. The client must distinguish current-password failure from session expiry before integrating profile/password. Keep the approved production contract unchanged until Q09.

### Historical local compatibility · d70ee9d, superseded by D14

The separate loopback simulation now identifies its existing GET /api/me 404 with X-ClassGuard-Mode set to laptop. A 404 alone shows a connection problem. The secure service is unchanged. Rebuild the simulation server and frontend together. Only the laptop view uses the limited local notes, review, delete, audio and socket interfaces. Session, monitor and local feed reads use a ten-second timeout when supported. An authenticated session carrying new school fields stays on a status screen pending an approved scoped workspace.

## D16 · Client integration notes

No new server endpoints. The React client filters the existing operator school collection with the route fragment #/schools?filter=pending (also active, suspended, rejected). It reads the existing platform system snapshot, presents missing values as unknown, and never substitutes a device assignment for connectivity. Login and sign-out use the existing HTTP-only session cookie. Fragments #/login, #/register and #/invite/TOKEN are browser destinations. Invitation links must remain private. Proposed breaking revisions remain pending.
