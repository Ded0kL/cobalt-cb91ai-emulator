#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CACHE="$ROOT/.cache"
RENODE_VERSION="${RENODE_VERSION:-1.17.1}"
RENODE_URL="https://github.com/renode/renode/releases/download/v${RENODE_VERSION}/renode-${RENODE_VERSION}.linux-portable.tar.gz"
FW_URL="${CB91AI_FW_URL:-https://github.com/Cobalt-Watch/CB-91AI/releases/download/watch-dev-0.2.1%2B32/cb91ai-watch-dev-0.2.1%2B32.zip}"
MCUBOOT_URL="${CB91AI_MCUBOOT_URL:-https://raw.githubusercontent.com/Cobalt-Watch/CB-91AI/main/firmware/prebuilt/cb91ai_mcuboot.hex}"
PYTHON="${PYTHON:-python3}"

mkdir -p "$CACHE" "$ROOT/build"

if [[ "${SKIP_RENODE:-0}" != "1" ]]; then
  RENODE_DIR="$CACHE/renode/renode_${RENODE_VERSION}-portable"
  if [[ ! -x "$RENODE_DIR/renode" ]]; then
    mkdir -p "$CACHE/renode"
    echo "[bootstrap] downloading Renode ${RENODE_VERSION}"
    curl -L --fail --silent --show-error "$RENODE_URL" -o "$CACHE/renode/renode.tar.gz"
    tar -xzf "$CACHE/renode/renode.tar.gz" -C "$CACHE/renode"
  fi
  printf '%s\n' "$RENODE_DIR/renode" > "$CACHE/renode-path"
fi

FW_DIR="$CACHE/firmware"
if [[ ! -f "$FW_DIR/cb91ai-slot0.bin" || ! -f "$FW_DIR/cb91ai_mcuboot.hex" ]]; then
  mkdir -p "$FW_DIR"
  echo "[bootstrap] downloading Cobalt CB-91AI watch firmware release"
  curl -L --fail --silent --show-error "$FW_URL" -o "$CACHE/firmware.zip"
  unzip -o "$CACHE/firmware.zip" -d "$FW_DIR" >/dev/null
  curl -L --fail --silent --show-error "$MCUBOOT_URL" -o "$FW_DIR/cb91ai_mcuboot.hex"
fi

echo "[bootstrap] building flash image and bootstrap register blobs"
"$PYTHON" "$ROOT/scripts/make_flash.py" \
  --firmware-dir "$FW_DIR" \
  --out-dir "$ROOT/build"

echo "[bootstrap] done"
