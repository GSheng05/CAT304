# Acceptance and evidence register

D14 regression gates for SEC-01, SNS-01 and REL-01 include zero active legacy sessions after first import, denied school decisions while suspended, zero unassigned teacher alerts, one former-school audit row per unlink, no history transfer, rejection of late evidence, and a single stored incident after broker restart and duplicate evidence. Follow [the runbook](../SCHOOL-UPGRADE.md) and record blocked checks separately.

These are release conditions, not claims of completion. Pair each ID with its [status and dependencies](PRODUCT_SPEC.md) and [implementation/evidence record](PROGRESS.md). Use isolated synthetic fixtures, two independent schools, at least two rooms per school, assigned and unassigned staff, inactive identities, varied timestamps and expired evidence. Exercise allowed and denied operations via API and UI, including bookmarked URLs and reconnects. Never use real student data to populate tests.

| ID | Minimum evidence for acceptance |
|---|---|
| AUD-01 | Both tip SHAs, merge base, unique counts, changed paths, integration result, regression results and unresolved failures recorded. No main write. |
| SRC-01 | All P1–20 and U1–9 mapped, precedence recorded, no missing register or acceptance IDs. |
| GOV-01 | Ten required paths tracked, links resolve, reading and closing instructions present, changes restricted to requested documents after integration. |
| UX-01 | Review sitemap against exact role section labels/order, token samples and shared controls. No persistent global sidebar. Verify mobile reachability, loading, empty, error and restricted variants. |
| UX-02 | Review 6 named desktop and 6 mobile high-fidelity artifacts using realistic structures. Record revision, reviewer, date and explicit approval before broad UI implementation. |
| SEC-01 | Exercise every matrix row allowed and denied. Verify password protection, origin checks, session expiry, sign-out, throttling and role change across HTTP and live subscriptions. No secret or evidence in logs. |
| ORG-01 | With two schools verify zero unauthorised rows, counts, audio, exports, alerts or subscription events. Reject mismatched building/class/device parents and preserve historical scope after reassignment. Reconcile migrated records and restored backup. |
| API-01 | Contract fixtures pass for all consumers, bounded lists, invalid inputs, stale revisions, duplicate writes, forbidden resources and unavailable service. Prove account routes resolve before static mount. |
| WEB-01 | Follow every public destination and CTA to its intended page or result. Verify content against actual capability, zero private records, unsupported safety claims, invented customers or unlabelled fixtures. |
| ACC-01 | CLI-only first Operator, school and principal pending, approve → activate or reject. Prove all pending, rejected, suspended and deactivated states block protected information. Verify audited decisions, login and registration rate limits and safe feedback. |
| INVITE-01 | Only authorised Principal issues invitation. Accept once, reject invalid, expired, concurrent reuse and wrong-school cases. Verify only hash persisted, throttling, profile changes, password verification and teacher deactivation invalidating HTTP and WS sessions. |
| OPS-01 | Exercise approval queue, school/account status, platform summaries, inventory, installation queue, diagnostics, audit, notifications and profile. Verify default sensitive denial and grant, expiry, revocation and access audit. |
| PRI-01 | Manage own campus, teacher lifecycle and assignments, requests, incident assignment/escalation, school settings, reports, notifications and scoped audit. No actions or data from the second school. |
| TEA-01 | From a phone-sized screen reach assigned rooms, device status, alerts, review, allowed notes/resolution, requests/history and account settings. Removed assignment promptly loses access. |
| BLD-01 | Create, list, search, filter and edit buildings/classes. Reject invalid ancestry and duplicate assignments. Only assigned staff gain classroom access. |
| SNS-01 | Teacher submits, Principal rejects or approves, Operator installs only approved items. Concurrent duplicate installation produces one binding. Verify responsible users, dates, reason, location, history and matching table/detail state. |
| TEL-01 | Independently induce current, stale, missing, degraded, maintenance and unassigned states. Match source timestamps and approved thresholds. An inventory row alone cannot produce online status. |
| CAM-01 | Drill through building/floor/room to correct sensors and permitted active incidents. Validate grid with absent floor plans, unknown floors and zero devices. Verify keyboard and mobile return path. |
| DET-01 | Run existing acoustic, speech, distress, mixed sound/word, worker, MQTT and replay tests. Confirm ordinary audio stays local and evidence matches candidate slice. No lost high escalation or duplicate record for retried event ID. |
| INV-01 | Verify all search, filter, date, sort, pagination and detail paths. Play and seek authorised audio, compare waveform to decoded samples, handle denial/expiry/playback error, review real/harmless/unsure. Two writers produce a conflict and visible reload path. |
| DAT-01 | Test protected detail and WAV, wrong-key failure, permission checks, immediate shorter retention, no resurrection, confirmed deletion, audit attribution and no sensitive audit content. |
| CASE-01 | Trace detected, verified, acknowledged, under review and resolved times. Test escalation, assignment, notes, false positive and dismissal paths. Invalid transitions produce no side effects. AI verdict never counts as human confirmation. |
| ANA-01 | Reconcile scope, date boundaries and all defined metrics to known fixtures with >100 rows. Test pending plus unsure, comparisons, missing durations, no observations, genuine zero and unavailable service separately. |
| REP-01 | Match CSV incident rows, counts, filters and period to authorised UI data. Check sensitive field exclusion, safe cell handling, no cross-school output and recorded export action. |
| PDF-01 | Where approved, inspect rendered page breaks, headings, units, timezone and totals against CSV. Otherwise record explicit deferral. |
| REL-01 | Exercise broker and DB restart, stalled inference and monitor, capture gaps, backlog, retries and stale heartbeat. Verify live, replaying, complete, degraded, offline and unknown indicators, current faults versus historical counts and recovery without silence as safety. |
| NTF-01 | For each product event type replay twice. One in-app entry per eligible recipient, correct unread counts across reload, mark read/unread, safe links, no sensitive desktop text. Notification reads do not acknowledge incidents. |
| MSG-01 | Disabled by default. Require configured test delivery, failure and retry evidence, recipient and redaction checks before enabling. |
| POL-01 | Inventory every page and visible control by role and state. Exercise keyboard-only, date consistency, validation and confirmation, responsive use and recovery. No dead control, misleading success, clipped primary action or unintended page overflow. |
| VAL-01 | Run all current tests, API, lint/build, both demos and 12-step rehearsal below. Report regressions and exact environments. No open critical failure silently accepted. |
| DOC-01 | Trace requirements to paths, SHAs, tests, screenshots and limitations. Review onboarding, setup, ERD, architecture, contracts, roles, security, demo, release notes and changelog against a clean installation. |
| HW-01 | Separate device evidence with model, version, microphone, event correlation, CPU/GPU/RAM, temperatures, power, sustained load, network recovery and handset trust. No field claim from software replay. |

