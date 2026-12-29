# Run ClassGuard from one laptop

One Windows laptop is the server. It starts the dashboard in Ubuntu (WSL), then the Jetson and the Raspberry Pi over SSH.

| File | Use it to |
|---|---|
| `setup-classguard.bat` | **Once.** Let this laptop sign in to the Jetson and Pi without their passwords |
| `start-classguard.bat` | **Every time.** Start everything and open the website |
| `start-public-demo.bat` | Give the running dashboard a temporary public link, for a demo |
| `open-shared-dashboard.bat` | See the dashboard from a teammate's laptop. This file works on its own |
| `tools\` | Start one part, change an account's username and password, back up, restore, save results, send a test alert, or delete all data |

## Every time

1. Turn on the hotspot, the Jetson and the Pi. Wait a minute.
2. Double-click `start-classguard.bat` and wait for `CLASSGUARD IS RUNNING`.
3. Check that System Health says **Live Mode - Listening**.

To stop, close the Pi, Jetson and dashboard windows, in that order.

If a part fails, the message says which one. Open its minimised window to see why. If the Wi-Fi drops, the Jetson and Pi windows reconnect by themselves.

## Public demo link

For a demo, people can open ClassGuard on their own phones through a free Cloudflare quick tunnel. The dashboard, database and devices stay where they are.

1. Once: download `cloudflared-windows-amd64.exe` from [Cloudflare's releases](https://github.com/cloudflare/cloudflared/releases) and save it in this folder as `cloudflared.exe`.
2. Double-click `start-public-demo.bat`. It starts the dashboard if needed, refuses to open a link while any account has an easy password, and shows the link only after checking that it works.
3. Close the window to turn the link off.

- The link changes every time. Make invite links after it starts, and from the public address.
- **Recordings are blocked.** Alert details, including the words heard, are not. All of it passes through Cloudflare, so get approval first.
- `PUBLIC_PASSWORD_CHECK=off` in `classguard-settings.txt` skips the password check. Anyone with the link could then guess an easy password, so use it only for a short demo with made-up data.
- Some networks block tunnels. On USM's Wi-Fi it connected but the link never worked (29 December 2026). Try a phone hotspot at the venue beforehand.

## What this folder needs

These are private, so they are not on GitHub:

| Item | Holds |
|---|---|
| `jetson-dashboard-kit\` | Code and certificates for the Jetson, with `devices/jetson-start.sh` as `start.sh`. The Pi link's certificates are in `node\` |
| `pi-kit\` | `node.py` and certificates for the Pi, with `devices/pi-start.sh` as `start.sh` |
| `telegram-token.txt` | The Telegram bot token. Optional |
| `cloudflared.exe` | Cloudflare's tunnel program. Only for the public demo link |
| `classguard-settings.txt` | Device names and usernames, made by setup |

In Ubuntu, it expects the ClassGuard code with `.venv` and the built website in `~/cat304-test`, and Node and the Whisper model in `~/cat304-merged-tools`. Set `CG_APP` and `CG_TOOLS` in `scripts/classguard.sh` if yours are elsewhere. The Raspberry Pi needs `classguard/node.py` in that code.

## Data

- The database and its key are in `~/classguard-data` in Ubuntu. An empty database gets made-up schools and random passwords, written once to `classguard-login.txt`.
- One backup a day goes to `ClassGuard-backups`, beside this folder, and the key to `ClassGuard-key`. The newest 7 are kept. Keep copies of both on separate drives.
- Backups and saved results can hold recordings of real voices. Never put them on GitHub.

## Undo the setup

On each device, delete the line ending in `classguard-laptop` from `~/.ssh/authorized_keys`. On this laptop, delete `classguard_laptop` and `classguard_laptop.pub` from the `.ssh` folder.
