# Delivery phases

[IDs, priorities and immediate dependencies](PRODUCT_SPEC.md) apply across this plan. P0 = blocker, P1 = core, P2 = conditional. Phase gates also apply to every row. The current assignment ends after Phase 0. Historical detection “Phase 3” results refer to the old engineering cycle.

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
