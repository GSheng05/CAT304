> **Old document, kept for the project record.** Parts of it are out of date. For the current way, see [laptop/README.md](../../laptop/README.md).

# Jetson handoff

For whoever has the Jetson next. Last updated 24 December 2026.

This has the results from our actual Jetson and the next steps. For the full installation
and acceptance checklist, see [HARDWARE-HANDOFF.md](../../HARDWARE-HANDOFF.md).

## In short

- **The Jetson listens. The laptop checks and shows alerts.** The Jetson picks out worrying
  sounds and speech and sends only those to the laptop.
- **The Jetson no longer needs a chat AI (Qwen).** It had GPU problems there, but the current
  version uses Whisper and fixed rules instead.
- **The current version has not been run on the Jetson yet.** Only our earlier one-device
  version has.
- **Nothing has been tested with a microphone**, because we do not have one yet.

## What you should receive

- [ ] Jetson in its case, with its own **19 V power adapter**
- [ ] The account password, given privately. Never put it in this repo or a group chat
- [ ] A DisplayPort cable, or an active DisplayPort-to-HDMI adapter
- [ ] USB microphone: **still to buy or borrow**

Shut it down from the menu before unplugging it. USB-C is for data and cannot power it.

## Confirmed on the device

| Item | Result |
| --- | --- |
| Model | Jetson Orin Nano Developer Kit Super, 8 GB |
| System | R36.4.7 (JetPack 6), Ubuntu |
| Python | 3.10.12, which the current version supports |
| Storage | 721 GB free before setup |
| Memory | 5.5 GB available when first checked, 2.9 to 4.2 GB later with other programs open |
| Microphone | None. The "APE" entries in `arecord -l` are internal channels, not microphones |
| ROS | Already installed, and clashes with our Python. See "Every time you start" |
| Earlier one-device version | Installed in `~/ClassGuard`, from the `jetson-setup` branch |
| Permission | The supervisor said we may install software and nothing on it needs to be kept |

## Not tested yet

- The current version on the Jetson, including `setup-jetson.sh`
- A microphone, real voices, screams or classroom noise
- Whisper's speed on the Jetson
- The connection from the Jetson to the laptop
- Time from speech to alert. On a laptop doing both jobs it is about 8 to 11 seconds
- Temperature and stability over several hours

## Every time you start

ROS adds its own packages to every Python program. Run this first in each new terminal,
or you may see errors about `/opt/ros` or `lark`:

```bash
cd ~/classguard-edge
unset PYTHONPATH
```

It affects only that terminal and does not change ROS.

## What to do next

### 1. Install the current version

Use a new folder, so the earlier version in `~/ClassGuard` keeps working:

```bash
cd ~
git clone https://github.com/GSheng05/CAT304.git classguard-edge
cd classguard-edge
bash setup-jetson.sh
```

It should finish with "Setup finished". If it stops, fix the message shown and run it again.

### 2. Test a USB microphone

Plug it in and find its number:

```bash
.venv/bin/python -m sounddevice
```

Use that number instead of `1` below. The second command shows sound levels for ten seconds
and saves nothing:

```bash
.venv/bin/python -m deploy.edge_preflight --mic 1
.venv/bin/python -m classguard --check-mic --mic 1
```

### 3. Connect it to the laptop

Run the demo in [README.md](../../README.md) on the laptop first. That demo works only inside the
laptop, so the Jetson cannot join it. To connect them, follow "Verification host" and then
"Native edge installation" in [HARDWARE-HANDOFF.md](../../HARDWARE-HANDOFF.md). This needs
certificates, a database and a message broker, so plan a full session for it.

### 4. Measure it

Say ordinary sentences and acted threats, about 20 in total. Write down which ones alert and
the seconds from speech to alert. Run `tegrastats` at the same time to see memory and
temperature. Test only with people who have agreed.

If speech checking is too slow, try 4 threads (`CG_EDGE_ASR_THREADS=4`), then the smaller
`tiny` model, which is less accurate.

## Do we still need the R36.5 update?

