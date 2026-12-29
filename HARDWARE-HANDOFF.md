# Installation and hardware acceptance

**27 December 2026 — input confirmed by the team.** The Jetson is connected and receiving audio. It is an Orin Nano Developer Kit Super, 8 GB, with L4T R36.4.7 (JetPack 6) and Python 3.10.12. [JETSON-HANDOFF.md](docs/history/JETSON-HANDOFF.md) records the 24 December checks, before a microphone was connected, and describes an earlier single-device installation. The input source, running revision and capture settings for the new observation still need recording.

**Split deployment acceptance remains open.** Use an approved staged sound and trace its event ID through the edge candidate, MQTT exchange, verification decision, matching context, stored incident and authenticated browser review. Record any drops, gaps or expiry. A heartbeat alone cannot establish that a staff member received the incident. Physical LAN, handset, sustained load and classroom results remain pending.

Run the laptop demonstration before deploying. Resolve institutional approval, consent and safeguarding requirements before involving people. See [privacy and roles](docs/SECURITY.md).

## Laptop demonstration

Use a Linux x86-64 computer or Ubuntu in WSL2 with Python 3.12 and venv, Node 24, npm, OpenSSL and a normal non-root account. Work on the Linux filesystem. From the repository root run **sh deploy/quickstart.sh**. Initial setup needs package access. The script builds the web app, creates short-lived certificates and a disposable database, starts the broker and verification process and replays a generated noise burst in a separate edge process. It prints a loopback URL and two random temporary credentials. Keep the terminal private.

Open the displayed address locally, sign in as teacher, press Enter in the terminal for another event, open the note, play the clip at a low volume and mark it harmless. Use a separate private browser session for the administrator to inspect the audit log and delete it. Type q in the terminal to stop and discard the demonstration database. After setup, use .venv/bin/python -m deploy.demo for an offline rerun. This mode explicitly selects rules. Use the original laptop fallback only on loopback with synthetic clips.

## Verification host

