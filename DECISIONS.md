# Decisions requiring review

1. **Historical Phase 1 decision (superseded).** Keep the proposal as the reference. At that point the server selected Mizar unless the operator explicitly chose another mode. A missing model stops startup. The original laptop path remains available for comparison and must stay on loopback.
2. **Use two audio messages.** Send only the last ten seconds first. Ask for a frozen longer window after a positive verdict. Exact length and suffix checks prevent partial evidence. This adds a round trip and can lose evidence during an outage. A trigger during warm-up has less history.
3. **Keep speech local to the candidate.** The prototype knowingly misses quiet risks. Forwarding every conversation would change the privacy model and requires a separate team decision. General hum suppression, post-trigger capture and threshold tuning need trials.
4. **Keep scores honest.** The model supplies no validated safety probability. The project uses explicit severity and an abstention rule. A high-only policy suppresses all Mizar notes. Never report YAMNet label scores as confidence of bullying.
5. **Do not approve Mizar for field use on this evidence.** Four direct speech probes produced the same category regardless of speech within each method. Reversing choice order did not resolve this. Full-sentence ranking disagreed with both orders. The comparison pipeline can extract words but Qwen exceeded ten seconds on both positive examples. Candidate-only Whisper plus rules is a useful next comparator for review. It still missed every untriggered example by design. Any substitution requires team and supervisor approval.
6. **Use explicit demo fixtures.** The impulse was selected to exercise an acoustic rule and will generate a potential hazard note. It is a known artificial false alarm, useful for demonstrating review and deletion. No model or database mocks are required on that path.
7. **Separate public code from evidence.** A trusted private broker and local database are required. The split server refuses public broker IPs and remote database hosts. Telemetry is disabled before runtime import. Enforce egress restrictions on the final installation as well. A database owner can change audit protections. Storage-level erasure, audit lifecycle, privacy review and access to backups require institutional controls.

## Revision 2 · superseding decisions (22 December)

1. Split category pathways rather than globally lowering one threshold. Inspect fold 5 development peaks: glass often maps to Breaking/Shatter, while laughter may map to scream/cry; low energy blocks were also skipped. Retain broad trigger 0.20, add specialist 0.15 and lower analysis floor from −40 to −55 dBFS, capture one-second post-roll. Retrospective fold 4 gate recall 4/8 → 6/8, end-to-end recall 1/8 → 6/8, one negative alert in both runs. Cannot infer real hazards from proxies; category is possible hazard/review. Reject a universal lower trigger (old quiet speech still cannot be recovered reliably, and many false candidates).
2. Replace Mizar as operational default. Prior four-item evidence: 4/4 abstentions; prior median CPU Mizar 6.758 s, Whisper+rules 2.664 s, Whisper+Qwen 15.551 s, hybrid 9.772 s. Run 16 synthetic variants on tiny and small with same policy; small end-to-end 8/8 positives, tiny 6/8. Select small for laptop demo and independent server verification; tiny has much lower CPU/RAM and may be considered on Pi only after hardware validation. Do not assume GPU access. See model cards, artifact hashes, versions and full results in docs/MODELS.md and evaluation/revision2-*.json. Preserve earlier model modes for historical reproduction, not operational dependencies.
3. Calm threats require speech semantics. Choose opt-in edge-local ASR, bounded utterances, no display/log of ordinary text, only phrase-matched candidate audio leaves edge, no continuously forwarded speech. Increased local processing/privacy exposure, possible missed contextual threats, ASR hallucinations, queue skips. Consent and school approval still required. No cloud AI; default edge stays acoustic. Reject blanket forwarding or silent ASR fallbacks. Accepted acoustic note can survive ASR error with explicit degradation; pure speech failure is visible, not a negative verdict.
4. Independent health publication and in-flight deduplication. Report captures, edge queue losses, model failures, overdue inference, server queue and policy suppression; avoid repeated work due to MQTT retries. Reconnect local database for later operations only, revalidate key marker, do not retry ambiguous writes automatically. Still no hard process isolation around hanging native inference; prolonged outages can lose events. Sticky counters may require operator restart after diagnosis.
5. Keep old deterministic demonstration as fallback; run real local model speech demo separately. Measured first real-time loopback browser speech alert 15.87 s under concurrent CPU workload, not below ten seconds; do not hide the failure. Four-edge-thread replay with no concurrent evaluation reached 8.82 s, but thread count and load differ; further repeated latency distributions and actual Pi/laptop acceptance needed. Do not change threshold/holdout labels to force success.