**Not for the current version.** The update may fix a GPU memory bug that stopped Qwen. The
current version does not use Qwen, and its standard Whisper package for the Jetson appears
to run only on the processor, so the update alone should not make it faster.

Consider it only if the group decides to run a chat AI on the Jetson. Ask the supervisor
first. It may not fix the bug, may stop Firefox opening, and could mean reinstalling the
system if it goes wrong.

<details>
<summary>Update steps</summary>

Allow an hour or two with stable internet and the 19 V adapter connected. Check first:

```bash
cat /etc/apt/sources.list.d/nvidia-l4t-apt-source.list
apt-mark showhold
snap list | grep firefox
```

The first should show `r36.4`. If the second lists anything starting with `nvidia-l4t`, stop
and ask for help. If the third shows Firefox, it may not open afterwards.

```bash
sudo sed -i 's/r36\.4/r36.5/g' /etc/apt/sources.list.d/nvidia-l4t-apt-source.list
cat /etc/apt/sources.list.d/nvidia-l4t-apt-source.list
```

Continue only if the lines starting with `deb` now say `r36.5`.

```bash
sudo apt update
sudo apt dist-upgrade
```

If it wants to remove lots of packages, answer N and ask for help. If it asks about replacing
a configuration file, NVIDIA says to answer Y. When it finishes without errors:

```bash
sudo reboot
```

Do not unplug it, even if the screen stays black for several minutes or it restarts more than
once. Then check that `cat /etc/nv*release` says revision 5 or higher, and test the AI:

```bash
cd ~/ClassGuard
unset PYTHONPATH
.venv/bin/python tests/check_ai.py qwen3:4b
```

</details>

## Earlier Qwen tests on the Jetson

Kept for the report. `tests/check_ai.py` sends typed phrases to the AI. It does not test
sound or Whisper.

| Ollama model | Runs on | Result |
| --- | --- | --- |
| `qwen3:4b` (2.5 GB) | GPU | **Failed.** Could not reserve 2.4 GB of GPU memory |
| `qwen3:1.7b` (1.4 GB) | GPU | **Failed.** Model loaded, then could not reserve the last 300 MB |
| `qwen3-small` (1.7B, smaller batches) | GPU | **Failed.** Loaded, then crashed while answering. Log not checked |
| `qwen3-cpu` (1.7B) | Processor | **Works.** Answered all 60 phrases |

The first two logged `NvMapMemAllocInternalTagged ... error 12` and `cudaMalloc failed: out
of memory`, which match a known NVIDIA bug in R36.4.7.

| | Jetson, 1.7B on processor | Laptop, 4B |
| --- | --- | --- |
| Worrying phrases caught | 25 of 26 | 26 of 26 |
| Ordinary phrases wrongly flagged | 11 of 34 | 4 of 34 |
| Typical answer | 5.8 s, slowest 12.1 s | Not measured in the same way |

These are typed phrases, some of which were used to adjust the AI instructions. Do not report
them as classroom accuracy.

## If something fails

| You see | Do this |
| --- | --- |
| `/opt/ros` or `lark` in an error | `unset PYTHONPATH`, then try again |
| A download stops or times out | Run the script again, or use a phone hotspot or cable instead of campus Wi-Fi |
| No USB microphone in the list | Try another USB port, then run `arecord -l` |
| Microphone "cannot provide mono 16 kHz" | See "Native edge installation" in [HARDWARE-HANDOFF.md](../../HARDWARE-HANDOFF.md) |

## Sources

- [NVIDIA forum: GPU memory bug and fix](https://forums.developer.nvidia.com/t/unable-to-allocate-cuda0-buffer-after-updating-ubuntu-packages/347862/169)
- [NVIDIA: JetPack 6.2.2 announcement and update steps](https://forums.developer.nvidia.com/t/jetpack-6-2-2-jetson-linux-36-5-is-now-live/359622)
- [NVIDIA forum: problems after updating](https://forums.developer.nvidia.com/t/jetpack-6-2-2-and-r36-5-causing-outages-with-multiple-applications-on-jetson-orin-nano-super/362451)
