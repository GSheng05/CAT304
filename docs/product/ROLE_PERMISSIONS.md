# Role and permission contract

D15 supersedes the API-only portal note. Active Operator has a dedicated portal with bounded platform metadata and no incident feed. Campus reads require an active school and current room grants for teachers. See [API contract](API_CONTRACT.md).

## Integrated authority · D14

The [schema](../../classguard/schema.sql) converts legacy admin to principal. Confirm identities before migration. Operator has no school and cannot monitor, access recordings, review or use school settings. Operator manages schools, lists deployments, installs and unlinks. Principal manages invitations, staff room grants, rooms, sensor decisions, retention, review, deletion and audit in their own active school. Teacher sees assigned rooms, requests devices there and reviews assigned incidents. No room means no alerts. Teacher request history currently filters by requester and school, so former room metadata remains a Person 2 gap. A suspended school loses monitoring and sensor decisions, including on an open socket upon revalidation. Session revocation on suspension is still pending. A pending identity can inspect its status. Self-profile routes need separate policy review.

The dashboard accepts active principals and teachers. Operator workflows remain API only. Unscoped legacy users may monitor only when no schools exist. Keep standalone demos isolated. The following target matrix and draft conflicts describe requirements outside current coverage.

## Target authorisation matrix · SEC-01, ORG-01

Apply on the server and reflect in UI. A = active account for self, O = authorised platform operations with minimal metadata, S = own school only, C = current authorised classrooms only, R = own requests, T = valid token only, G = separate explicit restricted grant and audit required, ? = unresolved and denied until approved, — = deny. Public includes users without a session. Public information and sign-in remain reachable to all. A separate grant never expands the actor’s school/class scope except a specific authorised Operator exception. This matrix defines the future minimum. No existing API starts accepting new roles in Phase 0.

| Action | Public | Operator | Principal | Teacher |
|---|---|---|---|---|
| Public information, contact, sign-in | Yes | Yes | Yes | Yes |
| Register pending school + principal | Yes | — | — | — |
| Check application status / principal activation | T | O status only | A status | — |
| Accept teacher invitation | T | — | — | — |
| First Operator bootstrap | — | — | — | — |
| Profile edit, password change, sign out | — | A | A | A |
| List/manage registered schools, approve/reject applications | — | O | — | — |
| Edit school information and settings | — | — | S | — |
| View campus hierarchy | — | O installation only | S | C |
| Create/edit buildings and classrooms | — | — | S | — |
| Invite, manage, activate/deactivate teachers | — | — | S | — |
| Assign staff to classrooms | — | — | S | — |
| Submit sensor request | — | — | — | C |
| Read requests, decisions and history | — | O approved deployments | S | R within C |
| Approve or reject sensor requests | — | — | S | — |
| Inventory, register, install, assign sensors | — | O | — | — |
| Read sensor status | — | O | S | C |
| Platform diagnostics and operational statistics | — | O | — | — |
| Alert oversight: counts, type, priority, time, room, review result, response time (D17) | — | O, audited | S | C |
| Incident list, detail, location, timeline and alerts | — | G | S | C |
| Sensitive audio, quotes, transcripts, waveform | — | G | S + G | C + G |
| Acknowledge and review, classify false positive | — | — | S | C |
| Add notes, resolve | — | — | S | C + G |
| Assign, escalate to authorised staff | — | — | S | ? |
| Dismiss, reopen, permanently delete | — | — | ? | ? |
| Incident analytics, export and school reports | — | — | S | — |
| Platform audit / school audit | — | O platform | S school | — |
| Notification history and read/unread | — | A within O | A within S | A within C or R |
| Change retention and detection thresholds | — | ? | ? | — |
| Provision new Operator after bootstrap / suspend school | — | ? | — | — |
| Broker and evidence keys, raw device publishing | — | — | — | — |

First Operator is provisioned only through a controlled terminal command with audited attribution. Never offer a public role picker. Keep existing admin-only destructive and policy operations restricted until migration authority is approved. School administration alone does not imply key custody.

**Decision order.** Validate origin/session, current account and school state, active role, resource ancestry and assignment, permitted action, evidence grant and expiry, then revision. Recheck on linked resources, aggregates, exports, notification targets and WebSocket delivery. Revoke stale sessions and clear cached content on deactivation or loss of scope. Pending, rejected, suspended and deactivated identities receive only appropriate status/help and sign-out, never protected data. Return non-disclosing errors. Restrict eligibility checks to verified applicants. Unknown roles deny by default.

Operator sensitive access requires separately approved purpose, named individual, school/incident, permitted fields, expiry, revocation and audit of grant/use. Do not log content. Approval authority and credential delivery remain [open](DECISIONS.md). Service principals have no staff permissions. Edge publishes only its own approved candidate, evidence and heartbeat, server alone requests and completes them.

## Draft v1 exceptions · pending v2

Use the [21-operation inventory](API_CONTRACT.md) alongside this matrix. Keep the narrower product scope for prototypes. No new grants are effective.

| Disagreement or ambiguity | Review 02 boundary | Decision required |
|---|---|---|
| Draft principal or teacher request creation | Assigned Teacher only, Principal decides. Prevent self-approval. | Confirm Principal submission and independent approver if allowed. |
| Draft Operator lists all schools’ requests | Only authorised deployment metadata for approved requests and installed history. No pending/rejected cases, teacher contact, incident content or audio. | Confirm history, requester identity redaction and any wider administrative visibility. |
| Draft Operator can suspend | No suspension or restoration control. Reject protected access while suspended. | Confirm actor, transitions, reasons and Principal activation proof. |
| Acceptance returns active Teacher and room_id | Registration alone grants zero rooms. Only a validated Principal assignment grants access. | Confirm preassignment or preference, nullability and assignment revocation behaviour. |
| Signed-in profile versus blocked account | Active self only. Status-only proof confers no profile, monitoring or school listing access. | Agree status channel, expiry and Operator school representation. |
| School active versus Principal active | Approval updates the school. The Principal still needs separate activation. | Confirm activation interface with authentication owner. |

A Teacher loses visibility of a request when the associated room leaves their scope, even if they submitted it. Filter building parents, counts and search results accordingly. Principals may reactivate their own school’s teachers under the target policy, without restoring prior sessions. All protected operations require both current membership and an eligible school where applicable.

## Historical transitional UI · D13 superseded by D14

Only current unscoped teacher/admin sessions enter the existing production workspace. Unsupported roles, pending, inactive, rejected or suspended accounts and school-scoped responses receive a status and sign-out screen. This is a client compatibility guard. It adds no server permissions. The loopback simulation is separate and has no staff identity. Keep it confined to disposable local demonstrations.
