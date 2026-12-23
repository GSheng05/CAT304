# To-do list

What is left to finish ClassGuard. Tick items with `[x]` and add your name when you take one.

## 1. Decide first

- [ ] Choose between the single-device version and the split version in [pull request 1](https://github.com/GSheng05/CAT304/pull/1). See [HANDOFF.md](HANDOFF.md)
- [ ] Review and merge pull request 1 if the split version is chosen. It already covers most of section 3
- [ ] Test both versions on the same clips

The rest of this list is for the single-device version.

### On the laptop

- [ ] Run setup on each teammate's laptop and note any problems
- [ ] Try it with our own voices through the laptop mic (only recorded test clips have been used so far)
- [ ] Ask our supervisor to approve the design changes: all speech is transcribed in memory, and Whisper plus a local AI model replaces Mizar
- [ ] Ask our supervisor whether recordings need ethics approval

## 2. Test evidence for the report

- [ ] Record staged clips with consent: screams, shouting, calm threats, cheering, laughter and normal lessons
- [ ] Vary the speakers, distance from the mic and background noise
- [ ] Label every clip, then split them into a tuning set and a final test set
- [ ] Tune the `URGENT` sound limits in `classguard/listener.py` using the tuning set only
- [ ] Write a scoring script: precision, recall, F1, false alarms per hour and alert delay
- [ ] Compare fixed rules only, AI only, and both together
- [ ] Run for a few hours on ordinary sound to measure false alarms and stability
- [ ] Find out why a few AI answers took 25 to 85 seconds in one test, if it happens again

## 3. Features promised in the proposal

- [ ] Login with teacher and admin roles
- [ ] Secure access from a teacher's own phone or laptop, with notifications (the dashboard opens only on the ClassGuard computer)
- [ ] Dashboard page for the access log (already recorded in the database)
- [ ] Dashboard page for settings and alert limits
- [ ] Move to PostgreSQL, or explain in the report why SQLite was used
- [ ] Test Malay and Mandarin, or list them as future work

## 4. Move to the Jetson Orin Nano

- [ ] Get a USB microphone (the Jetson has no built-in mic)
- [x] Confirm the model: Orin Nano Super, 8 GB
- [x] Install the packages, dashboard, Whisper, Ollama and Qwen3
- [ ] Run `setup-jetson.sh` again to finish the tests and speed check (first run `unset PYTHONPATH`)
- [ ] Confirm JetPack 6 with `cat /etc/nv*release`
- [ ] Measure free memory, temperature and alert time (target: 10 seconds)
- [ ] Decide: everything on the Jetson, or listening only with the AI on the laptop
- [ ] Check that swap is zram only, so audio in memory is never written to the disk
- [ ] Make it start by itself and recover after a restart
- [ ] Repeat the final tests on the Jetson

## 5. Finish

- [ ] Update the proposal text and diagrams to match the new design, including the Jetson instead of the Raspberry Pi 4
- [ ] Check and fix the author names in the Mizar citation
- [ ] Write the privacy plan: consent, who can listen, how long recordings are kept
- [ ] Write the final report and slides
- [ ] Rehearse the demo and record a backup video

## Done

- [x] Supervisor approved the Jetson in place of the Raspberry Pi 4
- [x] Live microphone listening with a 60-second memory buffer
- [x] Sound labels, speech detection and live English transcription
- [x] Fixed rules and local AI notes
- [x] Encrypted storage, automatic deletion and access logging
- [x] Live dashboard with playback, review and delete
- [x] Installer, guide and automated tests
- [x] Simulated test: 4 of 4 calm threats caught, 0 false alarms on 5 ordinary clips, about 6 s after speech ended