## Phase 3 · system hardening (22 December 2026)

- Re-read Initial Project Proposal (Group6_CAT304 Project, tab t.0): local two-tier Raspberry Pi/laptop, 30–60 seconds volatile history, candidate-only local MQTT, verified evidence and under-ten-second dashboard alert. Do not edit shared report. Keep Phase 2 Whisper Small (CPU int8) and acoustic/Silero/YAMNet paths; no evidence for another model rewrite.
- Semantic context: send only matched utterance (up to six seconds); keep eight additional seconds of preceding audio in RAM for accepted evidence. Exact block offset/count verified against candidate. Existing quiet endpoint supplies up to one second post-roll; avoid extra wait on continuous speech given latency. Rejected sending extended context immediately, collecting ordinary transcripts persistently, or waiting several extra seconds after every trigger.
- Cross-path duplicate suppression uses estimated time overlap, same category and severity; accepted records only, bounded RAM. Rejected broad temporal suppression across all categories because a coincident second incident or escalation could be missed. Restart-spanning logical duplicate handling remains unresolved; exact MQTT-event IDs remain database-idempotent.
- Spawned local inference process per tier, prewarm before capture, eight-second model-call deadlines, bounded restart budget. Hard timeout means failure, not a benign prediction; independent status/heartbeat and sticky failure counts. Rejected Python thread cancellation because a native ASR hang can outlive it. Local process memory/IPC add overhead; no new audio files.
- Absolute WAV replay pacing simulates independent microphone capture instead of adding 500 ms of waiting after every inference frame. Prior latency data remain unchanged and are not directly comparable on capture scheduling. No alert-onset claim from timestamp estimates: actual generated-source/browser benchmarks use known onset.
- PostgreSQL statement/lock deadlines supplement reconnect; no blind transaction replay. Single-host Aedes and ephemeral PostgreSQL are not real Mosquitto/Pi acceptance.

- Frozen Phase 3 challenge shows direct-verifier false negatives and false alarms for quotation, indirect threat and health lesson context; final combined gate recall 7/12, precision 7/10. Retain frozen thresholds/rules for honest held-out evidence. Future linguistic redesign requires new tuning data and then new unseen evaluation, not tuning to this set.
- Repeatable browser replay: four edge threads p50 10.132 s (two runs), two threads p50 10.571 s (two runs), versus one 14.160 s run under concurrent challenge. ASR dominates, not MQTT or DB. Keep Small and independent re-verification; do not trade evidence quality/privacy for an apparently better deadline. Set four threads for the laptop synthetic demo, retain two on candidate Pi profile pending hardware. This sample is too small to establish reliable tails; target remains unmet.
- Explicit local model startup validation requires all four pinned directory artifacts. Historical comparators have larger 25-second call and 240-second initial warm-up budgets for reproducibility, not operational suitability. Dashboard continues to display degraded when notes cannot load despite websocket status.

## Dashboard release · 22 December 2026

- Retain FastAPI, PostgreSQL and React. Add bounded server queries and a small metadata migration to avoid downloading the entire evidence set. Category names are now searchable metadata; transcripts and audio remain encrypted. Existing installations require an owner-run backfill.
- Keep uncertain reviews unresolved. Revision checks prevent two staff sessions from silently overwriting each other. The append-only audit provides review history.
- Use actual audio playback controls without decorative waveforms. Desktop notifications are opt-in and generic. In-app notifications remain bounded to 100 in the active tab.
- Preserve the existing detection models. The dashboard work supplies no evidence that a model replacement improves detection. Report synthetic demonstrations separately from classroom accuracy.
- Recent faults influence operational state for 60 seconds. Historical counters remain visible. Active errors and missing dependencies still degrade the state.

### Proposal alignment

