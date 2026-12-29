# Product decision record

28 December 2026 · supersession is scoped. Preserve the [engineering record](../../DECISIONS.md). “Mandated” refers to the user’s product brief P, premium brief U and Phase 0 instructions. No preview, future schema or new runtime permission has been approved by this record.

| ID | Status and authority | Decision and consequence |
|---|---|---|
| D01 | Mandated · Phase 0 | Upstream GSheng05/CAT304, only selina writable. Main was eight commits ahead with selina as ancestor. Fast-forward preserves all commits with no merge edits. Never write main or force-push. |
| D02 | Mandated · Phase 0 over P17/P20 | Use phases 0–7 and stop after consolidation. Insert preview phase before implementation. Existing historical phase names stay intact. |
| D03 | Mandated · U1–9 over P3 | Two-level horizontal top navigation replaces the persistent global sidebar. Allow local panels and focused split panes. Forest green on white/off-white with role-specific workflows. Exact typography/tokens await design review. |
| D04 | Mandated · U8 and Phase 0 | Require six desktop and six mobile previews and explicit design approval. Sensor Deployment is included within portal designs. No frontend rewrite authorised. |
| D05 | Mandated · P2, P5, P14 | Multi-tenant server enforcement. Only Operator, Principal and Teacher as target primary roles. No automatic promotion of legacy admin. Bootstrap Operator from terminal. Explicit, restricted and audited Operator evidence access. |
| D06 | Mandated · P2 | Person 2 account routes in classguard/accounts.py, registered inside create_app before app.mount(). Preserve other owners’ changes and agree contracts first. |
| D07 | Mandated · P2, P10–14 | Preserve Jetson edge, private MQTT, independent local Whisper verification, PostgreSQL, external keys and staff judgement. No unsolicited model rewrite or student surveillance. |
| D08 | Mandated · P10, U5 | School → Building → Classroom → Sensor. Use floor as a navigable grouping where supplied. Use a room grid without real plan data. No invented campus maps. |
| D09 | Mandated · P12–16 | Real backend data in normal operation. Separate labelled demos. In-app notifications first. External delivery and PDF conditional. Do not claim safety, compliance or field performance without evidence. |

## Open decisions

Until resolved, keep new privileges denied, unsupported operations unavailable and existing single-room deployment unchanged.

| ID | Decide with | Required before |
|---|---|---|
| Q01 | Persons 1–3 confirm path/contract owners, secure.py registration reviewer, schema migration and release sequence. No inferred name mapping. | Shared edits in Phase 2 |
| Q02 | Product/design reviewer confirms layout variants, type, focus/contrast, mobile navigation, floor metadata and approved public copy/contact. | UX-02 |
| Q03 | Account and database owners decide identity uniqueness, tenancy strategy, admin migration, activation proof, invite channel/expiry, recovery, rate limits, subsequent Operator governance and school suspension. | ORG-01, ACC-01 |
| Q04 | School and privacy owners define evidence grants, Operator exception approval, reviewer notes, dismissal/reopening, teacher escalation, export fields, deletion rights, policy owners, backup/audit retention. | Protected workflows |
| Q05 | Device and backend owners agree certificate/device binding, reassignment, offline thresholds, maintenance rules, broker compatibility and fleet health roll-up. | SNS-01, TEL-01 |
| Q06 | Incident owners decide legacy outcome mapping, escalation semantics and linking early review with later high alerts. Preserve both until reviewed. | CASE-01 |
| Q07 | Analytics owners agree school timezone, coverage and availability denominators, clock origins, small samples, PDF feasibility, external notifications and performance budgets. | Reporting and release |
| Q08 | Deployment owners approve public/private hosting separation, access boundaries, operational load targets, integration evidence, consent and field fallback. | Public launch or physical pilot |

## Design approval gate

Status **authorised under D12** for the premium direction. D10 and D11 preserve historical submissions. Contract approval remains separate.

## D10 · Phase 1 design submission · 28 December 2026

The user authorised Phase 1 only. [Review 01](phase1/README.md) at 2caf274ddaa7c8be6baef3154992b8ad6ae16563 maps the six desktop and six phone layouts, tablet checks and state inventory to UX-01 and UX-02. Reviewer, decision, decision date and requested changes are pending. **No design approval.** Record all four fields and the accepted revision here before closing Q02. Re-submit changed surfaces. Other open decisions and production permissions remain unchanged.

- Propose Inter, two horizontal levels, a menu at 760 px and below, a 1216 px content limit, compact operator rows, principal drill-downs and a teacher alert-first view. The dark review toolbar is excluded from product navigation.
- Propose #51645A for supporting text. Calculated sRGB contrast against #F5F7F5 is 5.87 to 1. White on brand is 12.03 to 1. Red, amber and green labels on their respective preview tints measure 6.55, 6.75 and 6.73 to 1. This samples colours only.
- Use room groups and a list when geometry is unavailable. Preserve unknown levels. Pair playback with a waveform derived from generated samples, separate from the illustrative transcript. Keep restricted media absent. All state is disposable and isolated from the production application.

## D11 · Review 02 submitted, decisions pending · 28 December 2026

