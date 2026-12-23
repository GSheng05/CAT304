# ClassGuard Live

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

### On the Jetson Orin Nano

Partly installed on our Jetson; its speed is not measured yet. Needs JetPack 6, internet for the first setup and a
USB microphone. In a terminal on the Jetson:

    git clone -b jetson-setup https://github.com/GSheng05/CAT304.git ~/ClassGuard
    cd ~/ClassGuard
    bash setup-jetson.sh
    unset PYTHONPATH
    .venv/bin/python -m classguard --name jetson

Run `unset PYTHONPATH` in each new terminal before starting ClassGuard. It keeps out the
Python packages of ROS, which is installed on our Jetson.

Open http://127.0.0.1:8000 in Firefox on the Jetson. If the microphone is not found,
choose it in Ubuntu's sound settings, or use `--list-mics` and `--mic`.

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
| Whisper `small` (`Systran/faster-whisper-small`) | Speech to text | about 480 MB | Downloaded by setup from Hugging Face |
| Qwen3 4B (`qwen3:4b`) | Writes the notes | 2.5 GB | Downloaded by setup through Ollama |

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
| `classguard/listener.py` | Microphone, buffer, sound labels |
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
