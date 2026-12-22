# Installation and hardware acceptance

**No Raspberry Pi, physical microphone, school Wi-Fi, physical phone or classroom was tested.** Run the laptop demonstration before deploying. Resolve institutional approval, consent and safeguarding requirements before involving people. See [privacy and roles](docs/SECURITY.md).

## Laptop demonstration

Use a Linux x86-64 computer or Ubuntu in WSL2 with Python 3.12 and venv, Node 24, npm, OpenSSL and a normal non-root account. Work on the Linux filesystem. From the repository root run **sh deploy/quickstart.sh**. Initial setup needs package access. The script builds the web app, creates short-lived certificates and a disposable database, starts the broker and verification process and replays a generated noise burst in a separate edge process. It prints a loopback URL and two random temporary credentials. Keep the terminal private.

Open the displayed address locally, sign in as teacher, press Enter in the terminal for another event, open the note, play the clip at a low volume and mark it harmless. Use a separate private browser session for the administrator to inspect the audit log and delete it. Type q in the terminal to stop and discard the demonstration database. After setup, use .venv/bin/python -m deploy.demo for an offline rerun. This mode explicitly selects rules. Use the original laptop fallback only on loopback with synthetic clips.

## Verification host

1. Use a maintained Linux host and an unprivileged service account. Install Python 3.12, PostgreSQL 14 or newer, Mosquitto 2.x, Node 24, OpenSSL and npm. Place the project under /opt/classguard. Run the following from its root. Model modes need their own pre-provisioned files and dependencies as described in [MODELS.md](docs/MODELS.md). For Mizar install the CPU wheels first, then both the model and server requirements in the service environment. Cache assets for the actual service user. Keep external model caches outside the repository.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-server.txt
npm --prefix dashboard ci
npm --prefix dashboard run build
```

2. Keep PostgreSQL local. Create OS accounts cg_owner and cg_service for peer authentication. In a fresh cluster a database administrator can run psql -f deploy/postgres.sql. Use the local peer method for these roles. As cg_owner, set CG_DSN to "host=/var/run/postgresql dbname=classguard user=cg_owner". Provision the key and two users as in [SECURITY.md](docs/SECURITY.md). The Store constructor creates its schema and key marker on first use. Do not run schema.sql by itself. Apply deploy/grants.sql as a database administrator connected to classguard. Transfer the raw key securely to the runtime owner cg_service with permissions 0600 and keep it outside the repository. Use only the restricted DSN for ongoing operation.
3. Issue separate certificate identities from a trusted local CA. The broker certificate must cover the private IP in its subject alternative names. Client certificates require clientAuth and exact common names edge and server. Each endpoint receives only ca.crt, its own role.crt and role.key in CG_TLS. The broker receives ca.crt, broker.crt, broker.key and deploy/acl under /etc/mosquitto/cg. Protect keys and allow the broker account to read its files. Use deploy/mosquitto.conf as the standalone config for a dedicated broker with no competing listeners. Test the service logs and deny all clients except the two provisioned endpoints. The demo CA and broker are disposable loopback fixtures.
4. Copy the common and server portions of deploy/.env.example into /etc/classguard/server.env, set private file permissions and replace the example addresses. For the browser install a trusted HTTPS certificate containing the actual hostname. Set CG_ORIGIN to the exact browser origin without a trailing slash and CG_BIND to the local LAN address. Restrict port 8883 to the paired clients and the dashboard port to designated staff devices. Block Internet egress during operation and disable swap, hibernation and crash dumps. Verify certificate trust on a second device. Never expose the legacy server.
5. Install deploy/classguard-server.service in /etc/systemd/system, reload systemd, then start the broker and PostgreSQL. Use sh deploy/service.sh start server and sh deploy/service.sh status server with appropriate system privileges. Set CG_VERIFIER explicitly. Use `CG_VERIFIER=local` with `CLASSGUARD_WHISPER` set to a preprovisioned local small directory and install `requirements-asr.txt`. For the acoustic-only profile set `CG_VERIFIER=acoustic`. Mizar is historical only. The local Qwen modes require an already-running offline Ollama with qwen3:4b loaded. Check service errors before replay. No automatic restart of a broken database connection is provided.
6. Stop the edge first, allow in-flight messages to finish, then use sh deploy/service.sh stop server. Stop broker and database only when dedicated and no longer needed. Use systemctl enable on the relevant unit only after acceptance and approval for unattended operation.

## Raspberry Pi 4

Use a 64-bit Raspberry Pi OS with Python 3.11. The dependency download check resolved AArch64 wheels including LiteRT 2.5.0, ONNX Runtime 1.32.0, NumPy 2.4.6, sounddevice 0.5.6 and paho-mqtt 2.2.0. The Pi has yet to import or execute them. Install libportaudio2, alsa-utils, python3-venv and OS updates. Create a cg_edge account with audio group access. Copy the classguard package, models, requirements-edge.txt and edge service files to /opt/classguard. The acoustic-only edge does not require PostgreSQL, Whisper, Ollama, the dashboard or server keys. Opt-in speech mode requires local ASR and additional approvals.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-edge.txt
arecord -l
.venv/bin/python -m sounddevice
.venv/bin/python -m classguard --check-mic --mic 1
```

