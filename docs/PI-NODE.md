# Raspberry Pi as a wireless microphone

The Raspberry Pi 4 captures sound from a USB webcam and streams it to the Jetson.
The Jetson does all the detection. The dashboard is unchanged.

    Webcam -> Raspberry Pi -> encrypted Wi-Fi -> Jetson -> server -> dashboard

## Set up

1. On the Jetson, in the project folder, make the certificates:
   `sh deploy/node-certs.sh ~/classguard-link`
2. Copy `~/classguard-link/pi` to the Pi as `~/classguard-node`, then copy `classguard/node.py` into it.
   Delete the `pi` folder from the Jetson afterwards. Never commit these files.
3. On the Pi, check the webcam: `python3 ~/classguard-node/node.py --check`
4. On the Jetson, use the Pi as the microphone:
   `CG_NODE_TLS=~/classguard-link/jetson python -m classguard.edge --mic node ...`
   For the installed service, set `CG_MIC=node` and `CG_NODE_TLS` in its environment file.
5. On the Pi: `python3 ~/classguard-node/node.py JETSON_IP`

The Pi needs Python 3.9 or newer and `arecord` (package `alsa-utils`). It needs no other packages.
The Jetson must accept TCP port 8884 from the Pi. `CG_NODE_PORT` changes the port.

## How it behaves

- Mono 16 kHz PCM16, about 260 kbit/s all the time.
- Each side checks the other's certificate. The Jetson's IP address can change without new certificates.
- Nothing is written to disk on the Pi.
- If the Pi goes silent for 3 seconds, the Jetson drops it and the dashboard shows Degraded. The Pi reconnects by itself.
- Lost audio is counted as a gap. Sound from before a reconnect is not sent late.
- One Pi at a time. More rooms need a room name in `classguard/wire.py`, the database and the dashboard.
- Video is not captured.
