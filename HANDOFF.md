# Handoff

For whoever works on ClassGuard next. Last updated 23 December 2026.

ClassGuard is a CAT304 student prototype. It listens to a classroom, labels sounds,
transcribes speech, and notes moments a teacher may need to look at. A person always
makes the final decision.

## Read this first: there are two versions

| | Single-device version | Split version |
| --- | --- | --- |
| Where | `main`, plus the `jetson-setup` branch | `selina` branch, [pull request 1](https://github.com/GSheng05/CAT304/pull/1), not merged |
| Runs on | One computer does everything | Jetson listens, laptop checks, stores and shows |
| Speech | All of it transcribed in memory | Suspicious sounds are sent to the laptop. Speech checking on the Jetson is off by default; if on, only audio matching a fixed phrase is sent |
| Decides with | Fixed rules, then Qwen3 (local AI) | Fixed rules. Qwen3 is kept only for comparison |
| Calm threats | AI can catch unusual wording | Only wording close to the fixed phrases |
| Storage and access | SQLite, no login, this computer only | PostgreSQL, teacher and admin login, access log |
| Privacy | Audio never leaves the device, but all speech is transcribed | Less speech is processed, but some audio crosses the network, encrypted |

**The group has not chosen between them. Agree on this before writing more features.**

Suggestion: continue from `selina`. It already has most of what the proposal promised:
login, roles, PostgreSQL, the access log and the encrypted link. Use `jetson-setup` to
find out whether the Jetson can run Qwen3 fast enough, because that decides whether the
AI check is worth adding to the split version.

This comparison comes from reading the `selina` documents and file list. Its code was
not run or reviewed for this handoff.

## What is confirmed about the Jetson

The supervisor lent us a Jetson to replace the Raspberry Pi 4, approved the change to
the proposal, and said we may install software. Nothing on it needs to be kept.

| Item | Value |
| --- | --- |
| Model | Jetson Orin Nano Developer Kit Super, 8 GB (reported by the device) |
| Free when idle | About 5.5 GB of memory, 721 GB of SSD |
| Python | 3.10.12 |
| System version | Probably JetPack 6, **not confirmed**. Check with `cat /etc/nv*release`; R36 means yes |
| Microphone | **None.** The "APE" entries in `arecord -l` are internal audio channels |
| Power | Its own 19 V adapter. USB-C is for data only |

The `selina` documents still list the Jetson model as unknown. This answers it.

### How far setup got

`setup-jetson.sh` was run on the Jetson from the `jetson-setup` branch:

- [x] System packages, Python packages, dashboard build, Whisper, Ollama, Qwen3
- [ ] Automated tests: stopped by a clash with ROS, which is installed on the Jetson
- [ ] AI speed and memory check: not reached

To finish, run `unset PYTHONPATH`, then `bash setup-jetson.sh` again. If a download times
out, use a phone hotspot or cable instead of campus Wi-Fi. Ask the group for the Jetson password; never put it in this repo.

## What to do next

1. Ask the group which version to continue, and who is working on what.
2. Finish the Jetson setup above. Record the "Typical answer" time and the memory table
   it prints at the end.
3. Get a USB microphone and test with your own voices. Neither version has been tested
   with real people.
4. If the group picks the split version, review and merge `selina` first. Then follow
   its `HARDWARE-HANDOFF.md`, which has the Jetson steps and checklist.
5. Work through [TODO-LIST.md](TODO-LIST.md).

Expect merge conflicts between the two branches in `README.md`, `TODO-LIST.md` and
`classguard/listener.py`. In `listener.py`, `jetson-setup` changed only the comment at
the top, so keep the `selina` version. `selina` also adds a "superseded" note to the top
of this file; remove it after merging. Work on your own branch and open a
pull request instead of pushing to `main`.

## What testing has shown

| Version | Test | Result |
| --- | --- | --- |
| Single | Recorded classroom simulation | 4 of 4 calm threats noted, 0 of 5 ordinary clips noted |
| Single | End of speech to alert, on a laptop | About 6 seconds |
| Single | New written phrases | 8 of 8 worrying and 1 of 10 ordinary phrases flagged |
| Split | 24 new synthetic clips, as reported in its documents | Found 7 of 12 worrying clips; 3 of its 10 alerts were false |
| Split | Start of speech to alert, as reported | 9.6 to 11 seconds in the latest three runs; up to 16 in earlier ones |

**These cannot be compared directly:** the clips, computers and timing points differ.
Test both on the same clips before claiming one is better. None of this is classroom
accuracy, because the speech was synthetic. The target is an alert within 10 seconds.

Findings to keep for the report:

- **Mizar was dropped.** With multiple-choice questions, its answer followed the order of
  the choices, not the sound. With better wording it still flagged about half of the
  happy, excited clips. The `selina` tests also found it could not separate the examples.
- **The original sound trigger was too strict.** Screaming or Shout at 0.5 fired on 0 of
  48 acted emotional clips from CREMA-D. Credit CREMA-D if you use this.
- **A small trained classifier looks promising.** With volume evened out, one trained on
  YAMNet's output separated distress from other emotions better than loudness did (0.77
  against 0.58, where 0.5 is guessing). It would replace the hand-set sound limits, not
  YAMNet, Whisper or the AI. It needs our own clips of distress and of loud but normal
  sounds, tested on people it was not trained on.