The user authorised reconciliation of Person 2’s Stage 1 Draft v1 and the revision requirements during Phase 1. [Review 02](phase1/README.md) at 1c0793d7ff9aa297e3b8b6bdb6827689fa0a1c5e updates D10’s review artifact. Reviewer, approval, decision date and changes remain pending. No backend authorisation.

**Q09 · Awaiting team API Contract v2.** Confirm exact paths, field compatibility, client errors, rate windows, proof and activation, assignments, school transitions, Principal request creation and self-approval, Operator visibility, request history and device identity. Use the [draft inventory](API_CONTRACT.md) and [role exceptions](ROLE_PERMISSIONS.md). Receipt requires comparison, fixture review and explicit owner confirmation. Neither design approval nor the arrival of a file silently changes production permissions. Q01–Q08 remain open where applicable.

## D12 · 29 December 2026 · User authorisation

The user explicitly authorised autonomous progression beyond the design gate conditional on following the premium direction, and integration of main into selina. This supersedes the stop instructions in D02, D04 and D11 for Review 02 (1c0793d). UX-02 may proceed on this authority. Keep horizontal navigation, distinct role contexts, responsive validation and privacy requirements. No claim of separate usability sign-off. Q02 contact details remain open. Q01, Q03 and Q09 are independent contract and ownership decisions. The team software branch was inspected only. Neither importing it nor changing its owners’ interfaces is implied.

## D13 · 29 December 2026 · Preserve separate session contracts

While Q09 is unresolved, allow the existing unscoped teacher/admin clients to continue. Status-bearing or tenant-bound identities must wait for the appropriate portal rather than inheriting the legacy workspace. The local simulation must carry an explicit server marker in addition to loopback and 404. This client behaviour never substitutes for server checks. Do not deploy this client on software without resolving scoped portal dispatch first. The candidate’s implicit admin conversion, default room, retained sessions, inventory creation and invitation ID scheme require owner review. Neither the candidate nor external messaging is enabled on selina.

## D14 · 29 December 2026 · Team software integration

The user supplied the dated handoff and explicitly authorised merging software into selina. This supersedes D12’s read-only treatment of software and D13’s block on scoped staff. Keep the premium design authority and isolated laptop fallback. Preserve the router before the static mount, one cookie, existing tables and principal enum. No role aliases or new namespace. Treat the merged router as executable authority. Proposed breaking v2 changes remain pending.

Keep a null-scope demo only while the database contains no schools. Unmapped evidence in tenant deployments must never be a shared mailbox, including Telegram. This intentionally tightens the earlier no-school recipient test. Check device assignment at candidate and evidence time. Preserve installation history and require a drained edge before transfer. Row locking applies to scope-checked ingestion because legacy readers lack device update privilege. Prefer the audited unlink over direct SQL. No schema change. Keep messaging off and avoid live sensor or classroom claims.

## D15 · 29 December 2026 · Approved React implementation

The user explicitly approved the current visual direction and requested production React work on selina. Reuse the approved local Inter font and classroom image. Use hash routes for direct entry, reload, invitation compatibility and browser history without changing the FastAPI mount. Both navigation variants use one route table. Preserve the laptop fallback. Scope reads on the server and reuse account mutations. Keep the installation record distinct from actual telemetry. Public and authenticated views share one build. Operator does not subscribe to alerts.

The 29 December handoff assigns website work to Person 3. The fetched software tree had no matching portal pages. This implementation is isolated on selina for reconciliation. No direct team communication, cross-branch publication or approval of proposed breaking contract revisions is implied.

## D16 · 29 December 2026 · Public site and production workspaces

The user requested an application-wide revision after reviewing the actual running client. Keep the approved Phase 1 brand, local assets and horizontal navigation. Separate sign-in from the editorial landing page. A single responsive gutter aligns the header, navigation, page and footer. Cap wide workspace content at 1640 px. Use smaller measures for account forms and reading. Make empty views actionable without synthetic production statistics. Use real priority, assignment and service data. An installed device does not imply recent telemetry.

Operators can follow a status count into a filtered directory. Principals manage invitations separately from classroom assignments. Teachers see their highest-priority unresolved item from the priority feed first. Existing cookie sessions, APIs, role boundaries and evidence access stay authoritative. One BroadcastChannel per mounted session avoids reloading the sender during authentication. This synchronises tabs in one browser profile only.

Retain both the team detailed ERD and the compact Graphviz overview. Do not replace the split-device runbook with the single-device setup from an unmerged hardware branch. This does not confirm proposed v2 changes.

## D17 · Operator oversight · 29 December 2026

The team wants the Operator to act like the education ministry (KPM) and see how every school handles alerts. The user chose details only.

- The Operator sees counts, type, priority, time, building, room, review result and response time for active and suspended schools.
- The Operator never receives recordings, words, sounds, summaries or staff names, and cannot open, review, answer or delete an alert.
- Opening a school's list is written to the audit log, where that school's principal can see it.
- Alerts that expired or were deleted by a school are not counted, so the figures are not a permanent record.

This replaces the earlier rule that the Operator sees no alerts. The supervisor has agreed to it. The group reviews it in the pull request.