1. Use a maintained Linux host and an unprivileged service account. Install Python 3.12, PostgreSQL 14 or newer, Mosquitto 2.x, Node 24, OpenSSL and npm. Place the project under /opt/classguard. Run the following from its root. Model modes need their own pre-provisioned files and dependencies as described in [MODELS.md](docs/MODELS.md). For operational semantics install requirements-asr.txt and provision the pinned model outside the repo as the actual service user. Acoustic-only needs no ASR. Historical Mizar dependencies are not required. Keep external model caches outside the repository.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-server.txt
npm --prefix dashboard ci
npm --prefix dashboard run build
```

2. Keep PostgreSQL local. Create OS accounts cg_owner and cg_service for peer authentication. In a fresh cluster a database administrator can run psql -f deploy/postgres.sql. Use the local peer method for these roles. As cg_owner, set CG_DSN to "host=/var/run/postgresql dbname=classguard user=cg_owner". Provision the key and two users as in [SECURITY.md](docs/SECURITY.md). The Store constructor creates its schema and key marker on first use. Do not run schema.sql by itself. Apply deploy/grants.sql as a database administrator connected to classguard. Transfer the raw key securely to the runtime owner cg_service with permissions 0600 and keep it outside the repository. Use only the restricted DSN for ongoing operation.
3. Issue separate certificate identities from a trusted local CA. The broker certificate must cover the private IP in its subject alternative names. Client certificates require clientAuth and exact common names edge and server. Each endpoint receives only ca.crt, its own role.crt and role.key in CG_TLS. The broker receives ca.crt, broker.crt, broker.key and deploy/acl under /etc/mosquitto/cg. Protect keys and allow the broker account to read its files. Use deploy/mosquitto.conf as the standalone config for a dedicated broker with no competing listeners. Test the service logs and deny all clients except the two provisioned endpoints. The demo CA and broker are disposable loopback fixtures.
4. Copy the common and server portions of deploy/.env.example into /etc/classguard/server.env, set private file permissions and replace the example addresses. For the browser install a trusted HTTPS certificate containing the actual hostname. Set CG_ORIGIN to the exact browser origin without a trailing slash and CG_BIND to the local LAN address. Restrict port 8883 to the paired clients and the dashboard port to designated staff devices. Block Internet egress during operation and disable swap, hibernation and crash dumps. Verify certificate trust on a second device. Never expose the legacy server.
5. Install deploy/classguard-server.service in /etc/systemd/system, reload systemd, then start the broker and PostgreSQL. Use sh deploy/service.sh start server and sh deploy/service.sh status server with appropriate system privileges. Set CG_VERIFIER explicitly. Use `CG_VERIFIER=local` with `CLASSGUARD_WHISPER` set to a preprovisioned local small directory and install `requirements-asr.txt`. For the acoustic-only profile set `CG_VERIFIER=acoustic`. Mizar is historical only. The local Qwen modes require an already-running offline Ollama with qwen3:4b loaded. Check service errors before replay. Broken sessions reconnect and revalidate the key on the next transaction; SQL statements and locks have deadlines. Failed inference is surfaced and the local isolated worker is recycled on a subsequent job. Startup model errors stop the process before health is advertised.
6. Stop the edge first, allow in-flight messages to finish, then use sh deploy/service.sh stop server. Stop broker and database only when dedicated and no longer needed. Use systemctl enable on the relevant unit only after acceptance and approval for unattended operation.

## NVIDIA Jetson edge (physical acceptance pending)

The Jetson replaces only the edge computer. Keep PostgreSQL, the broker, verification and dashboard on the verification laptop. It already has JetPack 6, so it does not need flashing.

### Compatibility matrix

| Device / system | Vendor software baseline | ClassGuard assessment |
|---|---|---|
| Linux x86-64 / WSL2 (Ubuntu 24.04 recommended) | Python 3.12, CPU; optional compatible NVIDIA CUDA 12/cuDNN 9 | CPU local demo and edge preflight; WSL2/physical GPU acceptance still pending |
| Orin Nano, Orin NX, AGX Orin | JetPack 6.2.x / L4T 36.x, Ubuntu 22.04, default Python 3.10; representative 6.2.2 stack CUDA 12.6, cuDNN 9.3, TensorRT 10.3 | **Preferred candidate**: native ARM64 CPU baseline; CUDA ASR conditional on actual CTranslate2 runtime and synthetic smoke test. Neither physically tested |
| Orin / Thor on vendor-supported JetPack 7 | Ubuntu 24.04, default Python 3.12; JetPack 7.0 Thor CUDA 13, cuDNN 9.12, TensorRT 10.13 | CPU compatibility candidate; pinned CUDA 12 runtime cannot be assumed to work with CUDA 13. Confirm exact release, CPU preflight first |
| Xavier NX / AGX Xavier, selected Orin with JetPack 5 | Ubuntu 20.04, default Python 3.8, CUDA 11.4, cuDNN 8 | Stock Python below project minimum 3.10. Separately managed compatible Python/runtime only after investigation; current CUDA pin not a match |
| Original Jetson Nano / TX2 on JetPack 4 | Ubuntu 18.04, default Python 3.6, CUDA 10.2 | **Not supported out of the box** (stock Python and modern ARM64 wheel ABI); do not install an unrelated JetPack or silently downgrade the operational model stack |

Vendor release/model list: [JetPack archive](https://developer.nvidia.com/embedded/jetpack-archive), [JetPack 6.2.2](https://developer.nvidia.com/embedded/jetpack-sdk-622), [JetPack 7](https://developer.nvidia.com/embedded/jetpack), [JetPack 5.1](https://developer.nvidia.com/embedded/jetpack-sdk-51). GPU requirements: [faster-whisper](https://github.com/SYSTRAN/faster-whisper#gpu), [CTranslate2](https://opennmt.net/CTranslate2/installation.html), [pinned wheel release](https://pypi.org/project/ctranslate2/4.9.4/). The actual pinned CPython 3.10 ARM64 wheel was downloaded during preflight. Static inspection found the diagnostic 'This CTranslate2 package was not compiled with CUDA support' and no direct CUDA library dependencies. Treat the stock ARM64 wheel as CPU-only unless actual runtime inference proves otherwise; CUDA may require a compatible [source build](https://opennmt.net/CTranslate2/installation.html#build-from-source) on the selected JetPack device, at the same runtime version. CTranslate2 and faster-whisper documentation differs on cuDNN versions; use the pinned runtime, vendor-compatible libraries and an actual inference probe rather than relying on a version label. No TensorRT conversion is introduced.

### Native edge installation

On the confirmed Jetson, use NVIDIA's supported JetPack installation procedure. Record the module, carrier and release; do not replace the system Python. Use a maintained 64-bit OS, Python 3.10+ (3.12 preferred when officially available), local service account, USB audio and a private network. On our Jetson, `bash setup-jetson.sh` covers the steps from `sudo apt` to `edge-setup.sh` below. ROS is installed there, so run `unset PYTHONPATH` in each new terminal first. On JetPack 6/7, run as a normal user:

```sh
cat /proc/device-tree/model
cat /etc/nv_tegra_release
uname -m
python3 --version
sudo apt update
sudo apt install -y git python3-venv libportaudio2 alsa-utils
git clone https://github.com/GSheng05/CAT304.git classguard-edge
cd classguard-edge
sh deploy/edge-setup.sh
arecord -l
.venv/bin/python -m sounddevice
.venv/bin/python -m deploy.edge_preflight --mic 1
.venv/bin/python -m classguard --check-mic --mic 1
```

Choose the actual USB input index/name instead of 1; check under the actual service account. The edge-only setup installs no database, Node, dashboard or broker. The preflight runs both acoustic models using generated silence and checks (optionally) the input format without opening the microphone. The separate ten-second level check uses live capture but does not store or transcribe it. Confirm mono 16 kHz signed PCM16; if unsupported, configure OS/ALSA resampling and rerun. Check audio-group access, USB power and whether another process holds the device. Do not save private samples. The edge installer requests binary wheels only; if installation fails, record package/ABI conflicts; do not bypass the check or substitute unverified inference providers.

Copy the code, bundled acoustic models and prepared venv to /opt/classguard by installing there (do not move a venv between paths). Create the unprivileged cg_edge account with audio-group access. Provide only the common and edge portions of deploy/.env.example in /etc/classguard/edge.env with private permissions. Configure the actual private IP covered by the broker certificate and separate edge certificate/key as above. Disable swap/hibernation/core dumps or verify no audio can spill to disk. Install deploy/classguard-edge.service in /etc/systemd/system, reload systemd and run:

```sh
sudo systemctl daemon-reload
sudo sh deploy/service.sh start edge
sudo sh deploy/service.sh status edge
sudo journalctl -u classguard-edge -n 80 --no-pager
# After acceptance, stop when no longer needed:
sudo sh deploy/service.sh stop edge
```

For foreground synthetic WAV testing export the same authorized edge environment and run `.venv/bin/python -m classguard.edge --wav /private/approved.wav --demo`. For live input use `--mic 1`. Do not expose private broker or dashboard ports to the Internet.

### Optional semantic mode and acceleration

Keep acoustic-only first, and pair the verification laptop with `CG_VERIFIER=acoustic`. Only enable opt-in speech screening with appropriate approval; provision the same model outside the repo on each host and pair with `CG_VERIFIER=local`.

```sh
.venv/bin/python -m deploy.provision_asr small "$HOME/classguard-models/whisper-small"
sh deploy/edge-setup.sh --semantic-model "$HOME/classguard-models/whisper-small" --semantic-device cpu
# After baseline CPU acceptance, evaluate automatic CUDA selection:
.venv/bin/python -m deploy.edge_preflight --semantic-model "$HOME/classguard-models/whisper-small" --semantic-device auto
# Require actual CUDA and fail explicitly if unavailable:
.venv/bin/python -m deploy.edge_preflight --semantic-model "$HOME/classguard-models/whisper-small" --semantic-device cuda
```

For persistent semantic operation install ASR in the /opt/classguard venv, set `CG_EDGE_ASR` to the read-only model path and `CG_EDGE_ASR_DEVICE=cpu` (default), `auto` or `cuda`. The CLI override is `--semantic-device`. The verification laptop remains CPU by default; `CG_SERVER_ASR_DEVICE` independently controls only its operational local verifier. GPU dependencies are not installed automatically. Only choose explicitly supported JetPack CUDA/cuDNN libraries; if CUDA preflight fails, use CPU or record the blocker. Auto tries actual runtime/device capability and a generated-silence inference, then falls back to CPU on recoverable initialization failure. Native crashes or later runtime inference errors remain visible and use the existing isolated worker failure/restart policy. A successful smoke test is not an accuracy or latency benchmark. Silero uses ONNX Runtime CPU and YAMNet uses LiteRT CPU in every mode.

## Acceptance record

- [x] Jetson connected and receiving audio, as reported by the team on 27 December 2026.
- [ ] Correlate an approved candidate, context and dashboard record on the split installation.

- [ ] Record OS, device revision, microphone, gain, sample format and actual installed versions. Confirm swap, hibernation and core dumps are disabled.
- [ ] Verify clock synchronisation, private CA trust, broker ACLs and absence of Internet traffic. Demonstrate rejection with an unprovisioned client in the isolated test installation.
- [ ] Confirm silence stays local. Use approved staged sounds and compare actual clip boundaries, radio traffic and database entries. Verify no routine file output.
- [ ] Measure per-block processing time, CPU, memory, temperature, throttling, power and dropped audio over a sustained run. Record actual load and duration.
- [ ] Interrupt USB audio and Wi-Fi, restore each and restart the broker, database and Jetson. Check service recovery, duplicates, stale messages and missed counters.
- [ ] Test phone login, HTTPS trust, locked-screen behaviour, playback, review, expiry, deletion and audit on the real LAN. Record separate onset-to-alert measurements with synchronised clocks.
- [ ] Obtain institutional approval and consent before any classroom work. Collect independent speakers and noise conditions. Review misses with staff and arrange a separate emergency procedure.

## Revision 2 hardware acceptance (pending physical execution)

- [ ] Before presentation: on laptop, provision small with `python -m deploy.provision_asr small /outside/repo/whisper-small`, set `CLASSGUARD_WHISPER`, run operational demo first; fallback remains available. Record latency and CPU/RAM separately when no other heavy processes run. Install FFmpeg with Flite and Node 24. Verify WSL2 and Windows browser manually.
- [ ] Jetson baseline: keep semantic disabled; balanced acoustic profile by default. Record 500-ms frame processing p50/p95/max, capture gaps, temperatures, throttling, RAM, idle/network and sustained load. Use consented/generated audio only.
- [ ] Optional edge semantics: first measure tiny and small separately on real Jetson with `--semantic-model /outside/repo/model --semantic-threads 2`. Confirm appropriate aarch64 wheels and actual real-time performance; not yet tested. If slow, leave off and explicitly acknowledge lexical-event limitation. Do not simply forward all speech. After approval service may use `CG_EDGE_ASR`; pair with `CG_VERIFIER=local`.
- [ ] Replay clean/noisy neutral lessons, cheering, distress, threat, impacts; negative hours and diverse consented staged speakers. Measure onset-to-visible alert p50/p95/max, error/skip/overload counters, retained evidence duration and no unintended egress. Check privacy and staff consent.
- [ ] Terminate database connection and broker while replaying generated events; ensure degraded state is visible and recover without duplicate IDs. Test full machine restart and outage longer than TTL; document expected lost candidates. Verify on physical phone, approved school network and secure credential/key storage.


### Phase 3 deployment profiles (physical acceptance pending)

| Profile | Jetson edge environment | Laptop server environment |
|---|---|---|
| Acoustic-only / most conservative | Omit CG_EDGE_ASR | CG_VERIFIER=acoustic; omit CLASSGUARD_WHISPER |
| Semantic-enabled (approved synthetic testing first) | CG_EDGE_ASR=/opt/classguard-models/whisper-small; CG_EDGE_ASR_THREADS=2; CG_EDGE_ASR_DEVICE=cpu | CG_VERIFIER=local; CLASSGUARD_WHISPER=/opt/classguard-models/whisper-small; CG_SERVER_ASR_THREADS=4 |
| Lightweight edge experiment | Provision **tiny** in a separate directory; CG_EDGE_ASR points to tiny; measure 1–4 CPU threads | Keep local **small** on laptop |
| Historical comparators | WAV only; explicitly legacy profile if reproducing older experiments | Explicit comparator via deploy.demo --probe-verifier; not operational service |

On each semantic host install `requirements-asr.txt` in its existing venv. One-time online provisioning:
```sh
.venv/bin/python -m deploy.provision_asr small /opt/classguard-models/whisper-small
# Optional Jetson experiment, not equivalent accuracy:
.venv/bin/python -m deploy.provision_asr tiny /opt/classguard-models/whisper-tiny
```
Upgrade both the edge and server together so they agree on the extended candidate headers. The service account needs read access. The operational server requires an explicit valid CLASSGUARD_WHISPER directory containing the four provisioned files; the edge validates its opt-in directory too. Do not use service root, share private keys, or put ASR models in the repository. Verify offline startup and logs with `journalctl -u classguard-edge -u classguard-server`. systemd can restart a startup failure, but an absent model must be provisioned or explicitly switch to acoustic profile; never claim semantic coverage.

Hardware-only acceptance, with generated or consented audio: record OS/architecture, actual package versions and CPU model; confirm USB microphone rate/levels/gaps; run one hour minimum sustained capture and log edge heartbeat skipped/error/overdue/drop counters; compare Small/Tiny RTF, peak resident memory, CPU utilization and free RAM; capture temperature/throttling and USB power draw under both modes; repeat latency against known onset (at least 20 trials for useful tail estimates), check clock sync, disconnect/reconnect broker and PostgreSQL, power-cycle only isolated dedicated hardware, check exact evidence playback and no routine-audio storage; test HTTPS/login/review from physical phone on private LAN. Fail the profile if capture gaps, persistent model failure, memory pressure, overheating or intolerable false negatives occur. Jetson, laptop RTX 3050, actual mic, physical phone and classroom tests are not performed here.

## Dashboard release · physical acceptance pending

- [ ] Install the Jetson profile and verify microphone capture and sustained input.
- [ ] Measure real-device edge latency, CPU, RAM, temperature and power under load.
- [ ] Interrupt and restore the physical network and broker connection.
- [ ] Confirm HTTPS certificate trust and dashboard access on a physical phone.
- [ ] Review evidence playback, expiry and staff permissions on that phone.
- [ ] Obtain institutional approval and consent before any real-world audio evaluation.

The software screenshots and loopback tests do not establish physical device performance.

## Jetson-specific physical acceptance additions (all pending)

- [ ] Record model/carrier, JetPack/L4T, kernel, Ubuntu, Python, glibc, package versions and accelerator libraries; preserve preflight output for CPU and optional CUDA.
- [ ] Select USB mic and verify actual live 16 kHz input, capture gap counters, disconnect/reconnect, and service account permissions.
- [ ] Compare CPU/auto/explicit CUDA using the same frozen synthetic WAV set and model; record confusion matrices, misses, skips, processing and onset-to-alert p50/p95/max. Do not treat changes in quantization as equivalent detection without evidence.
- [ ] Run at least one hour continuous authorized synthetic/replay workload under deployment power mode; record RAM, CPU/GPU usage, temperature, throttling, power, last heartbeat, failed windows, queue pressure and dropped candidates. Use Jetson's `tegrastats` where available (not nvidia-smi as a requirement). Retain numeric diagnostics only, never routine audio.
- [ ] Repeat with MQTT interruption, process restart, USB interruption, power cycle and restored connection; compare committed incident IDs and any expected expired work. Securely test phone access, certificate trust, staff review and retention on an approved LAN.
- [ ] Explicitly reject a profile if latency, thermal behaviour, privacy, detection or stability criteria fail; an untested profile is not approved for deployment.
