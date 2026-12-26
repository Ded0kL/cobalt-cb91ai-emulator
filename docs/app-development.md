# Developing Apps With the Emulator

This page describes the intended daily workflow once the full emulator stack is
connected. The current preview already provides the LCD fixture and the pure
BU97930/glass models used by the final loop.

## Target workflow

```bash
# 1. Get the firmware source and build dependencies (outside this repo)
git clone https://github.com/Cobalt-Watch/CB-91AI.git firmware
# follow firmware/README.md: west init/update, Zephyr SDK 1.0.1,
# build watch or app with sysbuild

# 2. Build your modified watch image
west build --sysbuild -b cb91ai -s firmware/watch -d build/watch -p always \
  -- -DBOARD_ROOT=$PWD/firmware -DEXTRA_CONF_FILE=debug.conf

# 3. Load it into the emulator (planned scripts/load-firmware.sh)
./scripts/load-firmware.sh build/watch/zephyr/zephyr.signed.bin

# 4. Run the emulator + browser UI
./scripts/run-emulator.sh --firmware build/watch/zephyr/zephyr.signed.bin
```

The emulator will place the application in the correct MCUboot slot (slot 0 or
slot 1 depending on the variant), reset the machine and expose the glass and
buttons to the browser.

## What you can test without hardware

- Glass layout, visibility, indicators, colon, day/date/time fields.
- Button handling, gestures, debounce and wake paths (with deterministic press
  scripts).
- Screen switching, clock rollover, alarm/timer UI, settings persistence.
- Note recording path: PDM waveform → VAD → LC3 → QSPI storage → playback.
- Motion paths: BMA400 interrupt and gesture/wrist-raise logic.
- Battery/SAADC and low-battery UI using injected CR2016 voltage curves.
- Phone-side Cobalt Link and OTA flows with a virtual central/phone.
- Regression screenshots of expected glass states and protocol vectors.

## Debugging tips

- Start with `debug.conf` firmware: it enables the RTT shell/logging and debug
  services. Renode can expose RTT or UART-like logs through the bridge.
- Use the raw BU97930 matrix in the UI (COM0..2 × SEG0..23) when a segment looks
  wrong; compare against `python3 firmware/tools/lcd_map.py` in the Cobalt repo.
- The known V1 glass quirks are real firmware behavior:
  - glass COM2 requires the V1 rework mapping (`glass_com2_on_com0`);
  - glass SEG18 is not reachable and stays off;
  - wiring maps Sensor Watch SEG `s` to driver output `23 - s` (s < 16) or
    `s - 16` (s >= 16), skipping SEG18.
- MCUboot direct-XIP with revert requires the correct slot variant and
  increasing version (`VERSION_TWEAK` is compared). If an update reverts, check
  slot choice and confirmation hooks before blaming the app.

## Adding a new app / screen

1. Keep hardware access behind Cobalt `firmware/lib/` APIs (`lcd`, clock,
   buttons, note, link, accel).
2. Add pure-logic host tests under `firmware/tests/host` where possible.
3. Add an emulator scenario with initial time/battery and button script.
4. Capture expected screenshots and commit them with the scenario.
5. Run `./scripts/test.sh` and the emulator scenario before opening a PR.

## Limitations

Do not use the emulator as an RF/VNA substitute or as analog power measurement.
It checks firmware behavior and digital interfaces, not antenna gain, current
consumption or optical/mechanical fit.
