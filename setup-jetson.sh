#!/usr/bin/env bash
# Run once on the Jetson Orin Nano: bash setup-jetson.sh
# Downloads about 4 GB the first time. Safe to run again if it stops partway.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
step() { printf '\n== %s\n' "$1"; }
trap 'echo; echo "Setup stopped before finishing. Fix the message above, then run it again."' ERR

# ROS, if installed, adds its own Python packages to every program. Keep them out.
unset PYTHONPATH

NODE=node-v22.24.0-linux-arm64
NODE_SHA=2c80687029b236cb3db838be270e061391b6cee0bf32ac9aa303a3f15c405152
MODEL=qwen3:4b

if [ "$(id -u)" -eq 0 ]; then echo "Run this without sudo. It asks for your password when needed."; exit 1; fi
if [ "$(uname -m)" != aarch64 ]; then echo "This script is for the Jetson. On Windows, use setup.ps1."; exit 1; fi
if ! grep -qs R36 /etc/nv_tegra_release; then
    echo "Warning: this is not JetPack 6, so the AI may not be able to use the Jetson's GPU."
fi

step "Install system packages (asks for the Jetson password)"
sudo apt-get update
sudo apt-get install -y python3-venv libportaudio2 alsa-utils curl xz-utils zstd

step "Install Python packages"
[ -x .venv/bin/pip ] || python3 -m venv --clear .venv
.venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt -r requirements-dev.txt

step "Build dashboard"
# Ubuntu's own Node.js is too old, so keep a private copy in .tools.
if [ ! -x ".tools/$NODE/bin/node" ]; then
    mkdir -p .tools
    curl -fL --progress-bar -o .tools/node.tar.xz "https://nodejs.org/dist/v22.24.0/$NODE.tar.xz"
    echo "$NODE_SHA  .tools/node.tar.xz" | sha256sum -c -
    tar -xJf .tools/node.tar.xz -C .tools
    rm .tools/node.tar.xz
fi
export PATH="$PWD/.tools/$NODE/bin:$PATH"
npm --prefix dashboard ci --no-audit --no-fund
npm --prefix dashboard run build

step "Get speech model"
.venv/bin/python -c "from classguard.transcriber import Transcriber; Transcriber('small', download=True)"

step "Get notes model"
if ! command -v ollama >/dev/null; then
    curl -fsSL -o .tools/install-ollama.sh https://ollama.com/install.sh
    sh .tools/install-ollama.sh
fi
for _ in $(seq 30); do ollama list >/dev/null 2>&1 && break; sleep 1; done
ollama list >/dev/null || { echo "Ollama is not running. Try: sudo systemctl start ollama"; exit 1; }
ollama pull "$MODEL"

step "Run tests"
.venv/bin/python -m pytest -q

step "Check AI speed (a few minutes)"
.venv/bin/python tests/check_ai.py "$MODEL" || echo "The AI check did not finish. ClassGuard is installed, but look at the message above."
echo; ollama ps; echo; free -h

cat <<'DONE'

Setup finished. Plug in a USB microphone, then run:
  unset PYTHONPATH
  .venv/bin/python -m classguard --check-mic
  .venv/bin/python -m classguard --name jetson
Then open http://127.0.0.1:8000 in Firefox on the Jetson.
DONE