The Group 6 CAT304 initial proposal, sections 3, 5.1 and 9, specifies a Pi 4 acoustic gate, a local verifier, a volatile 30–60 second buffer, encrypted retained evidence, staff alerts within ten seconds and evaluation of precision, recall, F1 and false alarms per hour. The current implementation retains those boundaries. Whisper Small and rules replace the proposed Mizar verifier because the historical controlled comparison found Mizar abstained on all four speech samples. The repeated browser benchmark still exceeds ten seconds on some runs. Physical Pi and classroom performance remain unverified.

The sequential three-run browser benchmark did not consistently meet the ten-second objective. Retain the operational model pending broader measurements. The first 30-minute replay failed without saved counters. Add explicit failure-reason capture and retain both the failed record and the successful instrumented repeat. The latter does not establish classroom accuracy or Pi performance.

## NVIDIA Jetson migration (23 December 2026)

The supervisor replaced the proposed Raspberry Pi edge with NVIDIA Jetson. Preserve split laptop verification, MQTT, PostgreSQL, RBAC, evidence policy and dashboard. The exact model is unconfirmed, so avoid treating Nano, Orin and Thor as equivalent. Select CPU first, with current acoustic inference providers unchanged. Add independent opt-in local ASR device choices; CPU int8 remains the validated baseline. CUDA availability is probed through CTranslate2 and generated-silence inference; auto may fall back on a recoverable initialization failure, explicit cuda fails visibly. Later inference failures still use the existing isolated worker model, not a fabricated safe result. Backend reported by the worker is passed as bounded telemetry. Do not install CUDA/ONNX GPU/TensorRT automatically or convert YAMNet/Silero: no hardware results justify that complexity. Pinned ASR dependency versions and detector thresholds remain unchanged. JetPack 6.2.x on supported Orin is a plausible initial deployment candidate, not a confirmed device or measured result. Older JetPack Python/ABI/CUDA limitations and JetPack 7 CUDA 13 compatibility are documented in HARDWARE-HANDOFF.md. The historical Phase 3 evidence remains unchanged; compare CPU and CUDA accuracy and tail latency on frozen tests before claiming benefits.

## Distress sounds (26 December 2026)

The edge already sent crying, whimpering, shouting, yelling, groaning, slapping, banging and thuds, but the server discarded them. The server now records them as "Possible distress". Only the laptop changes: every label was already in `CONCERN`, so the edge and the message format stay the same. A label added on the edge alone, such as "Baby cry, infant cry", would make the server reject the whole message.

| Evidence in the candidate clip | Result |
|---|---|
| Distress sound at 0.20 or more, with no speech or ordinary words | Possible distress, review |
| Same sound with concerning words ("I need help", "stop it", "it hurts") | Possible distress, high |
| Same sound with a review phrase ("leave me alone") | Phrase category, raised to high |
| Screaming at 0.30, breakage, alarms and existing high phrases | Unchanged |

Whisper transcribes and fixed rules decide the level. No language model is added. Repeated review-level distress sounds within 30 seconds make one item; high-priority notes are never merged by this rule.

Limits: 0.20 is provisional and equals the default edge trigger. Of 48 acted CREMA-D voices, one angry clip was flagged and no happy, fearful or neutral clip was. No real crying, banging, laughter or classroom noise has been measured, and shouting and banging are expected to cause false alarms. The clip ends about one second after the sound first triggers, so later words are linked to it only if the sound continues. Keep the edge at `--threshold 0.2`: a lower value can trigger early on a faint sound and then wait five seconds.

## Sounds and words in one alert (28 December 2026)

Team testing found that crying while saying "help me" gave a phrase alert with no sound labels. The edge has two separate paths, and the speech path always sent an empty sound list. It now sends the YAMNet peaks from the words and up to five seconds before them. The message format already allowed this, so old and new versions can still talk to each other, but both devices need this version for the full result.

- A sound scoring 0.10 or more is named in a phrase alert. Raising the level still needs a distress sound at 0.20.
- Milder words ("I need help", "stop it") are now sent by the edge when a distress sound was heard with them. Before, they were caught only if they fell inside the short sound clip.
- "Stop bullying me" (him, her, them, us) is a new review phrase.

