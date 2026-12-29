#!/usr/bin/env bash
# Run on the Raspberry Pi: bash ~/pi-kit/start.sh JETSON_IP
set -euo pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
chmod 700 "$KIT"; chmod 600 "$KIT/node.key"
command -v arecord >/dev/null || { echo "arecord is missing. Run: sudo apt install alsa-utils"; exit 1; }
echo; echo "Checking the webcam's microphone for 5 seconds. The numbers should jump when you speak."
python3 "$KIT/node.py" --check
echo; echo "Connecting to the Jetson at $1. Ctrl+C stops it."
exec python3 "$KIT/node.py" "$1" --tls "$KIT"
