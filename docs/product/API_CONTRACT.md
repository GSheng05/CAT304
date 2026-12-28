# Shared API contract · SEC-01 and API-01

## Existing executable contract

Authority is [secure.py](../../classguard/secure.py) and the [React client](../../dashboard/src/api.js). Paths below use /api unless stated. JSON requests, same origin, HttpOnly SameSite Strict session, Secure on HTTPS, eight-hour lifetime. Host, scheme and Origin checks apply. Login is limited after 15 recent failures in a process-wide minute window. No-store responses. Never persist a session token in browser storage.

| Method and path | Inputs | Response and permission |
|---|---|---|
| POST /login, POST /logout | JSON username/password for login | Actor {username,role} and cookie, logout 204 and clear cookie |
| GET /me | session | Actor |
| GET /monitor | optional after ≥0 | {ids,more,status}, initial latest 100, ascending catch-up pages of ≤100 after cursor |
| GET /incidents | q, category, level, outcome, start, end, sort, limit, offset | Staff {notes,total}, metadata search on category/device/id, note payloads currently include decrypted details |
| GET /notes | — | Staff {notes,status}, latest retained feed, never historical totals |
| GET /notes/{id}, /notes/{id}/history | id | Staff Note, or {entries:[{at,username,action}]} newest 50 reviews |
| GET /notes/{id}/audio | id | Staff audio/wav, attributed access |
| PUT /notes/{id}/review/{outcome} | real, harmless, unsure and optional revision query | Staff updated Note, stale revision 409. Always send observed revision from UI |
| DELETE /notes/{id} | id | Admin 204, refresh |
| GET /analytics | start, end | Staff {start,end,groups:[{category,level,outcome,day,n}]} UTC day buckets |
| GET /audit | q, actor_name, action, start, end, limit, offset | Admin {entries:[{at,username,action,note_id}],total} |
| GET, PUT /settings | PUT {retention_days:1..365,min_level:review or high} | Admin policy, shorter retention can purge immediately, lengthening never restores |
| WS /ws (no /api) | same-origin session, revalidated | refresh or status messages, HTTP monitor reconciliation, invalid session closes 1008 |

Unix seconds, start inclusive and end exclusive for incidents and analytics. Page limit 1–100, default 25 incidents or 50 audit, offset ≥0. Search/category/action ≤100 chars, actor_name ≤64. Sort newest/oldest/priority. Outcomes pending, real, harmless, unsure, unresolved, reviewed. Unset filter is empty string. Note includes id, happened_at, device, level, category, outcome (nullable), expires_at, review_by, reviewed_at, revision and available details such as summary, reason, source, sounds and transcript. No embedded audio. Status includes mode, broker, database, verifier, edge, last heartbeat, error and counters. Treat absent fields as unknown. Failures include 401 session/login, 403 role/origin, 404 unavailable, 409 conflict, 415 content type, 422 validation, 429 throttle. A failed read must not render empty success.

## Target contract proposals · coordinate before implementation

Person 2 owns account handlers in **classguard/accounts.py**. Register the router inside create_app **before app.mount()**. Agree the integration hunk with the secure.py owner. Reuse cookie, actor, validation and transaction primitives. Keep existing routes until clients migrate. These /api/v2 examples are proposals, not implemented URLs. All require [server permission checks](ROLE_PERMISSIONS.md).

| Resource and example operations | Request fields → response |
|---|---|
| POST /school-applications, scoped GET /school-applications/{id}/status | school and principal contact → opaque receipt, pending, created_at. Require applicant proof |
| GET /schools, POST /school-applications/{id}/decision, POST /activations | decision, reason, revision or activation proof → scoped status, effective_at. Approval precedes activation |
| POST /invitations, POST /invitations/accept | recipient, expiry or secret + registration details → invitation metadata or teacher. Never return digest or expose token in logs |
| GET/PATCH /me, POST /me/password, PATCH /people/{id}/state | allowed profile fields, current/new password or state + revision → safe actor/status. Revoke sessions on deactivation |
| GET/POST/PATCH /buildings, /classrooms, /assignments | scoped parent, name, optional floor, staff and validity → ID, scope and revision. Mutations of existing records use /{id} |
| GET/POST /sensor-requests, POST /sensor-requests/{id}/decision or /installation | classroom, decision/reason or device and installation details → request, state, history, device binding |
| GET/POST/PATCH /devices, GET /devices/{id}/health | inventory identity, location and revision → assignment, telemetry timestamp, source and state |
| GET /incidents, GET /incidents/{id}, GET /incidents/{id}/audio | authorised filters → minimal summary page, separately gated detail and WAV |
| POST /incidents/{id}/actions | action, expected_revision, optional assignee, note, outcome → updated case, timeline and revision |
| GET /notifications, PATCH /notifications/{id} | cursor or read flag → scoped entries, unread count and safe target |
| GET /analytics, /reports, /exports, /audit, /system | range, scope, filters, permitted format → dated groups, report, CSV/optional PDF, event page or diagnostics |

Proposed list shape {items,total,limit,offset} with stable tie-breaks and maximum 100. Use consistent ID types and documented timezones. New error shape {code,message,field_errors,request_id} excludes secrets and sensitive values. 201 create, 200 read/update, 204 no body. Use 409 for stale or invalid transitions, 422 for invalid relationships, 429 for rate limits, 503 for unavailable services. On conflict reload and ask for a fresh decision. Deny or conceal out-of-scope IDs consistently.

Derive scope from trusted session and source bindings, including WebSocket routing, monitor cursors and report queries. Use atomic transitions, idempotent delivery keys and audited mutations. Never put raw invitation secrets in analytics, URL query logs or audit. Preserve MQTT payload limits and backward compatibility. Approve namespace, ownership, payload fixtures, migration order and typed client error cases before shared edits.
