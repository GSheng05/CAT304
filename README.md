# ClassGuard · two-tier development branch

**Demonstration only.** The new path runs a separate acoustic edge, private MQTT broker, local verifier, PostgreSQL and authenticated React dashboard. No Pi is required for the generated-audio demonstration. Hardware, field accuracy and deployment approval are pending.

## Active branch: `selina` (do not merge before review)

### Operational synthetic speech demonstration

This mode runs the selected local Whisper small + deterministic rules verifier at the server and an explicitly opted-in, local speech gate at the edge. Neither the ordinary transcript nor ordinary speech candidates leave the edge. The rule system is English-oriented and imperfect. No classroom use is authorised by this demonstration.

On Linux/WSL2 x86-64 with Python 3.12, Node 24, npm, OpenSSL and FFmpeg (with Flite):

```sh
# One-time online provisioning (public model only, no audio uploaded).
python3 -m deploy.provision_asr small "$HOME/classguard-models/whisper-small"
export CLASSGUARD_WHISPER="$HOME/classguard-models/whisper-small"
# No model downloads during inference; keep inference offline.
sh deploy/quickstart.sh --semantic-model "$CLASSGUARD_WHISPER" --semantic-threads 4
```

The demo checks a generated ordinary lesson and a generated spoken threat, opens a local staff dashboard, and lets you review the alert. For the automated acceptance test use `--check --browser` after installing Chromium for Playwright. This is not human threat ground truth. Server inference and edge ASR are separate CPU processes. Phase 3 isolates both ASR workers with deadlines, adds approved contextual evidence, cross-path deduplication and stage timestamps. Physical Pi testing, sustained real speech and consistent under-ten-second delivery remain acceptance gates. See TESTING.md for actual measurements.

### Dependency-light fallback demonstration

Use a non-root Linux x86-64 terminal or Ubuntu on WSL2 with Python 3.12, venv, Node 24, npm and OpenSSL. Start in this directory.

```sh
sh deploy/quickstart.sh
```

The terminal displays a local URL and temporary sign-ins. Press Enter after signing in to replay a generated noise burst. Review it as harmless. Use q to stop. The demo explicitly uses acoustic rules. It demonstrates data flow and deliberately creates a false alarm. The fallback explicitly uses the historical `legacy` edge profile and `rules` verifier. The standalone server now defaults to `local` (pre-provisioned ASR required), or use `--verifier acoustic` for an explicitly acoustic-only deployment; no semantic detection in that mode.

Deployment environment profiles are in [HARDWARE-HANDOFF.md](HARDWARE-HANDOFF.md) and `deploy/.env.example`. The default server profile is local Whisper Small, the default edge is acoustic-only. Neither a missing model nor a failed inference is a safe verdict.

[Progress](PROGRESS.md) · [Architecture](ARCHITECTURE.md) · [Test evidence](TESTING.md) · [Setup and Pi checklist](HARDWARE-HANDOFF.md) · [Chapter 3–6 figures](docs/REPORT.md) · [Security](docs/SECURITY.md) · [Decisions](DECISIONS.md)

## Original single-process laptop fallback

The following instructions describe the original comparison build only. Keep it on loopback, with synthetic material. It transcribes ordinary speech, has no user authentication and uses SQLite. Its performance statements come from the prior handoff.

Listens through a microphone, labels sounds, transcribes speech, and uses a
local AI model to note moments a teacher may need to look at. Everything runs on
this computer. This is a student prototype, not a safety system.

    microphone -> 60 s memory buffer -> sound labels (YAMNet) + speech check (Silero)
               -> transcript (Whisper) -> fixed rules + local AI (Qwen3 in Ollama)
               -> encrypted note and recording -> dashboard

## Start

Keep the project in a short path such as `C:\ClassGuard`; Windows cannot load the
speech library from very long paths. Install Python 3.10-3.12, Node.js and Ollama,
then run these in this folder:

    powershell -ExecutionPolicy Bypass -File setup.ps1
    .\.venv\Scripts\python.exe -m classguard

Open http://127.0.0.1:8000. Press Ctrl+C in the terminal to stop listening.

| Option | Use |
| --- | --- |
| `--check-mic` | Show levels for 10 seconds; saves and transcribes nothing |
| `--list-mics`, `--mic 1` | Choose a microphone |
| `--show-transcripts` | Testing only: also show ordinary speech on the dashboard |
| `--languages en,ms,zh` | Try Malay and Mandarin (not tested yet) |
| `--llm none` | Fixed rules only, if Ollama is not available |
| `--wav file.wav` | Replay a mono 16 kHz PCM16 recording instead of the microphone |
| `--keep-days 30` | Delete notes and recordings after this many days |

Turn off microphone enhancements (Windows sound settings, Nahimic or similar).
Noise reduction can hide shouting.

## AI models needed

| Model | Job | Size | How you get it |
| --- | --- | --- | --- |
| YAMNet (`models/yamnet.tflite`) | Labels sounds | 4 MB | Already in this repo |
| Silero VAD (`models/silero_vad.onnx`) | Detects speech | 2 MB | Already in this repo |
| Whisper `small` (`Systran/faster-whisper-small`) | Speech to text | about 480 MB | Downloaded by `setup.ps1` from Hugging Face |
| Qwen3 4B (`qwen3:4b`) | Writes the notes | 2.5 GB | Downloaded by `setup.ps1` through Ollama |

Ollama must be installed and running. After setup, no internet is needed. No API
key or paid account is needed either.

Tested on a laptop with an Intel i5-10500H, 24 GB of memory and a 4 GB RTX 3050.
Slower computers may take longer to alert. If the AI is too slow, use
`--whisper base` (run it once with `--download`) or `--llm none`.

## What is kept

- All speech is transcribed in memory. Ordinary moments are discarded, never saved.
- A flagged moment saves up to 20 seconds of audio, its transcript and the reasons,
  encrypted in `data/`. The key is `data/secret.key`: whoever has the folder can
  read it, so never share or commit `data/`.
- Playback, reviews and deletions are logged in the database.
- The dashboard opens only on this computer. There is no login yet.
- Only record people who have agreed to it.

## Files

| File | Job |
| --- | --- |
| `classguard/listener.py` | Microphone, buffer, sound labels. This part moves to the Pi. |
| `classguard/transcriber.py` | Speech to text |
| `classguard/notes.py` | Fixed rules, AI instructions and decision |
| `classguard/engine.py` | Connects the steps |
| `classguard/store.py` | Encrypted SQLite storage and expiry |
| `classguard/server.py`, `dashboard/` | Local web dashboard |
| `tests/check_ai.py` | Try the real AI on example phrases |

New to the project? Start with [HANDOFF.md](HANDOFF.md). See [TODO-LIST.md](TODO-LIST.md) for the work still to do.

## Known limits

- Tested with clean synthetic English speech, not a classroom. Overlapping or
  distant voices will be much harder to transcribe.
- The AI still flags some ordinary speech, and tends to choose "high".
- `URGENT` sound limits in `listener.py` are starting guesses. Tune them on staged
  recordings, then test on different ones.
- Storage is SQLite rather than the PostgreSQL named in the proposal.
