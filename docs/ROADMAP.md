# Roadmap and Exit Criteria

Each phase ends with a demonstrable artifact and tests. Do not move the target
from the original CB-91AI V1 segment display to MIP.

## Phase 0 — Repository and boot proof-of-concept (current)

Deliverables:
- [x] CB-91AI V1 hardware map from public Cobalt DTS/Kconfig.
- [x] Pure-Python BU97930 model + exact F-91W glass map with unit tests.
- [x] Browser LCD lab demo fixtures (display fixture, not live firmware).
- [x] Pinned bootstrap for Renode 1.17.1 + Cobalt dev release + MCUboot HEX.
- [x] Flash image builder (MCUboot + slot0/slot1 + FICR/UICR/NVMC blobs).
- [x] Headless Renode boot PoC; document where it stops.

Exit:
- `./scripts/test.sh` passes.
- `./scripts/run-boot-poc.sh` reproduces the documented boot state from a clean
  checkout.
- Every missing peripheral/reset cause in the boot chain is listed in
  `docs/STATUS.md`.

## Phase 1 — Live display MVP

Goal: the real firmware's clock face is visible in the browser and buttons
work.

Tasks:
- Implement QSPI NOR model (or pass-through) enough for `nrf_qspi_nor` probe,
  JEDEC read, status read/write and later read/erase/program.
- Implement SPIM1 controller path + BU97930 Python/C# peripheral with real CS
  transaction framing, events/interrupts and correct command decoding.
- Model GPIO/GPIOTE/SENSE wake paths for LIGHT/MODE/ALARM inputs.
- Verify LFCLK/RTC/clock events needed by Zephyr timekeeping and watchdog.
- Define bridge protocol: `glass` frames, `input` button events, `backlight`,
  raw driver state, `reset`, status/log lines.
- Connect bridge to `web/`, replacing demo fixtures in Live mode.

Exit:
- Firmware boots to application without unhandled faults/reset loops.
- Browser shows correct time digits/colon/icons from real BU97930 writes.
- Clicks and keyboard change firmware-visible button state; MODE/LIGHT produce
  expected screen behavior.
- Screenshot from emulator matches the known glass segment map.

## Phase 2 — Storage, audio, sensors, power UI

Tasks:
- Full ZD25WQ80C model: 1 MiB, 4 KiB sectors, page program, read, quad-enable
  status bits, busy timing, deep power-down enter/exit, JEDEC ID `ba 40 14`.
- NVMC/internal flash write/erase enough for settings/NVS and MCUboot trailers;
  persistence across resets in scenario files.
- BMA400 I²C model: ID, register reads/writes, FRIEND/INT1/INT2 wake, data
  injection for wrist-raise and steps.
- PDM microphone source/sink: WAV/stream injection, captured PCM export, verify
  VAD and LC3 note path.
- SAADC battery divider model + CR2016 voltage/SoC control; internal VDD/VDDH
  and temperature channels.
- PWM0 RGB backlight model feeding glass glow in UI; PWM1 piezo to WAV/event.
- Watchdog/reset/retained-RAM semantics verified (NVS/retention survive or
  invalidate as real hardware).

Exit:
- Record a short note in emulator → stored in QSPI flash → visible/playable
  after reset.
- Wrist-raise/step scenario wakes UI; battery UI matches injected cell curve;
  backlight and piezo respond.
- No unmodelled peripheral accesses in boot/watch self-test logs.

## Phase 3 — Full phone / BLE / OTA path

Tasks:
- Validate nRF52840 BLE controller behavior in Renode with Cobalt release image;
  decide BLE medium vs HCI/transport bridge.
- Virtual central/phone with Cobalt Link protocol; pairing passkey flow; bond
  settings persistence.
- Notifications, time/battery status, note transfer, unread acknowledgement.
- MCUmgr/SMP OTA over BLE using `ble_update.py`/`dfu_zip.py` semantics:
  slot selection, test/confirm, reset/revert, version compare including build
  number.
- Web UI phone panel: paired state, passkey, message composer, update loader,
  slot status and revert confirmation.

Exit:
- Pair and exchange Cobalt Link messages between firmware and virtual phone.
- Perform a full dev OTA update in emulator and confirm slot switch; simulate a
  bad/unconfirmed image and verify MCUboot revert.
- Automated BLE/OTA scenario passes in CI.

## Phase 4 — App development harness

Tasks:
- Document and script Cobalt firmware build (Zephyr v4.4.2, sysbuild, Python
  tools) and loading into emulator slots.
- Add custom-app example/template and screen fixture tests.
- Scenario runner (YAML/JSON): start time, battery, mic file, gestures, button
  script, phone actions, screenshot expectations.
- Add deterministic screenshots/PNG artifacts and headless CI emulation job.
- Optional: performance/watchdog time scaling and long-run fast-forward tests.

Exit:
- A developer can change a screen/app, rebuild, load, interact in browser, and
  run an automated scenario without touching hardware.
- CI runs host unit tests + at least one emulated boot/display/input scenario.

## Non-goals / explicit limits

- Analog RF/antenna impedance, real current consumption, MIP display optics,
  physical case/FPC/mechanical fit, water resistance, and production
  certification are not emulated.
- MIP f91-mip board support is future work; keep the display backend pluggable
  but do not mix it into CB-91AI initial milestones.
