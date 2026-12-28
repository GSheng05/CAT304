# Phase 0 audit and changelog · 28 December 2026

**Scope** Repository audit, source consolidation and integration verification only. No application, test, database, model, UI, README or root history changes authored here. Phase 1 and every subsequent product phase remain unstarted. No design approval.

## Branch evidence

Upstream [GSheng05/CAT304](https://github.com/GSheng05/CAT304). Fetch both before the next task. At audit time the GitHub comparison and local Git agreed.

| Reference | Commit | Findings |
|---|---|---|
| selina before integration | [7ed26f1](https://github.com/GSheng05/CAT304/commit/7ed26f121d85a2f4def02ea58f407d6d35378311) | Jetson migration f6094e6, dashboard 1790a7e, sustained diagnostics c631714, stale monitor recovery 2d82a6d, input update a2a9d35 and live-health tests. |
| main, read only | [2eaa990](https://github.com/GSheng05/CAT304/commit/2eaa990a740c33b3bdc561df845b41fb1e5c5bab) | PR #3 combines Jetson, distress and selina including 1529496 sound-with-words support. Latest integrated implementation at audit time. |
| Local selina after integration | 2eaa990a740c33b3bdc561df845b41fb1e5c5bab | Merge base 7ed26f1, 0 selina-only and 8 main-only. git merge --ff-only origin/main succeeded without conflicts. Tree 90e57b06429cac72f0ed9b0528a6f84bc8bf579b before documents. |

Integration brought .gitattributes, DECISIONS.md, HARDWARE-HANDOFF.md, JETSON-HANDOFF.md, README.md, TODO-LIST.md, setup-jetson.sh, tests/test_distress.py and classguard/{detection,edge,notes,verification_server,verify}.py. No manual conflict edits. The eight commits were 3fda9f2, 338bb66, 40a2920, 81f935a, b6929d8, 617d0c3, 1529496 and 2eaa990.

GitHub showed no open PRs at inspection. combined pointed to 1529496, jetson-edge to 338bb66 and distress-sounds to 40a2920, all included. database-implement pointed at 2eaa990. jetson-setup pointed at 3047bf0. Treat that branch as separate historical work pending confirmation. No additional branches imported. Local/unpublished teammate changes cannot be determined from GitHub.

## Implementation and gap trace

| Requirement IDs | Baseline paths and observed functionality | Gap or conflict |
|---|---|---|
| AUD-01, SRC-01, GOV-01 | AGENTS.md and docs/product, source crosswalk, Git history and validation below | Check upstream publication separately. Reconfirm owners before shared edits. |
| UX-01, UX-02, POL-01 | dashboard/src/App.jsx, Pages.jsx, Admin.jsx, Session.jsx, index.css. React 19, Vite 8, Lucide. Sidebar and same overview for both roles, repeated metric cards and grids, compact bar charts, mobile drill-down | No premium header or distinct portal hierarchy. Preserve filters and detail flows. No paired previews or full control-by-control sign-off. |
| SEC-01, ORG-01, API-01 | classguard/secure.py and schema.sql, deploy/grants.sql, dashboard/src/api.js. Staff cookies, teacher/admin, protected endpoints, origin checks, audit. | Global identity, policy, feed and note queries. No tenant, school membership or classroom check. Lists decrypt details. Split minimal summaries from evidence before expanding access. |
| WEB-01, ACC-01, INVITE-01 | Session.jsx sign-in, secure.py login/logout, verification_server.py terminal creation | No public product site, application approval, invitations, profile lifecycle or target Operator bootstrap. No accounts.py. |
| OPS-01, PRI-01, TEA-01, BLD-01, CAM-01 | Shared overview, incidents, analytics, health plus restricted settings/audit | No role portals, school/building/room CRUD, teacher assignments, campus drill-down or school audit scope. |
| SNS-01, TEL-01 | classguard/wire.py, verification_server.py, deploy/acl, setup-jetson.sh and deploy/edge-setup.sh. Paired room1, actual heartbeat and replay states | No inventory, request state machine, installation history or room-bound fleet telemetry. Preserve distinction between generic preflight and Jetson setup. |
| DET-01, REL-01 | classguard/{edge,listener,detection,notes,verify,inference,transcriber,verification_server}.py. CPU acoustic models, optional local bounded speech, sound context, isolated inference, retries and timeout diagnostics | Provisional distress rules, indirect speech, occasional multiple alerts for escalation, load sensitivity and stale health remain test concerns. No model changes in this phase. |
| INV-01, CASE-01, DAT-01 | Pages.jsx, secure.py, schema.sql support filters, playback, review history, optional revision checking, encrypted notes/WAV, retention and deletion | Missing case lifecycle, notes, assignee, escalation and waveform. Revision is optional at API. No explicit Operator grant workflow. Keep legacy review semantics until mapped. |
| ANA-01, REP-01, PDF-01 | secure.py groups retained records and dashboard/src/data.js selects local ranges | UTC day buckets versus local display can affect comparisons. Missing durations, coverage, deployment metrics, exports and school reports. |
| NTF-01, MSG-01 | useFeed.js and api.js provide WebSocket plus timed monitor polling, session-local queue of up to 100 deduplicated IDs and generic browser notices | No durable per-recipient history/read state or account/deployment events. Re-authorise live messages and links before tenancy. |
| VAL-01, HW-01, DOC-01 | deploy/quickstart.sh, deploy/demo.py, tests/, dashboard/tests/, evaluation/, setup.ps1, systemd, hardware and report guides | Current isolated demos cover only part of 12-step rehearsal. School onboarding, fleet, scoped reports and release evidence missing. |

**Hardware chronology.** [Jetson notes](../../JETSON-HANDOFF.md) describe the earlier single-device test. [Hardware handoff](../../HARDWARE-HANDOFF.md) records 27 December team-confirmed input on Orin Nano Developer Kit Super 8 GB, JetPack 6 R36.4.7, Python 3.10.12. Input alone cannot establish split delivery. Record microphone, gain, running SHA, physical event ID, recovery, resource use and phone trust. Preserve [historical evaluation](../../TESTING.md). Do not infer new distress accuracy from earlier synthetic or proxy results.

## Coordination map

- Person 2 owns account routes in classguard/accounts.py. The shared integration point is secure.py:create_app before static mount (line 619 at baseline). Coordinate one registration change, actor/session dependencies and fixtures. Do not duplicate login, change another owner's handler or claim ownership from commit authorship.
- Person 1 and Person 3 retain existing allocations. Their exact path split was absent from the supplied briefs and tracked guidance. Confirm with both before shared edits. Reserve schema.sql, grants, backfill, secure.py, feed and client types for coordinated review.
- Recent SelinaTan05 changes touch monitoring and tests. GSheng05 integrations include deployment and detection. Preserve heartbeat failure semantics, mixed audio, event IDs and existing selectors where possible. Pair changes to App.jsx, Pages.jsx, useFeed.js and browser tests. Align detector labels with wire allowlist, device identity with ACLs and server storage. Announce planned paths, re-fetch and compare before committing.

## Reproduced software evidence

Linux x86-64, Python 3.12, Node 24.24.0, fresh venv with requirements-demo.txt, npm ci in dashboard and deploy, temporary PostgreSQL, synthetic fixtures and local headless Chromium supplied separately via CHROMIUM_PATH. Run from root with venv active and PYTHONPATH set to repository root.

| Command | Result at integrated baseline |
|---|---|
| python -m pytest -q | 138 passed in 15.39 s, one Starlette TestClient deprecation warning. Includes dashboard API, PostgreSQL, distress, Jetson simulations, split and verification tests. |
| npm --prefix dashboard run lint and npm --prefix dashboard run build | Both passed. 2,139 modules transformed. |
| python -m tests.dashboard_acceptance --chromium "$CHROMIUM_PATH" | Passed nine checks including >100 records, pagination/severity, attribution, five viewport widths, mobile detail/audio, Teacher restrictions, multiple notifications, network recovery and session expiry. No soak requested. |
| python dashboard/tests/live_health.py | Passed simulated heartbeat expiry, review and monitor recovery. |
| python -m deploy.demo --check --browser | Passed generated acoustic replay, broker restart, rejection, teacher review, exact WAV and deletion. Candidate creation to browser 94.287 ms with accelerated input, excluding onset. |
| python dashboard/tests/browser_smoke.py | **Failed** in sign_in waiting for .connection reading Listening. Current fixture lacks explicit mode and rendered Unknown. Older selectors and legacy assertions need coordinated test maintenance. Later checks did not execute. Do not force healthy status to satisfy this assertion. |

Documentation check on the staged changes passed. Ten documents, 45 local links, 32 unique IDs with matching acceptance, source, roadmap and progress coverage, all 29 numbered source sections, acyclic dependencies, consistent table widths and paired code fences. Git diff whitespace check passed. These structural checks do not validate future functionality.

No new full semantic model replay, endurance, WSL2, real Jetson, real GPU, private LAN, phone or classroom test in this audit. No new release approval. Full product tests are future work.

## Change ledger and next step

Phase 0 authored paths are AGENTS.md and docs/product/{PRODUCT_SPEC,DESIGN_SYSTEM,ARCHITECTURE,ROLE_PERMISSIONS,API_CONTRACT,IMPLEMENTATION_PLAN,ACCEPTANCE_CRITERIA,PROGRESS,DECISIONS}.md. Find the exact delivery commit with git log -1 --format=%H --diff-filter=A -- docs/product/PRODUCT_SPEC.md. Compare upstream and local history before resuming. Never infer publication from a local commit.

Next authorised phase would be Phase 1 only after a new instruction. Review Q01–Q08 and the unresolved smoke test. The frontend gate is closed. For every future phase append date, IDs and status, base and delivery SHAs, owners and paths, commands and environments, evidence, failed/skipped checks, limitations, decisions, pending issues and next phase. Do not mark planned features complete from a design or passing baseline test.
