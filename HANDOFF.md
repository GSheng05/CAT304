# Handoff

For whoever works on ClassGuard next. Last updated 23 December 2026.

Read this first, then [README.md](README.md) for setup and [TODO-LIST.md](TODO-LIST.md)
for the remaining work.

## Where the project stands

ClassGuard is a CAT304 student prototype. It listens to a classroom, labels sounds,
transcribes speech, and notes moments a teacher may need to look at. A person always
makes the final decision.

| Part | State |
| --- | --- |
| Laptop version: listening, transcript, notes, storage, dashboard | Works on recorded test clips |
| Real people speaking into the laptop microphone | **Not tested.** Only sound levels were checked |
| Real screams, shouting or classroom noise | **Not tested** |
| Jetson Orin Nano Super (8 GB) | Replaces the Raspberry Pi 4, approved by the supervisor. Setup script written, **not yet run on it** |
| Login, access from other devices, notifications | **Not built** |

## Your first hour

1. Clone the repo into a short path such as `C:\ClassGuard`.
2. Follow "Start" in the README. Install Ollama first and keep it running.
3. Check the microphone: `.\.venv\Scripts\python.exe -m classguard --check-mic`
4. Run it with `--show-transcripts`, open http://127.0.0.1:8000, and say one ordinary
   sentence and one acted threat. The threat should appear as a note.
5. Run the tests: `.\.venv\Scripts\python.exe -m pytest -q`

## How a sound becomes a note

1. `listener.py` reads half-second blocks into a 60-second memory buffer. YAMNet labels
   the sounds and Silero detects speech.
2. A moment ends after one quiet second, or after eight seconds. A clear scream is
   passed on about a second after it is detected.
3. `transcriber.py` turns the speech into text.
4. `notes.py` runs fixed rules, then asks the local AI. The AI can add or raise a note,
   but it can never cancel a rule.
5. If flagged, `store.py` encrypts and saves it, and `server.py` sends it to the
   dashboard. If not, the audio and text are discarded.

`engine.py` runs listening and analysis on separate threads, so slow AI never stops the
microphone. If analysis falls behind, the oldest waiting moment is dropped and the
dashboard shows how many were skipped.

## Why it is built this way

- **Whisper and a language model instead of Mizar.** The proposal used Mizar, an
  audio-language model. With the original multiple-choice question, its answer followed
  the order of the choices, not the sound. Scoring whole sentences worked better, but it
  still flagged about half of the happy, excited clips. It also cannot be relied on for
  the meaning of words. The trade-off is that all speech is now transcribed in memory.
- **All speech is transcribed, not only loud moments.** This is how calm threats are
  caught. It is a bigger privacy step than the proposal describes, so **get the
  supervisor's approval before recording anyone outside the team.**
- **Fixed rules as well as AI.** Clear phrases and sounds still alert if the AI is slow,
  wrong or switched off.
- **Quotes are checked.** A quote is shown only if those words are in the transcript,
  because the AI can invent them.
- **SQLite instead of PostgreSQL.** It needs no separate server or password. The proposal
  names PostgreSQL, so either move to it or explain the choice in the report.

## What testing has shown

| Test | Result |
| --- | --- |
| Recorded classroom simulation, played in real time | 4 of 4 calm threats noted, 0 of 5 ordinary clips noted |
| Time from end of speech to alert, same test | About 6 seconds (target: 10) |
| Written phrases, seen while adjusting the AI instructions | 18 of 18 worrying and 3 of 24 ordinary phrases flagged |
| Written phrases, new | 8 of 8 worrying and 1 of 10 ordinary phrases flagged |
| Original sound trigger (0.5 on Screaming or Shout) on 48 acted emotional clips | Triggered on 0 of 48 |

Do not present these as classroom accuracy. The speech clips use one clean synthetic
English voice, the phrases are typed text, and the sample sizes are small. The 48 acted
clips are from CREMA-D; credit it if you use that result. Those clips and the Mizar
experiment files are not in this repo, so ask the previous team if you need them.

## Where to change things

| To change | Edit |
| --- | --- |
| Which sounds alert on their own, and how strongly | `URGENT` in `classguard/listener.py` |
| Which quieter sounds are passed to the AI | `CONCERN` and `FAINT` in `classguard/listener.py` |
| Phrases that always alert | `PHRASES` in `classguard/notes.py` |
| Instructions for the AI | `SYSTEM` in `classguard/notes.py` |
| Dashboard | `dashboard/src/App.jsx`, then `npm --prefix dashboard run build` |

After changing the AI instructions, run `.\.venv\Scripts\python.exe tests/check_ai.py`.
If you adjust them to fix a phrase on that list, write new phrases before quoting a score.

## Problems you may meet

- **"The filename or extension is too long."** The folder path is too long for Windows.
  Move the project somewhere short.
- **"The AI model is not answering."** Check that Ollama is running and that
  `ollama list` shows `qwen3:4b`. Fixed rules keep working meanwhile.
- **Slow AI answers.** In one test a few answers took 25 to 85 seconds. It did not happen
  again and the cause is unknown. The app gives up after about 25 seconds and uses rules only.
- **Shouting looks quiet.** Turn off microphone noise reduction and enhancements.
- **Too many "high" notes.** The small AI model rarely chooses "review". Its summaries can
  also be slightly wrong, so trust the quote and the recording.

## Moving to the Jetson

The supervisor approved a Jetson Orin Nano Super (8 GB) in place of the Raspberry Pi 4.
The plan is to run everything on it, so classroom audio never leaves the device. Run
`setup-jetson.sh`, then measure free memory and alert time. The target is 10 seconds.

If it is too slow or runs out of memory, turn off the Jetson's desktop or try a smaller
model with `--llm` and `--whisper`. The last resort is to split the work: `listener.py`
on the Jetson produces a `Moment`, which must reach `Engine._queue` on the laptop over
an encrypted, authenticated connection. That connection is not written.

It needs a USB microphone. Check that swap is compressed memory (`swapon --show` lists
only zram), so audio in memory cannot be written to the disk.

## Privacy rules

- Record only people who have agreed. For anyone under 18, ask the supervisor what
  consent is needed.
- This repo is public. Never commit `data/`, recordings, names, matric numbers or the
  proposal's cover page. Git ignores `data/`, but uploading through the website does not.
- `data/secret.key` unlocks every recording. If it is lost, they cannot be recovered.
- Use `--show-transcripts` only for testing, because it displays ordinary conversations.
- The dashboard has no login. Do not open it to a network until one is built.
