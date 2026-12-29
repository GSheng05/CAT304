# Team review and production refinement · 29 December 2026

D16 · UX-01, WEB-01, OPS-01, PRI-01, TEA-01, POL-01 and SEC-01. This supersedes older preview, API-only and combined sign-in instructions. The production dashboard and synthetic evaluation use the same compiled React client.

### Sources and boundaries

- Clean local and fetched upstream selina both started at 0da5c61f8b85262906126a59169f07a8f5c902e9. Explicit fetch of main 2eaa990, software b8b507e and selina. Confirmed ancestry of both baselines, software-accounts 8c42aa4, software-database 70876aa and all 16 advertised pull heads. The PR search connector required a link ID. Git refs and merge history establish inclusion, not PR discussion or unpublished changes.
- No missing account branch patch. Checked Person 2's existing routes, approval, expiring invitation, profile, activation, staff rooms, sensor workflow and role boundaries. Person 3 can reuse Public, Session, Operations and the same role routing. No schema, cookie, account router, model or MQTT changes. Pending proposals stay pending.
- Of 15 advertised branch tips only database-diagram 13c6276 and jetson-setup 3047bf0 were outside the starting history. Merged 13c6276 in a171c84. Resolved the only conflict at docs/figures/08-erd.svg by retaining the existing overview and adding the team rendering as 08-erd-detailed.svg. Verified both SVG label sets and the report Mermaid against all 15 SQL tables. Keep the separate Jetson setup and older single-device handoff outside this UI delivery. Retain the current split edge preflight and telemetry controls.

### Implementation and checks

64f09fc adds the subscription cleanup assertion. The first pytest run had 176 passes and one TestClient cancellation during socket teardown after the message assertion. Explicit close and bounded unsubscribe check passed all 14 school/account tests and the full suite. f5378dc covers the new public entry, scoped workspaces, responsive design and role journey. ebac966 addresses the repeated empty analytics panels, mobile audit cells, incident category wrap, teacher priorities, sign-in redirects and inter-tab session changes. Use Git history for the final changeset and paths.

Run from repository root with the demo environment active, PYTHONPATH pointing to the root and CHROMIUM_PATH pointing to Chromium. Evidence is Linux x86-64, Python 3.12, synthetic fixtures and disposable PostgreSQL. See evaluation/portal-review for the browser, acoustic demo and migration JSON files.

- Python pytest -q passed 177 tests with four dependency warnings. npm --prefix dashboard run lint and npm --prefix dashboard run build passed.
- python -m evaluation.school_rehearsal verified two migration passes and rollback with one deliberately unmapped note. No deployment approval.
- python -m tests.dashboard_acceptance --chromium /tmp/chromium --screenshots /tmp/accept passed nine groups including 125 records, role restrictions, simultaneous notifications, offline recovery and expiry. dashboard/tests/browser_smoke.py and live_health.py passed on the React build.
- sh deploy/quickstart.sh --check --browser and python -m deploy.demo --school --check --browser passed. Real acoustic CPU inference, generated quiet/reject/impulse, broker restart, review, exact evidence round trip and deletion. Timings start at candidate creation for the browser metric and do not measure live onset. No new ASR evaluation.
- PYTHONPATH=. CG_SCREENSHOTS=/tmp/final python dashboard/tests/portals.py passed. Checked 23 role tabs, 1852×960, 1366×768, 768×1024 and 360×740, operator status filter, nested links and history, profile persistence, sign-in/out across two tabs, school approval, room assignment, request, installation, synthetic incident evidence and unlink. Reviewed render sheets and representative full layouts. 164 portal captures plus 12 dashboard acceptance captures. The final browser rerun followed a small-screen timestamp wrap fix. No invitation URLs, credential values or classroom recordings included.
- Earlier browser runs caught a sign-in redirect to an unavailable page, a selector matching hidden FAQ text and a page reload from the initiating tab's own account-change message. The added two-tab test requires a shared browser context. Corrected these before final verification.

### Remaining work

Keep the Person 2 follow-ups on per-account/address throttling, session revocation after password or suspension changes, duplicate room/building handling and previous-room request metadata. Person 3 should reconcile any unpublished website work before merging outside selina. Pending case assignment, escalation and notes contracts remain outside this change. No new sustained soak, Windows, physical phone, Jetson, microphone, live Telegram or classroom validation. Browser coverage is scenario based, not an exhaustive test of every control or accessibility conformance.

# React portal integration · 29 December 2026

