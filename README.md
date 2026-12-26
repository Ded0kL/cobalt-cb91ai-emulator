# Cobalt CB-91AI Full-System Emulator

[![CI](https://github.com/Ded0kL/cobalt-cb91ai-emulator/actions/workflows/ci.yml/badge.svg)](https://github.com/Ded0kL/cobalt-cb91ai-emulator/actions/workflows/ci.yml)

An open engineering preview of a **full-system emulator for the original Cobalt
CB-91AI V1 watch** — the nRF52840 replacement board that keeps the Casio F-91W
case, glass, buttons and CR2016 cell.

The goal is to make the real Cobalt firmware visible and controllable in a
browser: see the **original segment LCD (ROHM BU97930 driving the stock F-91W
glass)**, press the three buttons, supply microphone/motion/battery input,
simulate the phone side of Cobalt Link and BLE OTA, and use the same environment
to develop and test new watch applications.

> **Scope note:** this project targets the **original CB-91AI with the stock
> segment glass**. It is not the MIP display mod. The emulator core is designed
> so a MIP display backend can be added later, but that is out of scope here.

## Current status (early preview)

| Area | State |
|---|---|
| Hardware reference for CB-91AI V1 | Documented in [`docs/hardware.md`](docs/hardware.md) |
| BU97930 driver model + F-91W glass wiring | Implemented in Python, unit-tested |
| Browser display lab (segment glass, buttons, backlight, raw matrix) | Working with demo fixtures |
| Bootstrap: Renode 1.17.1 + Cobalt dev firmware release | Working (`scripts/bootstrap.sh`) |
| Flash image assembly (MCUboot + slot0/slot1 + UICR/FICR/NVMC blobs) | Working (`scripts/make_flash.py`) |
| Headless Renode boot proof-of-concept | Early firmware init runs; full boot not complete |
| Live firmware → browser frames / button injection | Protocol planned, bridge not implemented yet |
| Full QSPI flash, BU97930 on-spi, PDM, BMA400, SAADC, PWM, BLE/phone | Roadmap phase 1–3 |

See [`docs/STATUS.md`](docs/STATUS.md) for the exact current bring-up state and
[`docs/ROADMAP.md`](docs/ROADMAP.md) for acceptance criteria.

## Quick start

Requirements: Linux x86-64, `bash`, `curl`, `unzip`, `python3`, `node`, network
access for the first bootstrap.

```bash
git clone https://github.com/Ded0kL/cobalt-cb91ai-emulator.git
cd cobalt-cb91ai-emulator

# Download pinned Renode + Cobalt firmware release and build local images
./scripts/bootstrap.sh

# Run unit tests and JS syntax check
./scripts/test.sh

# Open the interactive LCD lab (demo fixtures; no Renode needed)
./scripts/serve-web.sh
# -> http://127.0.0.1:8080/

# Run the early headless Renode boot proof-of-concept
./scripts/run-boot-poc.sh
```

Keyboard shortcuts in the LCD lab: **M** = MODE, **L** = LIGHT, **A** = ALARM.
The three watch buttons also respond to pointer/touch input.

## What the final emulator will do

- Run the real Cobalt `watch` and bench `app` Zephyr/MCUboot images inside Renode
  on a modelled nRF52840.
- Model every CB-91AI V1 peripheral that the firmware touches:
  - **BU97930** segment LCD on SPIM1 (CS `P0.17`), 3 COM × 24 SEG, and the exact
    F-91W glass segment map. The browser renders the original digits, colon,
    hints and icons; raw driver RAM is inspectable.
  - **Zetta ZD25WQ80C** 1 MiB QSPI NOR flash (erase/program/read, deep
    power-down) and the internal MCUboot partitions/NVS.
  - **BMA400** accelerometer on TWIM0 (`0x14`), interrupts `P1.05`/`P1.03`.
  - **SPH0641LU4H-1** PDM microphone (enable `P1.01`) with WAV/stream injection
    and captured PCM for VAD/LC3 tests.
  - **SAADC** battery divider (AIN6) + VDD/VDDH, **PWM0** RGB backlight and
    **PWM1** piezo buzzer.
  - LIGHT/MODE/ALARM buttons (`P1.09`, `P0.12`, `P1.06`), watchdog, RTC and
    retained RAM.
  - **BLE + virtual phone**: pairing/passkey, Cobalt Link, notifications,
    MCUmgr/SMP OTA and MCUboot direct-XIP slot confirmation/revert.
- Control everything from a web UI: glass view, real-time brightness/colour,
  mic audio, motion presets, cell voltage, reset/watchdog, logs, screenshots.
- Load a freshly built Cobalt/f91mip firmware and iterate on custom screens and
  apps without hardware.

## Repository layout

```text
docs/                         Architecture, hardware map, status, roadmap, app workflow
emulation/model/              Pure-Python hardware models (BU97930, glass map)
emulation/renode/peripherals  Renode PythonPeripheral shims/models
web/                          Zero-dependency browser LCD lab / emulator UI
scripts/                      Bootstrap, flash builder, boot PoC, tests, server
tests/                        Python unit tests
.github/workflows/            CI: Python tests + JS syntax check
```

## Hardware target

Original **Cobalt CB-91AI V1** from the public
[`Cobalt-Watch/CB-91AI`](https://github.com/Cobalt-Watch/CB-91AI) firmware
repository (Apache-2.0):

- Nordic **nRF52840-QIAA** (Cortex-M4F, 1 MiB internal flash, 256 KiB RAM);
- **ROHM BU97930** segment LCD driver on SPIM1, CS `P0.17`, stock F-91W glass
  (`3 COM × 24 SEG`);
- **Zetta ZD25WQ80C** external QSPI NOR, 8 Mbit (1 MiB), JEDEC `ba 40 14`;
- **BMA400** accelerometer on TWIM0 `0x14`;
- PDM microphone, SAADC battery/temperature channels, PWM RGB LED and piezo;
- three active-high case buttons, CR2016 cell, SWD/USB on the bench build.

Full pin/peripheral details and exact DTS references are in
[`docs/hardware.md`](docs/hardware.md).

## Roadmap in one paragraph

1. **Boot PoC:** finish the first Renode boot chain and document every missing
   register/peripheral.
2. **Display MVP:** BU97930 on SPIM1 → live glass frames in the web UI; buttons,
   RTC, backlight; see the real watch clock on screen.
3. **Storage/audio/sensors:** QSPI flash model, NVS, PDM/VAD/LC3, BMA400,
   SAADC, PWM, watchdog/reset.
4. **Phone and updates:** BLE virtual central/phone pairing, Cobalt Link,
   notifications, MCUmgr/SMP OTA, confirm/revert.
5. **App workflow:** firmware load/restart from UI, deterministic scenarios,
   screenshots/video, regression tests and CI.

Detailed milestones and exit criteria are in [`docs/ROADMAP.md`](docs/ROADMAP.md).

## Limitations to be honest about

This is a **digital full-system emulator**, not a physics/analog replica. It
will reproduce firmware logic, interfaces and interaction scenarios, but not
RF propagation, antenna impedance, MIP optics, real current draw, button feel or
mechanical FPC/frame fit. Those still require the physical board, VNA and the
watch case.

## References and attribution

- [Cobalt-Watch/CB-91AI](https://github.com/Cobalt-Watch/CB-91AI) — open
  Zephyr firmware, board DTS, tools and host tests (Apache-2.0).
- [Renode](https://renode.io/) — full-system MCU/peripheral emulation framework
  (MIT).
- F-91W glass segment table and character set follow Cobalt/Sensor Watch
  (`joeycastillo/Sensor-Watch`, MIT for the relevant tables) — see
  [`NOTICE`](NOTICE).

This is an independent community project, not affiliated with Casio or Cobalt
Technologies. It is an early engineering preview and not production-ready.