The Mizar and classifier experiment files are not in this repo. Ask the group for them.

## How the single-device version works

1. `listener.py` keeps the last 60 seconds in memory. YAMNet labels the sounds and Silero
   detects speech. The buffer is rolling, so it can listen for hours.
2. A moment ends after one quiet second, or after eight seconds.
3. `transcriber.py` turns the speech into text.
4. `notes.py` runs fixed rules, then asks the AI. The AI can add or raise a note, but it
   can never cancel a rule. A quote is shown only if it is in the transcript.
5. If flagged, `store.py` encrypts and saves up to 20 seconds and `server.py` shows it.
   If not, the audio and text are discarded.

`engine.py` runs listening and analysis separately, so slow AI never stops the microphone.

| To change | Edit |
| --- | --- |
| Which sounds alert on their own | `URGENT` in `classguard/listener.py` |
| Which quieter sounds are passed to the AI | `CONCERN` and `FAINT` in `classguard/listener.py` |
| Phrases that always alert | `PHRASES` in `classguard/notes.py` |
| Instructions for the AI | `SYSTEM` in `classguard/notes.py`, then run `tests/check_ai.py` |
| Dashboard | `dashboard/src/App.jsx`, then `npm --prefix dashboard run build` |

For the split version, read `ARCHITECTURE.md` and `DECISIONS.md` on the `selina` branch.

## Problems you may meet

- **"Filename too long" on Windows.** Use a short folder such as `C:\ClassGuard`. Git can
  fail to download the `selina` branch for the same reason.
- **Errors mentioning `/opt/ros` or `lark` on the Jetson.** Run `unset PYTHONPATH` in that
  terminal, then try again. ROS adds its Python packages to every program.
- **"The AI model is not answering."** Check that Ollama is running and `ollama list`
  shows `qwen3:4b`. Fixed rules keep working meanwhile.
- **Not enough memory on the Jetson.** Qwen3 and Whisper should need roughly 4 to 5 GB,
  which is an estimate. Turn off the desktop or try a smaller model.
- **Whisper does not use the Jetson's GPU.** The app runs it on the processor. The
  `selina` notes say the ready-made ARM package has no GPU support, so using the GPU may
  mean building it from source.
- **Shouting looks quiet.** Turn off microphone noise reduction.

## Privacy rules

- Record only people who have agreed. Ask the supervisor about ethics approval first,
  and about consent for anyone under 18.
- Ask the supervisor to approve how speech is handled. Transcribing all of it is a bigger
  privacy step than the proposal describes.
- This repo is public. Never commit `data/`, recordings, passwords, names, matric numbers
  or the proposal's cover page.
- `data/secret.key` unlocks every recording. If it is lost, they cannot be recovered.
- The single-device dashboard has no login. Do not open it to a network.
- On the Jetson, check that `swapon --show` lists only zram, so audio in memory is never
  written to the disk.
