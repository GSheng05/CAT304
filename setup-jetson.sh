#!/usr/bin/env bash
# Run once on the Jetson Orin Nano: bash setup-jetson.sh
# Installs the listening part only. The alerts and dashboard run on the laptop.
# Downloads about 700 MB the first time. Safe to run again if it stops partway.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
step() { printf '\n== %s\n' "$1"; }
retry() {
    for try in 1 2 3 4 5; do
        if "$@"; then return 0; fi
        echo "Attempt $try of 5 failed."; sleep 5
    done
    echo "If this was a download problem, try another network."; return 1
}
trap 'echo; echo "Setup stopped before finishing. Fix the message above, then run it again."' ERR

# ROS, if installed, adds its own Python packages to every program. Keep them out.
unset PYTHONPATH

MODEL="$HOME/classguard-models/whisper-small"

if [ "$(id -u)" -eq 0 ]; then echo "Run this without sudo. It asks for your password when needed."; exit 1; fi
if [ "$(uname -m)" != aarch64 ]; then echo "This script is for the Jetson. For a laptop, see README.md."; exit 1; fi

step "Install system packages (asks for the Jetson password)"
sudo apt-get update
sudo apt-get install -y python3-venv libportaudio2 alsa-utils

step "Get speech model"
retry python3 -m deploy.provision_asr small "$MODEL"

step "Install Python packages"
[ -x .venv/bin/pip ] || python3 -m venv --clear .venv
retry .venv/bin/python -m pip install -q --disable-pip-version-check --only-binary=:all: \
    -r requirements-edge.txt -r requirements-asr.txt -r requirements-dev.txt

step "Check the sound and speech models"
sh deploy/edge-setup.sh --semantic-model "$MODEL" --semantic-device cpu

step "Run the Jetson tests"
.venv/bin/python -m pytest -q tests/test_jetson.py

step "Microphones found"
arecord -l | grep -i usb || echo "No USB microphone found. Plug one in before the next step."

cat <<'DONE'

Setup finished. Plug in a USB microphone, then see step 2 in docs/history/JETSON-HANDOFF.md.
DONE
