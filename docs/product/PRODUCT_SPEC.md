# ClassGuard product requirements

For current SEC-01, API-01, ORG-01 and SNS-01 delivery see [team integration](PROGRESS.md#team-integration). The register is the original target inventory. Server-side account and installation workflows are integrated. Website and multi-device readiness require separate evidence.

**ClassGuard — Intelligent School Safety & Incident Management Platform**

Phase 0 baseline, 28 December 2026. This directory consolidates both full user-supplied briefs for a production-oriented multi-tenant school platform, FYP evaluation, live demonstration and possible commercial deployment. No production readiness or compliance is asserted. The later Phase 0 instructions control execution order and the premium brief controls visual design and navigation. [Decisions](DECISIONS.md) distinguishes mandates from draft technical choices.

ClassGuard helps authorised staff investigate potentially concerning classroom sounds and speech. Human review determines the recorded outcome. Quiet dashboards cannot establish safety. Keep ordinary conversations local. Preserve the tested single-room path while designing school operations.

## Reading map

[Audit and progress](PROGRESS.md) describes current evidence. [Architecture](ARCHITECTURE.md), [permissions](ROLE_PERMISSIONS.md) and [API](API_CONTRACT.md) separate current behaviour from future contracts. [Design](DESIGN_SYSTEM.md) governs review surfaces. [Roadmap](IMPLEMENTATION_PLAN.md) orders delivery. [Acceptance](ACCEPTANCE_CRITERIA.md) gives a check per ID.

## Requirement register

Priorities are planning proposals. P0 blocks the affected release or phase, P1 is core product scope, P2 is conditional scope. Existing means a baseline capability requiring preservation. Partial means some behaviour exists. Planned and blocked grant no implementation or release approval. Dependencies list immediate prerequisites in addition to phase gates.

| ID | Phase | Priority | State | Needs | Required outcome |
|---|---|---|---|---|---|
| AUD-01 | 0 | P0 | Evidence recorded | — | Inspect both branches, integrate main-only contributions into selina, test and preserve history. |
| SRC-01 | 0 | P0 | Mapped | AUD-01 | Map each original clause to an ID, a test and any conflict resolution. |
| GOV-01 | 0 | P0 | Locally checked | AUD-01 | Repository instructions, phase records and collaboration boundaries survive session changes. |
| UX-01 | 1 | P0 | Preview tested | SRC-01 | Premium horizontal navigation, responsive tokens and accessible component/state rules. |
| UX-02 | 1 | P0 | Authorised under D12 | UX-01 | Obtain explicit approval of six paired desktop/mobile previews. |
| SEC-01 | 2 | P0 | Existing | AUD-01 | Preserve staff authentication, server roles, session expiry, same-origin enforcement and audit. |
| ORG-01 | 2 | P0 | Blocked | SRC-01, SEC-01 | Agree school, building, classroom, device and staff scope, migration and isolation. |
| API-01 | 2 | P0 | Partial | ORG-01 | Approve versioned shared interfaces and bounded, scope-safe responses for new operations. |
| WEB-01 | 3 | P1 | Planned | UX-02, API-01 | Public site explains the product, privacy and limitations and provides the approved entry path without operational data. |
| ACC-01 | 3 | P0 | Blocked | SEC-01, API-01 | Define safe onboarding, activation, recovery and revocation with no self-granted authority. |
| INVITE-01 | 3 | P0 | Planned | ACC-01 | Expiring single-use teacher invitations, hash-only storage, account and session controls. |
| OPS-01 | 4 | P1 | Blocked | ACC-01 | Operator workspace for approved operational duties with explicit scope and service state. |
| PRI-01 | 4 | P1 | Blocked | ACC-01 | Principal workspace for authorised school oversight and follow-up. |
| TEA-01 | 4 | P1 | Partial | ACC-01 | Preserve teacher attention queue and investigation, limited to approved assignments. |
| CAM-01 | 4 | P1 | Blocked | ORG-01, API-01 | Campus Explorer locates authorised rooms and distinguishes coverage, stale telemetry and unavailable devices. |
| BLD-01 | 4 | P0 | Planned | ORG-01, INVITE-01 | Validated building, floor context, classroom and staff assignments. |
| SNS-01 | 4 | P0 | Planned | BLD-01, OPS-01, PRI-01, TEA-01 | Request, decide, install and bind a unique sensor to a classroom. |
| TEL-01 | 4 | P0 | Partial | SNS-01 | Trusted, scoped per-device telemetry, deployment state and fresh connectivity. |
| DET-01 | 5 | P0 | Existing | AUD-01 | Preserve sound, speech and combined distress handling, two-tier isolation, replay protection and staff interpretation. |
| INV-01 | 5 | P0 | Partial | TEA-01, DET-01 | Investigate, listen, review and revisit incidents with traceable decisions and conflict handling. |
| DAT-01 | 5 | P0 | Existing | SEC-01 | Protect evidence, govern retention and deletion and keep attributed actions free of sensitive content. |
| ANA-01 | 5 | P1 | Partial | API-01, INV-01 | Real retained-record overview and analytics with explicit range, scope and uncertainty. |
| CASE-01 | 5 | P0 | Planned | INV-01, TEL-01 | Trace acknowledgement, assignment, notes, escalation, resolution and alternative outcomes. |
| REP-01 | 5 | P1 | Planned | ANA-01, CASE-01 | Scoped incident CSV export and school reports with reproducible figures. |
| PDF-01 | 5 | P2 | Conditional | REP-01 | Professionally formatted PDF where practical. |
| REL-01 | 6 | P0 | Partial | DET-01, API-01 | Recover connectivity, stale feeds, worker failure and interrupted processing without false healthy states. |
| NTF-01 | 6 | P1 | Partial | INV-01, REL-01 | Queue private deduplicated alerts and distinguish acknowledgement from human review. |
| POL-01 | 6 | P1 | Planned | UX-02, CAM-01, INV-01 | Validate complete journeys, accessibility and responsive error recovery across roles. |
| MSG-01 | 6 | P2 | Conditional | NTF-01 | Optional external delivery only after configuration and tests. |
| VAL-01 | 7 | P0 | Planned | POL-01, REL-01, DAT-01, ANA-01, NTF-01 | Reproducible software, integration and presentation evidence with explicit release exceptions. |
| HW-01 | 7 | P0 | Partial | VAL-01 | Separate physical Jetson, network and phone acceptance before field claims. |
| DOC-01 | 7 | P0 | Partial | VAL-01 | Maintain deployment, onboarding, release evidence and product documentation. |

## Workflow invariants

- Preserve existing staff functions across the new navigation. Overview links total, unresolved, high and reviewed counts to matching filters. Show recent priorities, activity, selected period, connection and operating mode. Count pending and unsure as unresolved. Retained records determine aggregate totals.
- Support incident search by permitted metadata, category, severity, outcome, dates, ordering and pagination. Preserve evidence duration, expiry, playback/progress, attribution, history and the three review choices. Display source, model, sound labels, timestamps and transcript only when available and authorised. Distinguish an automated flag from a staff judgement.
- Preserve restricted audit filtering, policy feedback and confirmation before destructive deletion or shorter retention. Preserve replay, live, degraded, offline and unknown states. Preserve both synthetic demonstrations and evidence of limitations.
- Public registration creates only a pending school and principal. Prohibit public operator signup, cloud inference, facial recognition, student profiling, unnecessary surveillance and automatic discipline. No unsupported performance, legal compliance or safety claims.

## End-to-end product obligations

**WEB-01, ACC-01, INVITE-01.** Public pages need a credible landing page, features, benefits by role, how local AI screening and verification work, campus workflow, sensor deployment, security/privacy, FAQ, about/contact, registration, sign-in, invitation acceptance, confirmation and status. Connect entry and return paths. Explain possible misses, false alerts, evidence context and human review. Never fabricate adoption, outcomes or regulatory approval.

Bootstrap the first Operator securely from a terminal only. Register school and principal as pending → Operator approves or rejects → approved Principal activates → creates buildings and classrooms → invites Teacher → Teacher registers using an expiring single-use secret → assignment. Store only token hashes. Validate all parents, password changes and profile edits. Rate-limit login, registration and invitation flows. Audit material changes. Show pending, approved, rejected, invalid, expired, used, suspended and deactivated states with safe next steps. Invalidate existing teacher sessions on deactivation.

**OPS-01.** Provide platform workload and operational statistics, pending applications with decision history, registered school/account and deployment status management, approved installation queue, device inventory and location assignment, connectivity, service diagnostics, platform analytics, operational audit, notifications, profile and account settings. Keep sensitive incident access exceptional, purpose-limited, explicitly authorised and audited.

**PRI-01.** Within one school show safety overview, attention queue, campus coverage, classroom and teacher management, invitations and activation controls, assignments, sensor decisions and deployment status, incident monitoring, review, assignment and escalation, analytics, reports/exports, school information/settings, notifications and school audit.

**TEA-01.** Prioritise personal overview, assigned classrooms, sensor health, relevant alerts, acknowledgement and review, authorised notes/resolution, request submission and status history, notifications, profile and secure password changes. No platform administration.

**BLD-01, CAM-01, SNS-01, TEL-01.** Manage, create, edit, list, search and filter authorised schools, buildings, classrooms and sensors. Validate ancestry. Explore building, floor when available, classroom, active incidents, coverage, deployments and sensors using the room grid fallback. Teacher requests for assigned classroom → pending → Principal approves or rejects → Operator installs and binds approved device. Rejection ends the request. Retain actor, timestamps, reason, state history and installation details. Prevent duplicate/invalid bindings. Show online, offline, degraded, unassigned, maintenance and unknown according to real telemetry and inventory. Keep deployment and connectivity separate.

**CASE-01 and INV-01.** Detected → Verified → Acknowledged → Under Review → Resolved. Preserve machine stage timestamps without persisting rejected routine audio. Track staff acknowledgement, assignee, notes, escalation, resolution, alternative false-positive and dismissed outcomes and attributable history. Escalation must remain visible until handled. Keep legacy review outcome distinct from case state. Unsure requires further review. Resolve the mapping and permitted transitions before migration. Provide authorised incident exports and evidence with location, AI rationale, verification method, transcript/quote, confidence only if meaningful, sound labels and actual waveform when audio is available.

**NTF-01 and MSG-01.** Reliable in-app history, unread totals, read/unread controls and permission-checked links. Cover school approval/rejection, teacher invitation/registration, request submission/decision/installation, connectivity issues, incidents, assignments, escalation and material account/system changes. Deduplicate retries per recipient. Avoid sensitive push content. Email/messaging is optional and requires configuration and tested delivery/failure paths.

**ANA-01, REP-01, PDF-01.** Offer date ranges, classroom/category/status filters and comparisons over actual authorised records. Frequency, trends, categories, severity, case status and false positives use explicit populations. Average acknowledgement/resolution intervals use paired timestamps only and show sample counts. Specify time origin and timezone before release. Report sensor availability over observed time with unknown intervals disclosed, covered versus eligible rooms, request decisions and installation progress. Distinguish genuine zero, insufficient samples, unavailable and denied. Reconcile CSV and professionally laid out PDF where feasible with the filtered view. Never present staff outcomes as calibrated accuracy.

**POL-01, VAL-01, DOC-01.** Every visible action must work with actual services. Hide unfinished actions or explain limitations. Preserve Windows/WSL2, Linux and Jetson workflows, both existing demos and isolated synthetic fixtures. Maintain README, system and ER diagrams, API, permissions, onboarding, configuration/deployment, security/privacy, tests, limitations, demonstration guide, changelog and traceability as features change.

## Source crosswalk

P = Product-Level Transformation & Full-Stack System Upgrade. U = Premium Product UI/UX and Navigation Redesign. The Phase 0 request supersedes P17 numbering and P20 automatic continuation. The register, linked contracts, design and checks together define the requirements.

| Source | IDs | Source | IDs |
|---|---|---|---|
| P1 | GOV-01, ORG-01, VAL-01 | U1 | UX-01 |
| P2 | AUD-01, GOV-01, API-01 | U2 | UX-01, OPS-01, PRI-01, TEA-01 |
| P3 | UX-01, POL-01 | U3 | UX-01, POL-01 |
| P4 | WEB-01, ACC-01, INVITE-01 | U4 | OPS-01, PRI-01, TEA-01 |
| P5 | SEC-01, ORG-01 | U5 | CAM-01, INV-01, SNS-01, CASE-01 |
| P6 | OPS-01, TEL-01 | U6 | WEB-01 |
| P7 | PRI-01, BLD-01, REP-01 | U7 | POL-01, API-01 |
| P8 | TEA-01, SNS-01 | U8 | AUD-01, UX-01, UX-02 |
| P9 | ACC-01, INVITE-01, SEC-01 | U9 | GOV-01, POL-01, VAL-01 |
| P10 | BLD-01, SNS-01, CAM-01, TEL-01 | | |
| P11 | DET-01, INV-01, CASE-01, REP-01 | | |
| P12 | NTF-01, MSG-01 | | |
| P13 | ANA-01, REP-01, PDF-01 | | |
| P14 | SEC-01, DAT-01, REL-01, ORG-01 | | |
| P15 | POL-01 | | |
| P16 | VAL-01, HW-01 | | |
| P17 | GOV-01, UX-02, phased plan | | |
| P18 | VAL-01, HW-01, acceptance register | | |
| P19 | DOC-01, GOV-01, SRC-01 | | |
| P20 | GOV-01, AUD-01 | | |

## Phase 1 clarification · pending v2

For API-01, ACC-01, INVITE-01, BLD-01 and SNS-01, use the [Draft v1 comparison](API_CONTRACT.md) and [permission exceptions](ROLE_PERMISSIONS.md) for design review. Pending is a presentation label for requested sensor work. No draft field, route or role expansion is approved. The [delivery checkpoints](IMPLEMENTATION_PLAN.md) govern confirmation.
