# Architecture

## Design goals

1. **Real firmware, not a mock UI.** Run the actual Cobalt Zephyr/MCUboot image
   as ARM Cortex-M4F code so boot, drivers, power states and protocol behavior
   are exercised.
2. **Original CB-91AI first.** The primary display is the stock F-91W segment
   glass through the ROHM BU97930. MIP is deliberately not modelled here; the
   display interface is pluggable for a later board revision.
3. **Observable and controllable.** Every visible glass segment, button press,
   backlight level, battery/mic/sensor input and phone-side protocol event is
   available to a browser UI and to automated tests.
4. **Reproducible bootstrap.** Pin Renode and firmware versions; put the
   emulator models, firmware-load scripts, tests and docs in one repository.

## Emulation stack

```text
                 ┌─────────────────────────────────────────────┐
                 │ Browser UI (web/)                           │
                 │ SVG segment glass · buttons · backlight     │
                 │ battery/mic/motion controls · logs · PNG    │
                 └───────────────▲─────────────────────────────┘
                                 │ HTTP/SSE or WebSocket bridge
                 ┌───────────────┴─────────────────────────────┐
                 │ Emulator bridge (planned)                   │
                 │ frame/input transport + scenario runner     │
                 └───────────────▲─────────────────────────────┘
                                 │ Renode monitor / socket
┌────────────────────────────────┴──────────────────────────────┐
│ Renode machine "watch"                                        │
│                                                               │
│  nRF52840 CPU + NVIC + timers/RTC/wdt/egus/ppi/gpiote         │
│    │  internal flash 1 MiB ← MCUboot + slot0/slot1 + storage  │
│    │  RAM 256 KiB, retained RAM, FICR/UICR/NVMC               │
│    ├── SPIM1 ── BU97930 model ── F-91W glass 3×24 matrix      │
│    ├── QSPI ─── ZD25WQ80C 1 MiB NOR model                     │
│    ├── TWIM0 ── BMA400 I²C model (INT1/INT2)                  │
│    ├── PDM ──── SPH0641LU4H-1 microphone input/capture        │
│    ├── SAADC ── CR2016 curve + divider + internal channels    │
│    ├── PWM0/1 ─ RGB backlight + piezo buzzer                  │
│    ├── GPIO ─── LIGHT/MODE/ALARM buttons, mic enable, reset   │
│    └── radio ── BLE Medium or HCI bridge ↔ virtual phone      │
└───────────────────────────────────────────────────────────────┘
```

### Layers

| Layer | Location | Responsibility |
|---|---|---|
| Pure hardware models | `emulation/model/` | Protocol/state math with no Renode dependency; fastest to unit-test (BU97930, glass map, later flash/mic helpers) |
| Renode platform | `emulation/renode/` | `.repl`/`.resc` board description, PythonPeripheral adapters for missing nRF52840 blocks and external devices |
| Bridge | planned `emulation/bridge/` | Translates Renode memory/peripheral state and input events into JSON frames for UI/tests |
| Web UI | `web/` | Renders glass state, accepts button/pointer/key input, shows debug panels and device controls |
| Scenarios/tests | `tests/` + planned scenario files | Boot, UI fixtures, protocol regressions, screenshots |

## Display data flow

```text
Cobalt lcd.c
  └─ BU97930 commands + RAMWR bytes over SPIM1
       └─ Renode SPIM1 model / Python peripheral
            └─ BU97930 model (27 nibbles driver RAM)
                 └─ V1 wiring mapping
                      └─ 3 × 24 glass COM/SEG matrix
                           ├─ browser SVG renderer (uses exact SEGMENT_MAP)
                           ├─ raw matrix debug overlay
                           └─ PNG screenshot / test assertions
```

The browser fixture in this repository already uses the exact segment map; the
missing piece is the live Renode bridge.

### Why model BU97930 instead of patching `lcd.c`

Keeping the real `lcd.c` and the real SPI wire path catches command/driver bugs
(ADSET/RAMWR packing, COM inversion, duty, power state) and lets the same
firmware run on hardware unchanged. The model only interprets the documented
BU97930 command protocol.

## Missing Renode peripherals strategy

Renode's stock `nrf52840.repl` already provides:

- Cortex-M4, NVIC, RTCs, timers, watchdog, EGU/PPI, clock, GPIOTE/GPIO,
  UART, I2S, PDM, radio/BLE, RNG, ECB, TWI/SPI base blocks.

It does **not** provide full models for:

- NVMC + internal flash program/erase (needed for MCUboot/OTA/NVS),
- SPIM0/1/3, TWIM0/1 TWIM-specific EasyDMA paths,
- QSPI controller,
- SAADC,
- PWM0/1,
- USB device (bench self-test workflows),
- external board devices (BU97930, ZD25WQ80C, BMA400, switches/mic/backlight).

Plan:

1. Prefer Renode built-in models where behavior is sufficient.
2. Use `Python.PythonPeripheral` for fast iteration on register/event-level
   shims and early boot proof-of-concept (already used for QSPI probe).
3. Promote complex/stateful blocks (QSPI NOR, SPIM1+BU97930, SAADC, BLE bridge)
   to C# Renode plugins or external bus peripherals once behavior stabilizes,
   with interval/time accurate events and interrupts.
4. Keep pure logic (BU97930 decoding, glass mapping, flash semantics) in
   Python/C# modules covered by host tests, independent from Renode.

## Input and time model

- Buttons are GPIO inputs with active-high semantics; UI button down/up events
  drive pins through the bridge. Firmware sees normal GPIO SENSE wake events.
- RTC/time starts at a deterministic scenario timestamp; virtual time can be
  advanced instantly or run in real time.
- PDM microphone uses a file/stream source (WAV/PCM) feeding Renode's PDM
  peripheral; captured PCM is written back for VAD/LC3 tests.
- BMA400 motion is a scenario feed: register-level FIFO/interrupt updates from
  synthetic step/wrist gestures; a scripted API can later animate sensor state.
- Battery model maps state-of-charge to CR2016 open-circuit voltage and source
  resistance, exposed to SAADC; discharge rate is estimated from scenario time
  for UI display, not from analog current simulation.

## Phone and BLE

Two implementation paths, chosen after a PoC against the actual Cobalt binary:

1. **Renode BLE medium** — nRF52840 radio model + `BLEMedium`, with a virtual
   central node running Cobalt Link/OTA logic (small Zephyr/native app or
   Python bridge over a modelled HCI/transport).
2. **HCI/virtual transport bridge** — if the proprietary Nordic BLE controller
   binary cannot run reliably in Renode, keep the firmware mostly real and
   abstract only the link boundary; protocol/OTA tests still exercise Cobalt
   Link and MCUmgr code.

The browser UI exposes phone actions through the same scenario API:
paired/unpaired, connect/disconnect, pairing passkey, send note/notification,
time sync, start OTA, confirm/revert slot.

## App development loop (end goal)

1. Edit Cobalt-derived firmware/app in a local `firmware/` checkout.
2. Build the correct slot variant with Zephyr/sysbuild.
3. `scripts/load-firmware.sh` (planned) places the image into the emulated
   internal flash slot and resets MCUboot.
4. Browser shows the real glass and accepts buttons/phone/sensor input.
5. Automated scenario runs capture screenshots/state and fail on regressions.

## Security and safety

- The emulator never touches a physical watch, probe or coin cell.
- Only public firmware releases/repositories are used by bootstrap; signing keys
  are not included. For custom builds, use the development MCUboot key or your
  own key and never commit private keys.
- Emulation is for development and regression testing, not for validating RF,
  analog safety, battery charging (none in rev A) or production signoff.