D15 supersedes the earlier website gap for the implemented workflows. Fetched upstream selina 6881444, software b8b507e and main 2eaa990. Both team tips already included. No additional merge. Commits 8fe5586 and 0247f73 cover protected reads. a57c1a0 covers React, browser tests and launcher. See [walkthrough](../DASHBOARD.md) and [read projections](API_CONTRACT.md).

- Linux x86-64, disposable PostgreSQL, synthetic data, Chromium 158. Python pytest -q passed 177 tests with four deprecation warnings. Dashboard lint and Vite production build passed.
- PYTHONPATH=. python dashboard/tests/portals.py exercised public navigation, school registration and activation, private invitation acceptance, building and classroom creation, teacher assignment, request, approval, install and unlink. Verified active tab and underline at 1440×900, 768×1024 and 360×740 across 23 role destinations, nested school and campus routes, history and reload. Initial test raced logout. Wait for the actual sign-in form. Final journey passed. CG_SCREENSHOTS selects the synthetic capture directory.
- python -m tests.dashboard_acceptance --chromium /tmp/chromium --screenshots /tmp/real passed nine groups at five widths. dashboard/tests/browser_smoke.py and live_health.py passed. Set PYTHONPATH=. and CHROMIUM_PATH to your local executable. Inspected rendered desktop, tablet and phone samples.
- sh deploy/quickstart.sh --check --browser passed, including the real acoustic models, synthetic impulse, broker restart, WAV round trip, review and deletion. Repeated python -m deploy.demo --school --check --browser after the final session adjustment. No semantic model, physical device, Windows or classroom claim.
- Follow up with Person 3 on layout parity, additional forms and further accessibility testing. Person 2 owns remaining account throttling, revocation and duplicate-name errors. Phase 5 still needs approved case assignment, escalation and notes contracts. No fabricated case actions, floor plans or device connectivity. Platform and campus results are bounded. Print uses the browser. Check remaining security and hardware gates before production. The previous role/API-only and optional school launcher notes below describe earlier revisions.

# Team integration

29 December 2026 · SEC-01, ORG-01, API-01, SNS-01, REL-01. This entry supersedes the earlier candidate-only notes. The user supplied the TEAM-HANDOFF.md text directly. The fetched trees did not contain that filename.

| Source | SHA |
|---|---|
| Prior local selina, clean | a7bd7736e32744848187a56f0d1e707cc9bae297 |
| origin/selina | 7ed26f121d85a2f4def02ea58f407d6d35378311 |
| origin/main | 2eaa990a740c33b3bdc561df845b41fb1e5c5bab |
| origin/software | b8b507ec8685bf0a35a685395ea841109a213274 |
| Integrated selina | 890d3fa29915d60cf3f0538778ade8a5218bfbb6 |

Saved local history, fetched all three refs and verified upstream selina and main were ancestors. Merged software into selina only. Kept both additions to root DECISIONS.md, the only conflict. Confirmed all three tips and e605cf5 are ancestors. PRs 6, 12, 13, 14 and 16 bring accounts, principal, sensor-list lock fix, isolated local dashboard and audited unlink. Messaging changes remain opt-in. Do not expose fixed-password demos. Publication requires authorised Git credentials. Verify the remote independently.

- 9207eec updates accounts, secure, Telegram and verification server checks, the React access gate, scoped browser smoke, school and messaging tests and tests/mqtt_transfer.py.
- 48d4870 adds deploy/demo_school.py, updates demo.py and schools migration, and refreshes both evaluation scripts with [sanitised evidence](../../evaluation/team-integration). Historical Phase 3 results are unchanged.
- Documentation covers AGENTS, README, root logs, product scope, architecture, permissions, API, plan, acceptance, security, [deployment](../SCHOOL-UPGRADE.md) and [ERD](../figures/08-erd.svg). Resolve documentation SHA via git log -1 --format=%H --grep='Record software baseline and school deployment evidence'.

## Executed on Linux x86-64, Python 3.12

Use the repository venv, PYTHONPATH set to the repository root, and CHROMIUM_PATH pointing to Chromium. Synthetic data and local services only.

