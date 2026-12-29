#!/bin/sh
# Run as an unprivileged user from a Linux or WSL2 terminal.
set -eu
cd "$(dirname "$0")/.."
umask 077
ulimit -c 0
if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
fi
.venv/bin/python -m pip install -r requirements-demo.txt
for arg in "$@"; do
    case "$arg" in
    --semantic-model|--semantic-model=*)
        .venv/bin/python -m pip install -r requirements-asr.txt
        break;;
    esac
done
npm --prefix deploy ci --no-audit --no-fund
npm --prefix dashboard ci --no-audit --no-fund
npm --prefix dashboard run build
exec .venv/bin/python -m deploy.demo --school "$@"