One event can still make two alerts: a quick review alert for the sound, then a high alert with the words and the sound. The first is kept so that crying without words is not delayed by Whisper.

## Raspberry Pi as a wireless microphone (28 December 2026)

- The Jetson stays the only device that runs detection. A Raspberry Pi 4 with a webcam replaces the microphone plugged into it (`--mic node`, `classguard/node.py`). The local microphone still works.
- **Privacy change to review.** Decision 3 kept all ordinary speech on the device that heard it. Classroom sound now crosses the network from the Pi to the Jetson all the time. It is encrypted, both devices prove who they are, and the Pi stores nothing. The team, supervisor and school need to accept this.
- The link has its own certificates, separate from MQTT, so a stolen Pi cannot log in to the broker.
- A direct TLS connection was chosen over sending this audio through MQTT. The broker runs on the laptop, so all sound would have gone there first.
- First worked on a real Raspberry Pi 4, USB microphone and Jetson over a phone hotspot on 29 December 2026. Spoken calls for help were saved 4.6 to 6.5 seconds after each clip was cut. 4 of 269 speech checks failed, and the cause is not confirmed. Set distances and a long run are not measured yet.

## Product Phase 1 · 28 December 2026

[Design submission D10](docs/product/DECISIONS.md) records proposals only. Human approval is pending.

## Product implementation · 29 December 2026

[Decisions D12 and D13](docs/product/DECISIONS.md) record design authority and separate session boundaries. Preserve the production school integration gate.

## Telegram alerts (29 December 2026)

- **Privacy change to review.** The system was fully local. With Telegram on, the alert type, room and time go to Telegram, outside the school. Recordings, transcripts and the matched phrase do not. It is off by default and each person opts in.
- Staff connect with a one-time code from their signed-in session. A bot cannot start a chat from a phone number.
- Alerts are queued in the same database transaction as the incident, inside a savepoint, so a restart does not lose a message and a Telegram fault does not lose an incident.
- The server polls Telegram instead of receiving a webhook, so the laptop needs no public address.
- Telegram follows the dashboard's access rules: same school, active account, and a teacher's own rooms. They are checked when an alert is queued and again when it is sent. If the rules in `secure.py` change, change `ALLOWED` in `telegram.py` too.
- Recordings can also be sent to Telegram, but only when a school's principal turns it on. This is for demos with the team's own voices. It weakens retention and playback logging, so it needs approval before any real use. A **Listen** button that opens the dashboard is the intended long-term option.
- Responding is saved on the incident, so Telegram and the dashboard share it. A response or a review stops the 2-minute reminder to principals. Reminders are for high priority alerts only, to limit noise. One response covers the same room for 10 minutes.
- `cg_notes` has two new columns that the server always reads. Run `deploy/telegram-migration.sql` before upgrading an existing server, even if Telegram is off.

## School integration · 29 December 2026

[D14](docs/product/DECISIONS.md) records the authorised software integration, principal migration, room-level access and transfer safeguards. Use the [school runbook](docs/SCHOOL-UPGRADE.md) before deployment.

## Approved portals · 29 December 2026

[D15](docs/product/DECISIONS.md) records the React migration and Person 3 reconciliation scope.

## Production workspace review · 29 December 2026

[D16](docs/product/DECISIONS.md) records the public route split, responsive role workflows, browser session synchronisation and team diagram integration.

## Temporary public demo link (29 December 2026)

- **Privacy change to review.** Off by default. While it runs, pages and alert details pass through Cloudflare, which can technically read them. Recordings are blocked unless someone turns them on.
- The server still accepts only its own local address. A separate program, `laptop/scripts/public_gateway.py`, accepts the one public address and passes requests on. It keeps no cookies, so visitors' sign-ins cannot mix.
- It limits sign-in and registration tries for each visitor, because the server sees every public visitor as one address.
- It works with Tailscale Funnel or a Cloudflare quick tunnel. Both are free. Tailscale ends the encryption on the laptop and keeps one address, and was tested over the internet on 30 December 2026. New Cloudflare links never became reachable. This is for demos, not for real use.
