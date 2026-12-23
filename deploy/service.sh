#!/bin/sh
set -eu
case "${1:-}" in
  start|stop|status|restart) ;;
  *) echo "Usage: $0 start|stop|status|restart edge|server" >&2; exit 2;;
esac
case "${2:-}" in
  edge|server) exec systemctl "$1" "classguard-$2.service";;
  *) echo "Choose edge or server" >&2; exit 2;;
esac
