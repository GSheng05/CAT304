# To-do list

What is left to finish ClassGuard. Tick items with `[x]` and add your name when you take one.

## 1. Now, on the laptop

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

## 4. When the Raspberry Pi 4 arrives

- [ ] Get a USB microphone (the Pi 4 has no built-in mic)
- [ ] Write the encrypted connection that sends audio from the Pi to the laptop (not started)
- [ ] Run `classguard/listener.py` on the Pi and check its speed and temperature
- [ ] Turn off disk swap on the Pi so audio in memory is never written to the SD card
- [ ] Check that it recovers after a Wi-Fi drop or restart
- [ ] Repeat the final tests on the Pi

## 5. Finish

- [ ] Update the proposal text and diagrams to match the new design
- [ ] Check and fix the author names in the Mizar citation
- [ ] Write the privacy plan: consent, who can listen, how long recordings are kept
- [ ] Write the final report and slides
- [ ] Rehearse the demo and record a backup video

## Done

- [x] Live microphone listening with a 60-second memory buffer
- [x] Sound labels, speech detection and live English transcription
- [x] Fixed rules and local AI notes
- [x] Encrypted storage, automatic deletion and access logging
- [x] Live dashboard with playback, review and delete
- [x] Installer, guide and automated tests
- [x] Simulated test: 4 of 4 calm threats caught, 0 false alarms on 5 ordinary clips, about 6 s after speech ended
