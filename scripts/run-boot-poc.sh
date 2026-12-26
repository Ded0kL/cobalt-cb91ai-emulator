#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RENODE="$(cat "$ROOT/.cache/renode-path" 2>/dev/null || true)"

if [[ -z "$RENODE" || ! -x "$RENODE" || ! -f "$ROOT/build/full-flash.bin" ]]; then
  "$ROOT/scripts/bootstrap.sh"
  RENODE="$(cat "$ROOT/.cache/renode-path")"
fi

RESC="$ROOT/build/boot-poc.resc"
STATE="$ROOT/build/boot-state.txt"
LOG="$ROOT/build/boot-poc.log"
rm -f "$LOG" "$STATE"

cat > "$RESC" <<EOF
mach create "watch"
machine LoadPlatformDescription @platforms/cpus/nrf52840.repl
machine LoadPlatformDescriptionFromString "ficr: Memory.MappedMemory @ sysbus 0x10000000 { size: 0x1000 }"
machine LoadPlatformDescriptionFromString "uicr: Memory.MappedMemory @ sysbus 0x10001000 { size: 0x1000 }"
machine LoadPlatformDescriptionFromString "nvmc: Memory.MappedMemory @ sysbus 0x4001E000 { size: 0x1000 }"
machine LoadPlatformDescriptionFromString "qspi: Python.PythonPeripheral @ sysbus 0x40029000 { size: 0x1000; initable: true; filename: \"$ROOT/emulation/renode/peripherals/qspi.py\" }"
sysbus LoadBinary @$ROOT/build/periph/ficr.bin 0x10000000
sysbus LoadBinary @$ROOT/build/periph/uicr.bin 0x10001000
sysbus LoadBinary @$ROOT/build/periph/nvmc.bin 0x4001E000
sysbus LoadBinary @$ROOT/build/full-flash.bin 0
cpu VectorTableOffset 0
emulation SetGlobalQuantum "0.0001"
emulation RunFor "0.5"
python "cpu=monitor.Machine.SystemBus.GetCPUs()[0]; f=open('$STATE','w'); f.write('PC='+hex(cpu.PC.RawValue)+' LR='+hex(cpu.LR.RawValue)+' SP='+hex(cpu.GetRegister(13).RawValue)); f.close()"
quit
EOF

echo "[boot-poc] running Renode (headless, 0.5 s virtual time)"
set +e
timeout "${BOOT_POC_TIMEOUT:-30}" "$RENODE" --disable-gui --plain --hide-monitor \
  -e "include @$RESC" > "$LOG" 2>&1
status=$?
set -e
cat "$STATE" 2>/dev/null || true
echo "[boot-poc] renode exit=$status; log=$LOG"
exit 0
