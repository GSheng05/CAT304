#!/usr/bin/env bash
# The Ubuntu half of the .bat files. Usage: classguard.sh run|devices|test|save|account|public-check|public|public-tailscale|public-link|public-stop|backup|restore|reset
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
public-tailscale)  # "recordings" to allow them. Runs until it is stopped, then turns the link off
    TS="${CG_TAILSCALE:-$HOME/classguard-tailscale}"; PORT="${CG_PUBLIC_PORT:-48810}"; MINE=; DOOR=
    [ -x "$TS/tailscaled" ] || { echo "  Tailscale is not in $TS. See README.md."; exit 1; }
    ts() { "$TS/tailscale" --socket="$TS/ts.sock" "$@"; }
    field() { ts status --json 2>/dev/null | "$PY" -c "import json,sys; d=json.load(sys.stdin); print($1)" 2>/dev/null; }
    finish() { trap - EXIT; rm -f "$DIR/public-link.txt"; ts funnel reset >/dev/null 2>&1; [ -n "$DOOR" ] && kill "$DOOR" 2>/dev/null; [ -n "$MINE" ] && kill "$MINE" 2>/dev/null; }
    trap finish EXIT; trap 'exit 0' INT TERM HUP
    if [ -z "$(field 'd["BackendState"]')" ]; then
        "$TS/tailscaled" --tun=userspace-networking --statedir="$TS/state" --socket="$TS/ts.sock" --port=0 --no-logs-no-support 2>"$TS/log" & MINE=$!
        for _ in $(seq 20); do [ -n "$(field 'd["BackendState"]')" ] && break; sleep .5; done
    fi
    # Joins your account only. It changes no network settings on this computer.
    ts up --hostname=classguard --accept-dns=false --accept-routes=false --timeout=300s || { echo "  Tailscale is not signed in."; exit 1; }
    NAME="$(field 'd["Self"]["DNSName"].rstrip(".")')"
    [ -n "$NAME" ] || { echo "  Tailscale did not give a name."; exit 1; }
    "$PY" "$DIR/scripts/public_gateway.py" serve "https://$NAME" ${2:-} & DOOR=$!
    echo "  Turning the link on"
    timeout 300 "$TS/tailscale" --socket="$TS/ts.sock" funnel --bg --yes "$PORT" >"$TS/funnel" 2>&1 & ASK=$!
    while kill -0 $ASK 2>/dev/null; do  # the first time, Tailscale asks you to allow public links
        if [ -z "${SHOWN:-}" ] && grep -q 'https://login' "$TS/funnel"; then SHOWN=1; echo "  Allow public links here, then come back:"; grep -o 'https://login[^ ]*' "$TS/funnel"; fi; sleep 1
    done
    wait $ASK || { sed 's/^/  /' "$TS/funnel"; exit 1; }
    for _ in $(seq 30); do  # the first certificate can take a while
        [ "$(curl -s -m 8 -o /dev/null -w '%{http_code}' --doh-url https://cloudflare-dns.com/dns-query "https://$NAME/")" = 200 ] && OK=1 && break; sleep 2
    done
    [ -n "${OK:-}" ] || { echo "  The link never started working. Check the internet and try again."; exit 1; }
    echo "https://$NAME" > "$DIR/public-link.txt"
    echo; echo "  PUBLIC LINK: https://$NAME"
    [ "${2:-}" = recordings ] && echo "  Recordings: ON" || echo "  Recordings: blocked"
    echo "  Anyone with this link can reach the sign-in page. Share it only for the demo."
    echo "  Close this window to turn the link off. The normal dashboard keeps running."
    wait $DOOR ;;
public-link)  # the address, while a public link is on
    pgrep -f "public_gateway.py serve" >/dev/null && [ -f "$DIR/public-link.txt" ] && echo "link=$(cat "$DIR/public-link.txt")"; exit 0 ;;
public-stop)
    rm -f "$DIR/public-link.txt"
    pkill -TERM -f "public_gateway.py serve" ; exit 0 ;;
account)
    exec "$PY" "$DIR/scripts/change_account.py" ;;
backup|restore|reset)
    exec "$PY" "$DIR/scripts/keep_data.py" "$1" ;;
*) echo "Unknown action"; exit 1 ;;
esac