| Command | Result |
|---|---|
| python -m pytest -q | 176 passed in 102.02 s, four deprecation warnings from TestClient and PyAV. Initially two skips resolved with PyAV 19.1.0. Old Telegram expectation allowed unplaced recipients. Changed to deny and verified no delivery. A reduced-grant fixture failed on a newly added lock, now applied only to placement-checked ingestion. A transient socket cancellation did not recur on focused and full reruns. |
| npm --prefix dashboard run lint and npm --prefix dashboard run build | Passed |
| python -m tests.dashboard_acceptance --chromium /tmp/chromium --screenshots /tmp/finals | Nine groups passed across five viewport sizes. Inspected overview renders at desktop, tablet and phone widths. |
| python dashboard/tests/browser_smoke.py and python dashboard/tests/live_health.py | Scoped teacher and principal review, audio, audit, retention and delete, blocked identities, isolated laptop fallback, connection recovery passed |
| python -m evaluation.account_journey | 21 draft operations and three additions via TestClient with cg_service privileges, including school detail, room replacement and unlink |
| python -m evaluation.school_rehearsal | Two SQL passes, dump and isolated restore, original roles and evidence verified. Zero active legacy sessions. One deliberately unknown sensor remains unmapped. |
| python -m tests.mqtt_transfer | Real loopback mutual TLS, synthetic scores, broker restart between request and evidence, retry deduplication and scoped WAV passed |
| python -m deploy.edge_preflight | CPU Silero ONNX and YAMNet LiteRT passed. No microphone or speech model exercised. |
| python -m deploy.demo --check --browser and again with --school --realtime | Both passed. School rehearsal used real APIs, broker restart, real acoustic inference on synthetic signals, negative control, teacher playback and review, exact WAV and principal deletion. Single impulse onset to browser 623.225 ms. No speech latency or general performance inference. |

## Continuation and team boundaries

Phase 2 remains partial. The shared implementation supersedes the earlier Q09 source uncertainty. Confirm remaining v2 changes with owners before any breaking edit. No claims of personal sign-off or external coordination.

- Person 1 reviews grants, transfer scope and schema implications. No tables added. The wire, certificate pair and status remain single-device. Follow shutdown and drain precautions.
- Person 2 reviews the suspended-school guard in accounts.py. Remaining account work includes per-address and account throttling, signup and invite limits, duplicate name handling, password-change revocation, session invalidation on suspension, self-profile restrictions and teacher request history after room removal. Do not deploy to an exposed network.
- Person 3 owns Phase 3 website registration, /#/invite/TOKEN, staff, room assignments, sensor requests and Operator pages. Use the existing router. The rehearsal substitutes HTTP operations for missing pages. No parallel UI implementation.
- Person 4 reruns scoped software checks on the next team merge. Before release validate local Whisper model availability, real Jetson microphone, thermal and power behaviour, sustained latency, restarts, LAN interruption, phone trust and consented data. No physical or classroom validation. Phases 3–7 remain open.

# Phase 1 · [Preview evidence](#preview-evidence) · See D12 and latest progress below

# Phase 0 audit and changelog · 28 December 2026

**Scope** Repository audit, source consolidation and integration verification only. No application, test, database, model, UI, README or root history changes authored here. At Phase 0 close, later phases were unstarted. No design approval.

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

**Hardware chronology.** [Jetson notes](../history/JETSON-HANDOFF.md) describe the earlier single-device test. [Hardware handoff](../../HARDWARE-HANDOFF.md) records 27 December team-confirmed input on Orin Nano Developer Kit Super 8 GB, JetPack 6 R36.4.7, Python 3.10.12. Input alone cannot establish split delivery. Record microphone, gain, running SHA, physical event ID, recovery, resource use and phone trust. Preserve [historical evaluation](../../TESTING.md). Do not infer new distress accuracy from earlier synthetic or proxy results.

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

The subsequent Phase 1 request authorised preview work only. Review Q01–Q08 and the unresolved smoke test. The frontend gate is closed. For every future phase append date, IDs and status, base and delivery SHAs, owners and paths, commands and environments, evidence, failed/skipped checks, limitations, decisions, pending issues and next phase. Do not mark planned features complete from a design or passing baseline test.

## Preview evidence

28 December 2026 · UX-01 preview tested · UX-02 awaiting human decision. Local selina base 52b49b2e40dd62b275d25e145299a5447e86aee6 includes upstream main 2eaa990. Upstream selina at inspection was 7ed26f1. No new integration, product code, schema, shared contract, dashboard or model changes.

Revision 2caf274ddaa7c8be6baef3154992b8ad6ae16563 adds [six responsive previews and review instructions](phase1/README.md), index.html, preview.css, preview.js, icons.js, classroom.webp, inter.woff2, both licences, check.py and pack.py under docs/product/phase1. The follow-up updates product scope, design, progress and decisions plus root progress and decisions. Resolve that commit with `git log -1 --format=%H --grep='Record Phase 1 preview evidence'`.

