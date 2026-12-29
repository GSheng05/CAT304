#!/usr/bin/env bash
# The Ubuntu half of the .bat files. Usage: classguard.sh run|devices|test|save|account|public-check|public|public-stop|backup|restore|reset
# Set these in Ubuntu if your folders are different.
set -u
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP="${CG_APP:-$HOME/cat304-test}"             # the ClassGuard code, with .venv and the built website
TOOLS="${CG_TOOLS:-$HOME/cat304-merged-tools}"  # Node and the Whisper model
STATE="${CG_STATE:-$HOME}"                      # the database folder and certificates
WEB="${CG_WEB_PORT:-48800}" MQTT="${CG_MQTT_PORT:-48883}"
export PATH="$TOOLS/node/bin:$HOME/.local/bin:/usr/bin:/bin" CLASSGUARD_WHISPER="$TOOLS/whisper-small"
export CG_WEB_PORT="$WEB" CG_MQTT_PORT="$MQTT" CG_TEST_PORT=":$WEB" CG_TEST_DATA="$STATE/classguard-data"
export CG_TLS_DIR="$STATE/cat304-live-tls" CG_BACKUPS="${CG_BACKUPS:-$(dirname "$DIR")/ClassGuard-backups}"
export PYTHONDONTWRITEBYTECODE=1
cd "$APP" 2>/dev/null || { echo "The ClassGuard code was not found in $APP"; exit 1; }
PY="$APP/.venv/bin/python"
up() { curl -s -m 3 -o /dev/null "http://127.0.0.1:$WEB/"; }

case "${1:-}" in
run)
    if up; then echo "The dashboard is already running. Open http://127.0.0.1:$WEB"; exit 0; fi
    [ -d "$DIR/jetson-dashboard-kit" ] || { echo "The jetson-dashboard-kit folder is missing from $DIR"; exit 1; }
    exec "$PY" "$DIR/scripts/live_dashboard.py" "$DIR/jetson-dashboard-kit" "$DIR/classguard-login.txt" ;;
devices)  # the server itself is one connection, so two means that the Jetson is connected
    echo "connections=$(ss -Htn state established "( sport = :$MQTT )" | wc -l)" ;;
test)
    up || { echo "The dashboard is not running. Start it first."; exit 1; }
    [ -f "$APP/test-help-me.wav" ] || { echo "test-help-me.wav is missing from $APP"; exit 1; }
    if [ "$(ss -Htn state established "( sport = :$MQTT )" | wc -l)" -ge 2 ]; then
        echo "The Jetson is connected, and this test would disconnect it. Stop the Jetson first, or just speak to it."; exit 1; fi
    echo "Sending a test alert. This takes about 20 seconds."
    if CG_HOST=127.0.0.1 CG_PORT=$MQTT CG_TLS=$CG_TLS_DIR "$PY" -m classguard.edge --wav test-help-me.wav --demo \
        --semantic-model "$CLASSGUARD_WHISPER" --semantic-threads 4 2>/dev/null | grep -q "candidates=[1-9]"
    then echo "Done. Check the dashboard and Telegram."; else echo "No alert was sent."; exit 1; fi ;;
save)
    out="$DIR/classguard-results-$(date +%F)"
    "$PY" "$DIR/scripts/save_results.py" "$out" && echo "Saved in $(basename "$out"). It holds real voices, so keep it private." ;;
public-check)
    exec "$PY" "$DIR/scripts/public_gateway.py" check ;;
public)  # address, then "recordings" to allow them
    exec "$PY" "$DIR/scripts/public_gateway.py" serve "${2:?}" ${3:-} ;;
public-stop)
    pkill -TERM -f "public_gateway.py serve" ; exit 0 ;;
account)
    exec "$PY" "$DIR/scripts/change_account.py" ;;
backup|restore|reset)
    exec "$PY" "$DIR/scripts/keep_data.py" "$1" ;;
*) echo "Unknown action"; exit 1 ;;
esac
