#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PORT="${PORT:-8080}"
echo "Serving display lab at http://127.0.0.1:${PORT}/"
echo "Open it in a browser; keyboard: M = MODE, L = LIGHT, A = ALARM."
python3 -m http.server "${PORT}" --bind 127.0.0.1 --directory "$ROOT/web"