| Evidence on Linux x86-64 | Result |
|---|---|
| .venv/bin/python -m pytest -q | 138 passed in 16.10 s. Starlette test client deprecation warning. |
| npm --prefix dashboard run lint and npm --prefix dashboard run build | Both passed. npm warned about environment proxy configuration. |
| .venv/bin/python -m tests.dashboard_acceptance --chromium /tmp/chromium | Nine baseline checks passed including mobile audio, RBAC, recovery and session expiry. |
| PYTHONPATH="$PWD" CHROMIUM_PATH=/tmp/chromium .venv/bin/python dashboard/tests/live_health.py | Live health and review passed. |
| [Source and offline export checks](phase1/README.md) with CHROMIUM_PATH=/tmp/chromium, Python 3.12, Chromium 158.0.8127.0 | Both passed. Six views × five sizes, no document overflow. Inspected screenshot sheets. Exercised state recovery, mobile menus, playback, withheld media, conflict reload, filtering, resolution, campus navigation, date range, school registration and approval-to-install handoff. No HTTP requests observed in the preview. |

The standalone mobile run initially timed out because a transient review confirmation intercepted the next tap. The non-interactive message now ignores pointer events. Both suites passed on rerun. Distinct from the Phase 0 legacy smoke issue, which remains open and was not rerun here.

Checks cover simulated interactions and existing software only. No new real authentication, tenant enforcement, assistive technology certification, physical phones, WSL2, microphones, Jetson or classroom testing. Next action is review under D10. Re-submit any changed surfaces. Phase 2 has not started.

## Phase 1 · Review 02 · 28 December 2026

Local selina base faed1d9, upstream selina 7ed26f1, upstream main 2eaa990 already included. No open upstream PRs found at inspection. Commit 1c0793d7ff9aa297e3b8b6bdb6827689fa0a1c5e updates docs/product/{API_CONTRACT,ROLE_PERMISSIONS,ARCHITECTURE,IMPLEMENTATION_PLAN,ACCEPTANCE_CRITERIA,PRODUCT_SPEC,DESIGN_SYSTEM}.md and phase1/{README.md,preview.js,check.py}. Follow-up records D11 and progress in this directory. Resolve its SHA with git log -1 --format=%H --grep='Record Review 02 evidence'.

- All 21 Draft v1 method/path pairs matched exactly once against the inventory. Relative file targets, paired fences and git diff --cached --check passed. Read classguard/secure.py, schema.sql and dashboard/src/api.js. No production edits.
- Linux x86-64, .venv/bin/python -m pytest -q passed 138 tests in 21.95 s with a Starlette deprecation warning. System Chromium launcher lacked its binary. Used temporary Chromium 158.0.8127.0 from @sparticuz/chromium 158.0.1. .venv/bin/python -m tests.dashboard_acceptance --chromium /tmp/chromium passed nine existing checks.
- Ran [preview commands](phase1/README.md) with CHROMIUM_PATH=/tmp/chromium and the Review02 export. Source and standalone passed six views at five widths plus interaction tests. Inspected phone captures for activation, no assigned rooms and missing heartbeat. Synthetic UI only. No new server, hardware, full accessibility or real tenant validation. Legacy smoke issue unchanged.
- UX-02 awaits human design approval. API-01 and dependent work await Q09 and relevant owners. Next action is review only.

## 29 December 2026 · integration before Phase 2

Clean selina at e605cf5c1bd6930559b6ee4a4cd299d07110ba76 preserved in a local bundle. Fetched origin selina 7ed26f121d85a2f4def02ea58f407d6d35378311 and main 2eaa990a740c33b3bdc561df845b41fb1e5c5bab. Both merges in that order reported already up to date. Verified all three ancestors with git merge-base --is-ancestor. No conflicts, no pending work to restore, no main edits. No open PRs returned. The active software branch b8b507ec8685bf0a35a685395ea841109a213274 contains additional unmerged work. Its schema, account routes, dashboard changes, local test setup and Telegram integration remain separate.

Linux regression at this baseline passed 138 tests (.venv/bin/python -m pytest -q, 13.65 s), npm --prefix dashboard run lint and build, python -m tests.dashboard_acceptance --chromium /tmp/chromium (nine checks), and PYTHONPATH="$PWD" CHROMIUM_PATH=/tmp/chromium python dashboard/tests/live_health.py. TestClient deprecation and runtime-directory warnings. D12 allows Phase 2 independent work on SEC-01, ORG-01 and API-01.

