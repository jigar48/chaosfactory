#!/bin/bash
# Runs the producer, worker and API in the background on a Mac, starting at login. Undo with: launchctl bootout gui/$UID/com.krisvik.chaosfactory
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; PY="${1:-$ROOT/.venv/bin/python}"; OUT="$HOME/Library/LaunchAgents/com.krisvik.chaosfactory.plist"
[ -x "$PY" ] || { echo "No Python at $PY. Pass its path as the first argument."; exit 1; }
mkdir -p "$ROOT/var" "$(dirname "$OUT")"
sed -e "s|__ROOT__|$ROOT|g" -e "s|__PYTHON__|$PY|g" "$ROOT/infrastructure/com.krisvik.chaosfactory.plist" > "$OUT"
launchctl bootout "gui/$UID/com.krisvik.chaosfactory" 2>/dev/null || true
launchctl bootstrap "gui/$UID" "$OUT"
echo "Running. Log: $ROOT/var/launchd.log"
