#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PYTHONPATH="$ROOT" python3 -m unittest discover -s tests -v
node --check web/app.js
echo "[test] Python unit tests + web JS syntax OK"
