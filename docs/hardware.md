# CB-91AI V1 Hardware Map

Target: **Cobalt CB-91AI**, original segment-LCD F-91W replacement board.
Sources: public `Cobalt-Watch/CB-91AI` (`firmware/boards/cobalt/cb91ai/cb91ai.dts`,
`cb91ai-pinctrl.dtsi`, `cb91ai_defconfig`, `watch/prj.conf`, `firmware/prebuilt/`,
and the `watch-dev-0.2.1+32` release manifest).

## SoC and memory

| Item | Value |
|---|---|
| MCU | Nordic nRF52840-QIAA, Cortex-M4F, 64 MHz, 1 MiB flash, 256 KiB RAM |
| External flash | Zetta ZD25WQ80C, 1 MiB (8 Mbit), QSPI, JEDEC `ba 40 14`, 1.65–3.6 V |
| External flash speed | up to 8 MHz SCK; quad enable: status2 bit 1 (`31h`) |
| Internal flash | MCUboot `0x00000`–`0x0BFFF`; slot0 `0x0C000` (`0x72000`); slot1 `0x7E000` (`0x72000`); storage `0xF0000` (`0x10000`) |
| Retained RAM | `0x2003FF00`–`0x2003FFFF` (256 bytes, three retention areas) |
| Boot | direct-XIP with revert; signed RSA-2048; MCUboot + two interleaved slot variants |
| Clock | 32.768 kHz LFXO, default correction +138000 ppb; PCLK32M HFXO for PDM |
| Watchdog | hardware WDT + task watchdog (3 s minimum, 1 s fallback) |
| Debug | SWD, RTT console (`CONFIG_USE_SEGGER_RTT=y`, no UART pads) |
| USB | USB device controller in DTS; used by bench self-test / developer workflows |

## Original F-91W display path (NOT MIP)

| Item | Value |
|---|---|
| Driver | ROHM BU97930, 3 COM × 24 SEG used |
| Bus | SPIM1 (`nordic,nrf-spim`), CS `P0.17`, up to 1 MHz, 3-wire write-only |
| Glass | stock Casio F-91W segment glass |
| Segment map | positions 0/1 weekday, 2/3 date, 4/5 hour, 6/7 minute, 8/9 second |
| Indicators | `(0,17)` signal, `(0,16)` bell, `(2,17)` PM, `(2,16)` 24H, `(1,10)` LAP, `(1,16)` colon |
| V1 wiring | glass COM0 → driver COM1; glass COM1 → driver COM2; glass COM2 → driver COM0 (reworked V1; `CONFIG_CB91AI_LCD_GLASS_COM2_ON_COM0=y`) |
| V1 quirk | glass SEG18 is unusable (driver COM0 bracket); Sensor Watch SEG s → driver output `23-s` for s<16, `s-16` for s≥16 |
| Driver RAM | 27 SEG outputs × 4 COM bits, one nibble per SEG, sent MSB-first in packed pairs |
| Driver commands | `MODESET 0x81`, `DISCTL 0x82`, `ADSET 0x83`, `BLKSET 0x84`, `APOFF 0x90`, `APON 0x91`, `SWRST 0x92`, `NORON 0x93`, `RAMWR 0xA0` |
| Backlight | RGB LED driven by PWM0 (3 channels, inverted polarity), firmware light control |

The glass map and character set were verified in Cobalt on V1 hardware by
raw-RAM walks (`firmware/tools/lcd_map.py`) and come from Sensor Watch's
`watch_private_display` tables.

## Buttons

Case buttons connect their input to the battery-positive metal frame; they are
active-high with internal pull-downs. They wake firmware through GPIO SENSE
events (no GPIOTE IN channel).

| Button | GPIO | Polarity | Code |
|---|---|---|---|
| LIGHT | `P1.09` | active-high | `INPUT_KEY_0` |
| MODE | `P0.12` | active-high | `INPUT_KEY_1` |
| ALARM | `P1.06` | active-high | `INPUT_KEY_2` |

## Sensors, audio, power

| Block | Details |
|---|---|
| BMA400 | Bosch accelerometer on TWIM0 `0x14`; INT1 `P1.05`, INT2 `P1.03`; I²C fast mode |
| Microphone | Knowles SPH0641LU4H-1 PDM MEMS; PDM0 with HFXO clock; power enable `P1.01` |
| LED | RGB LED via PWM0, three channels, active-low polarity (`PWM_POLARITY_INVERTED`) |
| Buzzer | Piezo on PWM1 (`cobalt,pwm-buzzer`) |
| Battery | CR2016; SAADC AIN6 through 1 M / 510 k divider; `V_AIN6 = V_bat × 510 / 1510` |
| SAADC internal | channel 1 = VDD (gain 1/6), channel 2 = VDDH/5 (gain 1/2), temperature sensor via Zephyr |
| Regulator | REG1 DC/DC with L4 10 µH; DCC enabled |
| Power | nRF52840 internal temperature sensor; cell voltage and boot/watchdog counters in retention |

## Radio / phone

- BLE peripheral, advertising as `CB-91AI` (dynamic name set by phone), 0 dBm,
  one connection, 2M PHY for updates/notes, MTU negotiated up to 498 bytes.
- Cobalt Link protocol carries notes, notifications, settings and OTA.
- Pairing: LE Secure Connections, passkey of five digits shown on the glass,
  single bond in settings.
- Updates: MCUmgr over BLE (SMP), sysbuild/MCUboot, direct-XIP with revert;
  each update needs a higher version, partial erase keeps the radio link.

## Mechanical / board facts relevant to emulation

- PCB outline 24.399 × 24.380 mm, 4 layers, 0.6 mm, 7 mechanical NPTH, case
  button/contact pads, CR2016 battery contacts on B.Cu.
- The original display glass is retained; the board replaces only the PCB.
- For the future MIP variant the display backend is isolated, but **not** part
  of this emulator target.
