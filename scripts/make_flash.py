#!/usr/bin/env python3
"""Build the 1 MiB nRF52840 flash image and bootstrap peripheral blobs.

The Cobalt release ships two application slot binaries.  For a first-boot
image we place the public MCUboot HEX at 0x0, slot 0 at 0xC000 and slot 1 at
0x7E000 (the CB-91AI V1 partition layout from cb91ai.dts).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

FLASH_SIZE = 0x100000
SLOT0 = 0x0000C000
SLOT1 = 0x0007E000
UICR_BASE = 0x10001000
FICR_BASE = 0x10000000
NVMC_BASE = 0x4001E000


def parse_ihex(text: str) -> dict[int, int]:
    mem: dict[int, int] = {}
    upper = 0
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith(":"):
            continue
        count = int(line[1:3], 16)
        addr = int(line[3:7], 16)
        kind = int(line[7:9], 16)
        data = bytes.fromhex(line[9:9 + 2 * count])
        if kind == 0:
            base = upper + addr
            for i, byte in enumerate(data):
                mem[base + i] = byte
        elif kind == 4:
            upper = int.from_bytes(data, "big") << 16
    return mem


def load_hex(path: Path) -> bytearray:
    mem = parse_ihex(path.read_text())
    if not mem:
        raise ValueError(f"no data records in {path}")
    top = max(mem) + 1
    out = bytearray(b"\xff" * top)
    for address, byte in mem.items():
        out[address] = byte
    return out


def build(args: argparse.Namespace) -> dict:
    fw_dir = args.firmware_dir
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "periph").mkdir(exist_ok=True)

    mcuboot_path = args.mcuboot_hex or (fw_dir / "cb91ai_mcuboot.hex")
    slot0_path = fw_dir / "cb91ai-slot0.bin"
    slot1_path = fw_dir / "cb91ai-slot1.bin"
    for path in (mcuboot_path, slot0_path, slot1_path):
        if not path.is_file():
            raise FileNotFoundError(path)

    mcuboot = load_hex(mcuboot_path)
    slot0 = slot0_path.read_bytes()
    slot1 = slot1_path.read_bytes()
    if len(mcuboot) > SLOT0:
        raise ValueError(f"MCUboot image too large: {len(mcuboot)} > {SLOT0}")
    if len(slot0) > SLOT1 - SLOT0 or len(slot1) > FLASH_SIZE - SLOT1:
        raise ValueError("application slot image does not fit partition")

    flash = bytearray(b"\xff" * FLASH_SIZE)
    flash[:len(mcuboot)] = mcuboot
    flash[SLOT0:SLOT0 + len(slot0)] = slot0
    flash[SLOT1:SLOT1 + len(slot1)] = slot1
    (out_dir / "full-flash.bin").write_bytes(flash)

    # FICR.INFO.VARIANT = "AAD0" (legacy die, build code D), matching the V1.
    ficr = bytearray(b"\xff" * 0x1000)
    ficr[0x130:0x134] = (0x41414430).to_bytes(4, "little")
    (out_dir / "periph" / "ficr.bin").write_bytes(ficr)

    # First-boot provisioning already done: UICR.REGOUT0 is 3.0 V, APPROTECT erased.
    uicr = bytearray(b"\xff" * 0x1000)
    uicr[0x304:0x308] = (0xFFFFFFFC).to_bytes(4, "little")
    (out_dir / "periph" / "uicr.bin").write_bytes(uicr)

    # Minimal NVMC register window: READY reads as ready (1) at 0x400.
    nvmc = bytearray(0x1000)
    nvmc[0x400:0x404] = (1).to_bytes(4, "little")
    (out_dir / "periph" / "nvmc.bin").write_bytes(nvmc)

    meta = {
        "flash_size": FLASH_SIZE,
        "regions": {
            "mcuboot": [0, len(mcuboot)],
            "slot0": [SLOT0, SLOT0 + len(slot0)],
            "slot1": [SLOT1, SLOT1 + len(slot1)],
        },
        "files": {
            "flash": "full-flash.bin",
            "ficr": "periph/ficr.bin",
            "uicr": "periph/uicr.bin",
            "nvmc": "periph/nvmc.bin",
        },
    }
    (out_dir / "layout.json").write_text(json.dumps(meta, indent=2) + "\n")
    return meta


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--firmware-dir", type=Path, default=Path(".cache/firmware"))
    parser.add_argument("--out-dir", type=Path, default=Path("build"))
    parser.add_argument("--mcuboot-hex", type=Path, default=None)
    args = parser.parse_args()
    meta = build(args)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
