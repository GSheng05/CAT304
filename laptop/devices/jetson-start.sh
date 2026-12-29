#!/usr/bin/env bash
# Run on the Jetson: bash ~/jetson-dashboard-kit/start.sh
# Sends live alerts to the test dashboard on the laptop, through the ssh login.
set -euo pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CODE="$KIT/code"  # sent from the laptop
PY="${CG_TEST_PYTHON:-$HOME/classguard-edge/.venv/bin/python}"
MODEL="${CG_TEST_MODEL:-$HOME/classguard-models/whisper-small}"
THREADS="${CG_TEST_THREADS:-4}"
unset PYTHONPATH
say() { printf '\n%s\n' "$1"; }

mkdir -p "$CODE"; tar xzf "$KIT/code.tar.gz" -C "$CODE"
[ -x "$PY" ] || { say "Python packages not found at $PY"; exit 1; }
[ -f "$MODEL/model.bin" ] || { say "Whisper model not found in $MODEL"; exit 1; }

# The dashboard's reply also gives the laptop's time. Messages need close clocks.
if ! DATE="$(curl -s -m 8 -D - -o /dev/null http://127.0.0.1:48800/ | tr -d '\r' | sed -n 's/^[Dd]ate: //p')" || [ -z "$DATE" ]; then
    say "Cannot reach the laptop's dashboard. Log in again using the long ssh command with -R, and check the dashboard is running."; exit 1; fi
GAP=$(( $(date +%s) - $(date -d "$DATE" +%s) ))
if [ "${GAP#-}" -gt 2 ]; then
    say "The Jetson clock is $GAP seconds away from the laptop's, so alerts could be rejected."
    echo "Run this, then start again:"
    echo "  sudo date -u -s \"\$(curl -sI http://127.0.0.1:48800/ | tr -d '\\r' | sed -n 's/^[Dd]ate: //p')\""
    exit 1
fi

systemctl --user stop classguard-edge 2>/dev/null || true
chmod 700 "$KIT"; chmod 600 "$KIT/edge.key" "$KIT/node/jetson.key"
export CG_HOST=127.0.0.1 CG_PORT=48883 CG_TLS="$KIT" CG_NODE_TLS="$KIT/node"
trap 'say "Stopped. To go back to the normal service: systemctl --user start classguard-edge"' EXIT
[ $# -gt 0 ] || set -- --mic pulse
echo; echo "Whisper threads: $THREADS of $(nproc) processors"
nvpmodel -q 2>/dev/null | grep -i "mode" || echo "Power mode: could not read it without sudo"
say "Starting. Wait about 30 seconds, then watch the dashboard on the laptop. Ctrl+C stops it."
cd "$CODE"
"$PY" -m classguard.edge "$@" --threshold 0.2 --profile balanced --context 30 --semantic-model "$MODEL" --semantic-threads "$THREADS"
