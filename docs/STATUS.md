# Status

Updated: 2026-12-26. This file is deliberately blunt: it distinguishes what is
implemented and tested from what is only planned.

## Working today

### Hardware reference

- Target pinned as **Cobalt CB-91AI V1**, public firmware release
  `watch-dev-0.2.1+32`.
- Hardware map extracted from the public Cobalt DTS/Kconfig:
  - BU97930 segment driver on SPIM1, CS `P0.17`, stock F-91W glass 3 COM × 24 SEG;
  - Zetta ZD25WQ80C 1 MiB QSPI NOR, JEDEC `ba 40 14`;
  - BMA400 on TWIM0 `0x14`, INT1 `P1.05`, INT2 `P1.03`;
  - SAADC AIN6 battery divider 1 M / 510 k, VDD/VDDH internal channels;
  - PDM microphone (power enable `P1.01`), PWM0 RGB LED, PWM1 piezo;
  - LIGHT `P1.09`, MODE `P0.12`, ALARM `P1.06`, active-high;
  - internal flash: MCUboot `0x0`, slot0 `0xC000` (size `0x72000`), slot1
    `0x7E000` (size `0x72000`), storage `0xF0000` (size `0x10000`);
  - retained RAM `0x2003FF00`, 256 bytes; stack top `0x200070C0` at MCUboot
    reset (application uses the rest of the 256 KiB RAM).

### BU97930 + F-91W glass model

- `emulation/model/bu97930.py` decodes the write-only 3-wire SPI command stream
  (`MODESET`, `DISCTL`, `ADSET`, `BLKSET`, `APOFF/APON`, `SWRST`, `NORON`,
  `RAMWR`), keeps the 27-nibble driver RAM and converts it to a 3 × 24 glass
  matrix using Cobalt's V1 wiring (`glass COM0 → driver COM1`,
  `glass COM1 → driver COM2`, `glass COM2 → driver COM0` on the reworked V1).
- `emulation/model/f91w_glass.py` contains the exact Sensor Watch/Cobalt segment
  map, indicator coordinates and character table.
- Unit tests cover command parsing, packed RAM writes, wiring round-trips, the
  unreachable glass SEG18 plot and fixture character rendering.

### Browser LCD lab

- Zero-dependency static page (`web/`) showing an SVG rendering of the stock
  F-91W glass from the same `COM/SEG` map: 10 digit positions, A–G/X segments,
  signal/bell/LAP/PM/24H/colon, RGB backlight overlay, raw 3 × 24 glass matrix,
  BU97930 state panel.
- Working demo fixtures (clock, date, alarm, message, all-segments), pointer and
  keyboard button input and a `postMessage` hook reserved for the live bridge.
- This is a **display fixture**, not yet driven by the real firmware.

### Bootstrap and Renode boot proof-of-concept

- `scripts/bootstrap.sh` downloads pinned Renode 1.17.1 portable and the Cobalt
  `watch-dev-0.2.1+32` release, fetches the public MCUboot HEX, assembles a
  1 MiB flash image and generates bootstrap register blobs.
- `scripts/run-boot-poc.sh` boots that image on Renode's nRF52840 platform with
  modeled FICR/UICR/NVMC and a minimal QSPI register shim.
- Observed progress:
  - first boot writes UICR.REGOUT0 and resets; our pre-provisioned UICR blobs
    prevent the infinite first-boot loop;
  - MCUboot starts from `0x0` and firmware execution reaches early QSPI driver
    activity;
  - the minimal QSPI shim lets the driver probe/deinit exit instead of spinning
    forever on `QSPI:EVENTS_READY`.
- The run currently stops/does not yet reach the display path. Missing modules
  include a real QSPI NOR, SPIM1/BU97930, PPI/clock event wiring, SAADC, PWM,
  PDM, BMA400, and the BLE controller/link. The boot PoC writes the final
  PC/LR/SP to `build/boot-state.txt` and full Renode output to
  `build/boot-poc.log`.

## Not implemented yet

- Real QSPI NOR model (ZD25WQ80C commands, DMA TX/RX, erase/program/delay/DPD).
- SPIM1 controller plus BU97930 peripheral attached to the real bus; live glass
  frames from firmware to the browser.
- Renode ↔ web bridge (frame streaming, button injection, backlight/mic/battery
  controls).
- BMA400 I²C model and interrupt injection.
- SAADC battery curve; PDM microphone input/capture; PWM piezo/LED models.
- BLE virtual central/phone, pairing/passkey, Cobalt Link, notifications,
  MCUmgr/SMP OTA + slot confirm/revert.
- App developer automation: build/load own firmware, scenario scripts, golden
  screenshots, CI emulator tests.

## Known technical risks

1. **BLE controller**: Cobalt uses the nRF52840/Zephyr BLE controller; Renode's
   nRF52840 radio/BLE peripheral support must be validated with the actual
   release image and SoftDevice Controller binary. If needed, the phone side can
   be bridged at HCI/serial level without changing the app code.
2. **Missing/custom Renode peripherals**: Renode's stock nRF52840 platform lacks
   SPIM1/SPIM3, QSPI, SAADC and PWM models. They can be added as Python
   peripherals or C# Renode plugins; the first boot PoC uses Python shims for
   fast iteration.
3. **MCUboot direct-XIP trailers**: the release application slots are flashed
   without swap trailers; boot validation/confirmation must match Cobalt's
   `SB_CONFIG_MCUBOOT_MODE_DIRECT_XIP_WITH_REVERT` rules.

## Evidence

- Tests: `./scripts/test.sh`.
- Boot log: `build/boot-poc.log` (generated locally by
  `./scripts/run-boot-poc.sh`).
- No hardware was harmed; no physical CB-91AI board is assumed to be connected.