### ORG-01 · disposable rehearsal

At 1047ff5, fetched software, software-accounts and software-database for comparison only. Reproduce with git fetch origin b8b507ec8685bf0a35a685395ea841109a213274 then .venv/bin/python -m evaluation.school_rehearsal (Linux pgserver with bundled pg_dump, pg_restore and psql). The pinned candidate SQL ran twice against temporary synthetic PostgreSQL. [Results](../../evaluation/school-rehearsal.json) show one deliberately unmapped device record, one role conversion and one surviving session. Both encrypted notes, five audit rows, replay keys, settings and credential bytes survived. Restored to a separate database, compared original roles, invalidated restored sessions and read both notes and audio with the original temporary key. No live data. The SQL is unapproved for deployment. Require verified mappings, quarantine and session invalidation before rollout.

Separately, git archive b8b507e classguard tests deploy into a temporary directory and run python -m pytest -q tests/test_accounts.py tests/test_schema.py tests/test_schools.py tests/test_secure.py there. 26 passed in 22.66 s on the candidate only. No changes to the team branch. This does not establish that selina has these routes.

### API-01 · candidate account journey

6fddbe4 contains the rollback rehearsal. A separate synthetic journey tested all 21 Draft v1 operations plus room assignment on the b8b507e candidate using a static mount, temporary database, local test server and random credentials. [Field inventory](../../evaluation/account-journey.json) excludes response values. Early reporting normalised literal path segments and included optional operations. Corrected the reporter to check the exact Draft table, then reran successfully. To reproduce on Linux from the selina root after fetching the pinned object, run the following.

```sh
set -e
root="$PWD"
archive="$(mktemp -d)"
git archive b8b507ec8685bf0a35a685395ea841109a213274 classguard tests deploy | tar -x -C "$archive"
(cd "$archive" && PYTHONPATH="$archive" "$root/.venv/bin/python" "$root/evaluation/account_journey.py")
```

Never run this candidate-only script against deployed services. It does not promote the team implementation to an approved API.

### SEC-01 · current continuation point · 29 December 2026

aa71b1e adds evaluation/account_journey.py and evaluation/account-journey.json. d70ee9d changes classguard/server.py, dashboard/src/{Session.jsx,api.js,Laptop.jsx,access.js,session.css} and dashboard/tests/browser_smoke.py. The earlier smoke failure is resolved. The secure fixture correctly shows unknown when mode is absent. Fixed obsolete selectors, including an ambiguous Harmless option/button. Restored a separate local laptop view with playback, review, confirmed deletion, socket refresh and a bounded fallback refresh. Unmarked 404 no longer selects the simulator.

Final Linux x86-64, Python 3.12, Chromium 158.0.8127.0 regression commands from the repository root with .venv active and CHROMIUM_PATH=/tmp/chromium:

| Command | Observed result |
|---|---|
| python -m pytest -q | 138 passed in 13.48 s, one TestClient deprecation warning |
| npm --prefix dashboard run lint and npm --prefix dashboard run build | Both passed |
| python -m tests.dashboard_acceptance --chromium /tmp/chromium --screenshots /tmp/latest | Nine checks passed |
| PYTHONPATH="$PWD" python dashboard/tests/live_health.py | Live health, review and stalled read recovery passed |
| PYTHONPATH="$PWD" CG_SCREENSHOTS=/tmp/newshots python dashboard/tests/browser_smoke.py | Passed. Eight synthetic restricted identities and unmarked 404 without incident reads or socket. Real disposable staff review, retention, audit and deletion. Local simulation playback, review and deletion. Inspected status and laptop renders at 1440, 768 and 360 px. |

**Phase 2 remains open.** The scoped implementation exists outside both requested tips. Next, re-fetch main and selina, confirm the team-approved source and Q01/Q03/Q09 decisions, compare against the candidate JSON and adapt scoped portal routing with Person 3 before deployment. Require confirmed identity migration, invalidation of legacy sessions, quarantine of unmapped data, installer attribution, scoped grants, and server-side isolation including subscriptions. Re-run migration, two-school and client regressions on the actual integrated branch. Do not duplicate Person 2’s router or enable fixed credentials or external clip delivery. No Phase 3–7 completion, hardware or live classroom results. Resolve this log revision with git log -1 --format=%H --grep='Document Phase 2 compatibility checks'.
