# Run ClassGuard from one laptop

One Windows laptop is the server. It starts the dashboard in Ubuntu (WSL), then the Jetson and the Raspberry Pi over SSH.

| File | Use it to |
|---|---|
| `setup-classguard.bat` | **Once.** Let this laptop sign in to the Jetson and Pi without their passwords |
| `start-classguard.bat` | **Every time.** Start everything and open the website |
| `open-shared-dashboard.bat` | See the dashboard from a teammate's laptop. This file works on its own |
| `tools\` | Start one part, change an account's username and password, back up, restore, save results, send a test alert, or delete all data |

## Every time

1. Turn on the hotspot, the Jetson and the Pi. Wait a minute.
2. Double-click `start-classguard.bat` and wait for `CLASSGUARD IS RUNNING`.
3. Check that System Health says **Live Mode - Listening**.

To stop, close the Pi, Jetson and dashboard windows, in that order.

If a part fails, the message says which one. Open its minimised window to see why. If the Wi-Fi drops, the Jetson and Pi windows reconnect by themselves.

## What this folder needs

These are private, so they are not on GitHub:

| Item | Holds |
|---|---|
| `jetson-dashboard-kit\` | Code and certificates for the Jetson, with `devices/jetson-start.sh` as `start.sh`. The Pi link's certificates are in `node\` |
| `pi-kit\` | `node.py` and certificates for the Pi, with `devices/pi-start.sh` as `start.sh` |
| `telegram-token.txt` | The Telegram bot token. Optional |
| `classguard-settings.txt` | Device names and usernames, made by setup |

In Ubuntu, it expects the ClassGuard code with `.venv` and the built website in `~/cat304-test`, and Node and the Whisper model in `~/cat304-merged-tools`. Set `CG_APP` and `CG_TOOLS` in `scripts/classguard.sh` if yours are elsewhere. The Raspberry Pi needs `classguard/node.py` in that code.

## Data

- The database and its key are in `~/classguard-data` in Ubuntu. An empty database gets made-up schools and random passwords, written once to `classguard-login.txt`.
- One backup a day goes to `ClassGuard-backups`, beside this folder, and the key to `ClassGuard-key`. The newest 7 are kept. Keep copies of both on separate drives.
- Backups and saved results can hold recordings of real voices. Never put them on GitHub.

## Undo the setup

On each device, delete the line ending in `classguard-laptop` from `~/.ssh/authorized_keys`. On this laptop, delete `classguard_laptop` and `classguard_laptop.pub` from the `.ssh` folder.
