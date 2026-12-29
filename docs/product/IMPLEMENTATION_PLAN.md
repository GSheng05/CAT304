# Delivery phases

D15 delivers Phase 3 onboarding and Phase 4 portal workflows on selina. Reconcile with Person 3 before merging elsewhere. Phase 2 account security remains open alongside Phase 5 case history, assignment, escalation and export work. Retain all release gates.

D14 updates Phase 2. Validate merged accounts against the restricted service role, verify migration rollback and cross-school transfers, then close remaining identity and rate-limit risks with Person 2. Person 3 continues Phase 3 registration and invitation pages against the merged router. Person 4 maintains the synthetic API-to-alert rehearsal and physical acceptance. Later gates remain open.

[IDs, priorities and immediate dependencies](PRODUCT_SPEC.md) apply across this plan. P0 = blocker, P1 = core, P2 = conditional. Phase gates also apply to every row. D12 authorises sequential implementation with the premium design direction. Contract and ownership gates still apply. Historical detection “Phase 3” results refer to the old engineering cycle.

| Phase | Work in dependency order | Required exit evidence |
|---|---|---|
| 0 — Repository Audit & Product Specification | AUD-01 → SRC-01, GOV-01. Compare refs, test fast-forward, inventory contracts, record gaps, ownership and decisions. | Verified baseline and docs checks, crosswalk, limitations, publication status. No application edits. |
| 1 — Product Design & UI/UX Blueprint | UX-01 → UX-02. Resolve sitemap, permission-dependent states and design proposals. Present six high-fidelity desktop/mobile pairs. | Explicit approval of versioned layouts and outstanding changes. No full rewrite while waiting. |
| 2 — Core Platform Foundation | SEC-01 → ORG-01 → API-01. Agree owners, tenancy, legacy migration and contracts. Rehearse backup/rollback. Introduce role/state checks, scoped data, audit, bootstrap and API fixtures. | Migration and restore reconciliation, role and tenant denial tests, compatibility with existing clients and device pair. |
| 3 — Public Website & Account Onboarding | WEB-01, ACC-01 → INVITE-01. Build approved shell incrementally, public content, school registration, minimum Operator decision and Principal activation paths, invitation redemption and account security. | Registration through Teacher registration with negative states, rate limits, session revocation and no sensitive leakage. |
| 4 — Role-Based Portals & School Operations | OPS-01, PRI-01, TEA-01, BLD-01 → SNS-01 → TEL-01 → CAM-01. Complete workspaces, assignments, requests, deployments and telemetry. | Two schools, multiple staff and rooms, scoped campus drill-down and installation history incl. rejection and offline recovery. |
| 5 — Incident Management & Intelligence | DET-01, DAT-01 → INV-01 → CASE-01 → ANA-01 → REP-01, optional PDF-01. Connect protected evidence, incidents, event history, escalation, analytics and exports. | Real pipeline regressions, complete case journeys, audit and export reconciliation. |
| 6 — Product Polish & System Hardening | REL-01, NTF-01 → POL-01, optional MSG-01. Finish in-app history, permissions, accessibility, resilience and performance. | Control inventory, failure injection in isolated fixtures, browser captures, sustained-load measurements, issue disposition. |
| 7 — Final Validation & Release | VAL-01 → DOC-01, HW-01. Rehearse onboarding-to-report, repeat installs, document unresolved risks and complete applicable hardware checks. | Signed evidence register, changelog, reproducible release and explicit decisions for software demonstration versus physical pilot. |

Design notification events and audit attribution in Phase 2. Emit them with each originating workflow so Phase 6 does not reconstruct history. Unavailable dependencies must have honest UI states until their delivery phase. A conditional item may be deferred with rationale and reviewer. A failed P0 remains open.

## Coordination checkpoints

1. Before any shared code, resolve the [decision queue](DECISIONS.md). Agree a change owner, path list, request/response fixtures, fallback and paired test plan. Fetch active branches again. Never import another feature branch on assumption.
2. Deliver small vertical changes on selina. For account work use Person 2’s router and a single reviewed registration hunk. Sequence owner-run schema migration, backward-compatible server, edge/client adoption and retirement. Keep previous client support until verified.
3. Follow [AGENTS.md](../../AGENTS.md) after every phase. Attach [acceptance results](ACCEPTANCE_CRITERIA.md), exact changed paths and commit references in [progress](PROGRESS.md). Reopen a decision or requirement if evidence changes. No next phase is implied by completion of this document.

## Contract checkpoints · Review 02

1. **Phase 1 design record, UX-01/02.** Review the [revised screens](phase1/README.md) and [exceptions](ROLE_PERMISSIONS.md). Keep the design decision and contract decision separate. Neither implies implementation permission.
2. **P0 before shared work, SEC-01, ORG-01, API-01.** Await Person 2’s actual v2. Diff each operation against v1, the live client and [pending corrections](API_CONTRACT.md). Obtain Person 1 agreement on schema, security, session, CSRF, rates, migration and rollback. Person 3 reviews frontend success/error fixtures, lifecycle labels, nulls and version compatibility. Secure.py owner reviews registration. Confirm other integration owners and document decisions. Block incompatible work until all affected parties confirm.
3. **Later authorised phases only.** Phase 2 establishes scoped identity and compatibility tests. Phase 3 covers school approval, activation, invitation, self profile and password flows. Phase 4 supplies authoritative room assignment, request decisions, installation and telemetry. Schedule P1 details, lists and summaries alongside the corresponding owners. Phase 5 integrates incident and report projections. Phase 6 validates notification and audit continuity. Phase 7 rehearses the entire journey.
4. **P2 deferred.** Bulk assignments, invitation resend/reissue, safe building or room archival, device reassignment, maintenance and advanced filters follow core acceptance. Define permissions, revocation, historical integrity and rollback before bulk or destructive actions.
