# ClassGuard · Design review 02

Open [index.html](index.html) in a browser with JavaScript enabled. The dark strip is a review tool outside the product. Switch screen and state independently. The circular arrow resets all changes. Resize to compare desktop with phone. The exported single file also works offline. Use fictional inputs only.

## Paired views and walkthrough

The same source renders each pair. Append the fragment to the file URL. For matching captures use 1440 × 900 and 390 × 844. The test also captures 1366 × 768, 768 × 1024 and 360 × 740.

| View | Desktop task | Phone task | Related scope |
|---|---|---|---|
| [Public website](index.html#public) | Read the local processing explanation, submit a fictional registration and open its queue entry | Open navigation, FAQ, invitation and demo sign-in | WEB-01 |
| [Operator](index.html#operator) | Inspect offline, degraded and unknown devices. Filter installations, search 40 and bind the device | Review the compact queue and open the service detail | OPS-01, SNS-01 |
| [Principal](index.html#principal) | Compare Today with seven days. Drill into chart dates. Approve #41 and switch to Operator to install it, or reject it and verify it stays out of the queue | Check open cases and current coverage separately | PRI-01 |
| [Teacher](index.html#teacher) | Check the assigned rooms, request history and alerts. Acknowledge a case without media permission | Review the first urgent item, return to the list and filter by room | TEA-01 |
| [Campus Explorer](index.html#campus) | Change floors, try Arts Block with unspecified level, switch grid/list, inspect 1A and open the case | Start with a list, select a room and inspect the focused detail | CAM-01 |
| [Investigation](index.html#incident) | Search by room, play or seek the generated tone, add a fictional note, assign, escalate and review | Use Incident list then open a result and return with the query intact | INV-01 |

All six demonstrate UX-01 and are submitted together for UX-02. Related scope identifies future workflows, without certifying implementation. Use [design direction](../DESIGN_SYSTEM.md) and [permission matrix](../ROLE_PERMISSIONS.md) during review.

## States and boundaries

- Loading, empty, offline with retry and restricted replace the body on every screen. Investigation adds no grant, expired, unsupported and conflict. In conflict, acknowledge and reload the newer review. Default investigation opened from the toolbar demonstrates a Principal with a separate media grant. Teacher entry withholds media and privileged actions.
- The waveform uses peak amplitudes from the same six-second generated PCM tone as playback. The text is a separate fictional example. No microphone, live APIs, analytics, model output, real accounts, persistent storage or permission enforcement. Review controls can switch roles. This file must never receive real school data.
- The classroom image is AI-generated and illustrative. Inter Latin variable and Lucide SVGs are local with their licence files. Dates use MYT. Public contact details remain undecided. Account, report, audit and service panels show limited examples. Production forms, pagination, exports and lifecycle integrations remain in future phases.

## Reproduction

From the repository root with Python, Playwright and Chromium installed, set CHROMIUM_PATH if using a system binary. Use a directory outside the repository for captures.

```sh
python docs/product/phase1/pack.py /tmp/ClassGuard-Phase1.html
python docs/product/phase1/check.py /tmp/screens /tmp/ClassGuard-Phase1.html
python docs/product/phase1/check.py
```

Review the paired layouts, information hierarchy, action wording, evidence boundaries, status colours and mobile navigation. Record the reviewer, decision, date, exact revision and any requested changes in [decisions](../DECISIONS.md). Approval cannot be inferred from testing.

## Review 02 · pending contract and layout decisions

Use Sign in → View invitation → Accept demo invitation to see registration without room access. The separate Teacher preview uses an already assigned account. Approve a school in Operator and reopen the row to see the separate activation step. Approve #41 in Principal, then install as Operator and compare coverage with the original five online devices. A new installation stays unknown. Reset and reject #41 to inspect the reason and absence from the Operator queue. Reason options and required fields are illustrative. See [contract questions](../ROLE_PERMISSIONS.md#draft-v1-exceptions--pending-v2).
