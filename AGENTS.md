# ClassGuard contributor instructions

Read [the 29 December handoff record](docs/product/PROGRESS.md#team-integration) first. Use principal for all school administration. Keep the original migration conversion. D12 authorises premium implementation and D14 authorises this software integration. Neither authorises competing account implementations or breaking v2 proposals.

Applies to humans and automated sessions throughout this tree. Begin each task here. Work in GSheng05/CAT304. Make your own branch from the latest **software** and open a pull request back into **software**. Only the final, tested version goes from software to main. No direct pushes to software or main, force pushes, fork substitution or resets of others’ work. Ask the person you are helping before every push.

## Before editing

1. Read [product scope](docs/product/PRODUCT_SPEC.md), [progress](docs/product/PROGRESS.md), [decisions](docs/product/DECISIONS.md) and the relevant phase in the [plan](docs/product/IMPLEMENTATION_PLAN.md). Check the [history](docs/history/PROGRESS.md) and [engineering decisions](DECISIONS.md) for constraints. Follow the linked design, architecture, role, API and acceptance documents for affected IDs. Read applicable nested instructions.
2. Inspect branch, remote, status, staged and unstaged changes, upstream tips, recent commits and active PRs. Fetch upstream main and software. Treat origin/software as the team integration baseline under D14. Change main and software through pull requests only. Compare ancestry and affected paths. Identify existing tests and dependencies. Stop conflicting edits, preserve local work and reconcile with contributors before proceeding.
3. State phase, requirement IDs, affected interfaces and validation. Treat unknown decisions as open. Resolve scope using the source crosswalk, never memory alone. Never grant a new role existing privileges by analogy. Record approved changes with provenance and superseded IDs. The latest premium brief controls design/navigation only.
4. Respect the phase boundary. Phase 0 is audit and specifications only. Phase 1 produces review artifacts. No broad frontend implementation until the [approval gate](docs/product/DESIGN_SYSTEM.md) is recorded. A submitted preview or a passing build alone cannot authorize implementation.

## Collaboration and safety

- Respect Person 1, Person 2 and Person 3 boundaries. Person 1 coordinates schema, grants and shared interfaces. Person 3 owns website workflows. Person 4 handles server integration, Jetson, Raspberry Pi, Telegram, the laptop scripts and validation. Person 2 implements account routes in `classguard/accounts.py`. Coordinate the minimal registration inside `classguard/secure.py:create_app` **before** `app.mount()`. Do not duplicate login/session logic, edit another owner’s code unilaterally or assume ownership of unresolved surfaces. Confirm shared schemas, auth and API contracts with all affected owners first.
- No facial recognition, student profiling, unnecessary surveillance or unsubstantiated safety, performance or compliance claims. Multi-school isolation and assigned-classroom checks must cover HTTP, WebSocket, exports, search, evidence and notifications.

- Check the [coordination map](docs/product/PROGRESS.md) before touching shared files. Discuss payload, ACL, model, schema or auth changes with both producers and consumers. Keep migration, contracts, fixtures and rollback instructions together. Keep experimental data separate from held-out evaluations.
- Preserve local processing, bounded volatile audio, candidate-only exchange, mTLS, strict message validation, external encryption keys, protected staff evidence, retention and attributed audit. Enforce authorization on the server for every read, write and subscription. Keep staff decisions human. Use synthetic or appropriately authorised evidence. Never commit secrets, private recordings, sensitive logs, model downloads or generated builds.
- Preserve quickstart, both demos and teammate work. Keep the legacy laptop service confined to its documented use. Do not edit shared reports, change deployment topology or replace models incidentally.

## Before closing a phase

Run relevant regression and integration checks from the [acceptance register](docs/product/ACCEPTANCE_CRITERIA.md). Record exact commands, environment, results, failed/skipped checks, limitations, changed paths, base and delivery commit references, open work and next phase. Use a follow-up log entry or immutable Git history for the delivery SHA. Update progress, decisions and affected specifications together. Never close a requirement without implementation and validation evidence. Separate simulated, software and hardware evidence. Review the staged diff and verify the upstream ref after publication. Report permission failures explicitly.