Choose the correct USB input index in place of 1. Confirm the selected driver supports mono 16 kHz signed PCM16. The ten-second level check uses the existing listener and needs permission. Turn off automatic gain or noise enhancement when comparing settings. Do not save private samples. If the device cannot provide the format, configure the OS audio layer and verify resampling before continuing.

Copy only the common and edge portions of deploy/.env.example to /etc/classguard/edge.env. Use an IP address covered by the broker certificate. Install deploy/classguard-edge.service, reload systemd and run sh deploy/service.sh start edge. Use status and stop with edge for checks and shutdown. For a foreground test export the edge environment first and run .venv/bin/python -m classguard.edge --wav /private/approved.wav or .venv/bin/python -m classguard.edge --mic 1. WAV mode exits after processing and the dashboard eventually shows no signal.

## Acceptance record · all pending

- [ ] Record OS, device revision, microphone, gain, sample format and actual installed versions. Confirm swap, hibernation and core dumps are disabled.
- [ ] Verify clock synchronisation, private CA trust, broker ACLs and absence of Internet traffic. Demonstrate rejection with an unprovisioned client in the isolated test installation.
- [ ] Confirm silence stays local. Use approved staged sounds and compare actual clip boundaries, radio traffic and database entries. Verify no routine file output.
- [ ] Measure per-block processing time, CPU, memory, temperature, throttling, power and dropped audio over a sustained run. Record actual load and duration.
- [ ] Interrupt USB audio and Wi-Fi, restore each and restart the broker, database and Pi. Check service recovery, duplicates, stale messages and missed counters.
- [ ] Test phone login, HTTPS trust, locked-screen behaviour, playback, review, expiry, deletion and audit on the real LAN. Record separate onset-to-alert measurements with synchronised clocks.
- [ ] Obtain institutional approval and consent before any classroom work. Collect independent speakers and noise conditions. Review misses with staff and arrange a separate emergency procedure.

## Revision 2 hardware acceptance (pending physical execution)

- [ ] Before presentation: on laptop, provision small with `python -m deploy.provision_asr small /outside/repo/whisper-small`, set `CLASSGUARD_WHISPER`, run operational demo first; fallback remains available. Record latency and CPU/RAM separately when no other heavy processes run. Install FFmpeg with Flite and Node 24. Verify WSL2 and Windows browser manually.
- [ ] Pi baseline: keep semantic disabled; balanced acoustic profile by default. Record 500-ms frame processing p50/p95/max, capture gaps, temperatures, throttling, RAM, idle/network and sustained load. Use consented/generated audio only.
- [ ] Optional edge semantics: first measure tiny and small separately on real Pi with `--semantic-model /outside/repo/model --semantic-threads 2`. Confirm appropriate aarch64 wheels and actual real-time performance; not yet tested. If slow, leave off and explicitly acknowledge lexical-event limitation. Do not simply forward all speech. After approval service may use `CG_EDGE_ASR`; pair with `CG_VERIFIER=local`.
- [ ] Replay clean/noisy neutral lessons, cheering, distress, threat, impacts; negative hours and diverse consented staged speakers. Measure onset-to-visible alert p50/p95/max, error/skip/overload counters, retained evidence duration and no unintended egress. Check privacy and staff consent.
- [ ] Terminate database connection and broker while replaying generated events; ensure degraded state is visible and recover without duplicate IDs. Test full machine restart and outage longer than TTL; document expected lost candidates. Verify on physical phone, approved school network and secure credential/key storage.
