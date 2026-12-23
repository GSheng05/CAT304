#!/bin/sh
# Native edge install only: no database, Node, broker or dashboard.
set -eu
cd "$(dirname "$0")/.."
umask 077
ulimit -c 0
python="${CG_PYTHON:-python3}"
if ! "$python" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
    echo "ClassGuard edge requires Python 3.10+ (3.12 preferred). Check JetPack compatibility." >&2
    exit 1
fi
if [ ! -x .venv/bin/python ]; then
    "$python" -m venv .venv
fi
if ! .venv/bin/python -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
    echo "Existing .venv uses unsupported Python; prepare a separate Python 3.10+ venv." >&2
    exit 1
fi
.venv/bin/python -m pip install --only-binary=:all: -r requirements-edge.txt
if [ -n "${CG_EDGE_ASR:-}" ]; then
    .venv/bin/python -m pip install --only-binary=:all: -r requirements-asr.txt
else
    for arg in "$@"; do
        case "$arg" in
            --semantic-model|--semantic-model=*) .venv/bin/python -m pip install --only-binary=:all: -r requirements-asr.txt; break;;
        esac
    done
fi
exec .venv/bin/python -m deploy.edge_preflight "$@"