## Visual and integration checks

Review actual browser captures for each major page at 1440×900, 1366×768, 768×1024, 360×740 and 390×844. Include keyboard, visible focus, dismissal, back navigation, long names, many rows and empty/error views. Proposed acceptance targets are 4.5:1 normal text, 3:1 large text and control boundaries, touch targets 44×44 CSS px where practical. Restrict wide scrolling to labelled data regions. Document any exceptions. Validate time labels and contrast on the rendered backgrounds.

For each phase run relevant tests plus existing regression suites after integration. Use [setup](../../README.md), [test register](../../TESTING.md) and the exact [Phase 0 commands](PROGRESS.md). Before release include synthetic acoustic and semantic checks, a 30–60 min software soak with dropped/skipped work and resource usage, and onset-to-visible p50/p95/max under controlled load against the existing under-ten-second objective. Record failures, disjoint evaluation splits, precision/recall/F1, false positives and negative hours. Keep physical tests separate.

## Isolated demonstration rehearsal

1. Visit the public site as a new school.
2. Register school and pending principal.
3. Review and approve as Operator.
4. Activate Principal, sign in and create buildings and classrooms.
5. Invite a Teacher.
6. Accept once, register and assign a classroom.
7. Request a sensor as Teacher.
8. Approve as Principal.
9. Install and assign as Operator.
10. Receive real pipeline output or an explicitly labelled simulation.
11. Authorised staff investigate, acknowledge, review and resolve.
12. Generate and reconcile the school safety report.

Repeat rejection and recovery branches separately. Keep disposable accounts, seeded data, storage and device identities isolated from live operation. Label seeded UI, generated inference and physical input distinctly.

## Review 02 contract checks

Only the UX preview checks can be exercised now. The following are proposed future integration tests pending team-confirmed v2. Use two schools, two teachers with disjoint room memberships, an Operator, inactive identities and separate sessions. Run against a disposable database. Never treat simulated UI states as server evidence.

| Parent ID | Required evidence |
|---|---|
| API-01 | Compare each of 21 v1 operations and any approved additions with Person 3 fixtures. Verify method, path, fields, nullable IDs, timestamps, named collections, paging defaults and error cases. Demonstrate existing /me, 204, detail, empty 403/422 and 401 expiry handling. Test any approved migration in both client generations. |
| SEC-01, ORG-01 | For every protected operation test allowed role, absent/revoked session, wrong role, blocked school and foreign ID. Expect agreed 401/403 and indistinguishable 404 for foreign/missing IDs. Confirm no cross-scope rows, counts, events, audio or writes, including forged role/tenant fields and linked resources. Test CSRF and agreed login, registration and invitation limits with 429 feedback and recovery. |
| ACC-01 | Register pending school and Principal. Verify narrow status proof, rejected list filter, no public ID access, approval before activation and denial while pending/rejected/suspended. Test valid and forbidden school transitions, reason validation, attribution, rollback and session invalidation. |
| INVITE-01 | Check expiry bounds, hash-only persistence, no token in logs/list, revoked/expired/used failures and concurrent redemption yielding one account. Verify password minimum and current-password check. Deactivate with active HTTP and WebSocket sessions, reactivate and require fresh login. |
| BLD-01, CAM-01 | Names alone confer no access. Replace assignments with a mixed-tenant room set and verify zero partial writes. Remove a room and verify its parents, telemetry, history and notifications disappear from Teacher scope where no other access remains. |
| SNS-01, TEL-01 | Reject unassigned requests, duplicate open requests, self-approval, rejected installation, invalid device and wrong-room binding. Race two installs for one device. Require one success and no partial change on failure. Check separate approver and installer times and actors, decided_by compatibility, unknown before heartbeat and correct offline recovery. |
| VAL-01 | Register → approve → activate → create building and room → invite → accept → assign → Teacher requests → Principal approves → Operator installs. Reconcile list/detail, audit, scoped notifications and redacted logs at each step. Repeat with rejection and retries. |
| UX-01, UX-02 | Simulate acceptance without rooms, active school awaiting Principal activation, rejection reason, installation without heartbeat and unchanged online count. Re-submit affected previews for explicit review. |
