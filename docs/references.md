# References

- **Cobalt CB-91AI firmware and board definition**
  <https://github.com/Cobalt-Watch/CB-91AI>
  - `firmware/boards/cobalt/cb91ai/cb91ai.dts` — SoC/peripherals/partitions
  - `firmware/boards/cobalt/cb91ai/cb91ai_defconfig` — board config, RTT console
  - `firmware/watch/prj.conf`, `firmware/app/prj.conf` — watch/self-test features
  - `firmware/lib/lcd.c`, `firmware/lib/lcd.h` — BU97930 + glass wiring
  - `firmware/tools/lcd_map.py` — exact F-91W glass map
  - `firmware/prebuilt/cb91ai_mcuboot.hex` — public MCUboot image
  - Watch dev release: `watch-dev-0.2.1+32`
- **Renode**
  <https://github.com/renode/renode>
  - nRF52840 platform: `platforms/cpus/nrf52840.repl`
  - Python peripherals: `Python.PythonPeripheral`
- **Sensor Watch**
  <https://github.com/joeycastillo/Sensor-Watch>
  - F-91W glass segment table and character set used by Cobalt (MIT).
- **Original Cobalt / CB-91AI docs**
  <https://cobalt-watch.com/>

## What is intentionally not used as target here

- JDI MIP display and `f91-mip` board modifications — separate future display
  backend, not part of the original CB-91AI emulator target.
