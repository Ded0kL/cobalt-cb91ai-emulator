"""ROHM BU97930 segment-LCD driver model for the original Cobalt CB-91AI.

The model follows Cobalt's ``firmware/lib/lcd.c`` wiring for the stock F-91W
glass (V1 board with the glass COM2-on-driver-COM0 rework).  It decodes the
write-only 3-wire SPI command stream, keeps the driver's 27-nibble display RAM
and converts it to a 3 x 24 glass matrix that renderers can consume.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Command bytes (the high bit marks a command, low bit data on the wire).
CMD_MODESET = 0x81
CMD_DISCTL = 0x82
CMD_ADSET = 0x83
CMD_BLKSET = 0x84
CMD_APOFF = 0x90
CMD_APON = 0x91
CMD_SWRST = 0x92
CMD_NORON = 0x93
CMD_RAMWR = 0xA0

DRIVER_SEGS = 27
GLASS_SEGS = 24
GLASS_COMS = 3


@dataclass
class BU97930:
    """State machine for a BU97930 display driver."""

    glass_com2_on_com0: bool = True
    ram: list[int] = field(default_factory=lambda: [0] * DRIVER_SEGS)
    address: int = 0
    write_ram: bool = False
    expect_param: bool = False
    pending_command: int = 0
    display_on: bool = False
    line_inversion: bool = False
    drive_mode: int = 0
    duty_coms: int = 3
    frame_code: int = 2
    apoff: bool = True
    software_reset: bool = False

    def reset(self) -> None:
        self.ram = [0] * DRIVER_SEGS
        self.address = 0
        self.write_ram = False
        self.expect_param = False
        self.pending_command = 0
        self.display_on = False
        self.line_inversion = False
        self.drive_mode = 0
        self.duty_coms = 3
        self.frame_code = 2
        self.apoff = True
        self.software_reset = False

    def transaction(self, data: bytes) -> None:
        """Process one SPI chip-select transaction."""
        self.write_ram = False
        self.expect_param = False
        for byte in data:
            self._byte(byte)

    def _byte(self, byte: int) -> None:
        if self.expect_param:
            if self.pending_command == CMD_MODESET:
                self.display_on = bool(byte & 0x08)
                self.line_inversion = bool(byte & 0x04)
                self.drive_mode = byte & 0x03
                self.apoff = False
            elif self.pending_command == CMD_DISCTL:
                self.duty_coms = 4 if (byte & 0x0C) == 0 else 3
                self.frame_code = byte & 0x03
            elif self.pending_command == CMD_ADSET:
                self.address = 0
            elif self.pending_command == CMD_BLKSET:
                pass
            self.expect_param = False
            self.write_ram = False
            return

        if self.write_ram:
            if self.address < DRIVER_SEGS:
                self.ram[self.address] = (byte >> 4) & 0x0F
            self.address += 1
            if self.address < DRIVER_SEGS:
                self.ram[self.address] = byte & 0x0F
            self.address += 1
            return

        if byte & 0x80:
            cmd = byte & 0xFE if byte in (0x80, 0x81, 0x82, 0x83, 0x84) else byte
            # Command bytes are 0x81..0x84 and 0x90..0xA0; preserve exact byte.
            cmd = byte
            if cmd in (CMD_MODESET, CMD_DISCTL, CMD_ADSET, CMD_BLKSET):
                self.pending_command = cmd
                self.expect_param = True
            elif cmd == CMD_RAMWR:
                self.address = 0
                self.write_ram = True
            elif cmd == CMD_APOFF:
                self.apoff = True
            elif cmd == CMD_APON:
                self.apoff = False
            elif cmd in (CMD_SWRST, CMD_NORON):
                self.software_reset = cmd == CMD_SWRST
                if cmd == CMD_SWRST:
                    self.reset()
            else:
                # Unknown command: keep it isolated from RAM state.
                self.pending_command = cmd

    # --- Wiring: Sensor Watch glass -> BU97930 driver outputs -----------------
    @staticmethod
    def sensor_seg_to_driver_seg(seg: int) -> int | None:
        if seg == 18:
            return None  # V1 plot: hangs on driver COM0, not usable
        if seg < 16:
            return 23 - seg
        return seg - 16

    def glass(self) -> list[list[bool]]:
        """Return ``glass[com][seg]`` for glass COM0..2 and SEG0..23."""
        out = [[False] * GLASS_SEGS for _ in range(GLASS_COMS)]
        for glass_seg in range(GLASS_SEGS):
            driver_seg = self.sensor_seg_to_driver_seg(glass_seg)
            if driver_seg is None or driver_seg >= DRIVER_SEGS:
                continue
            nibble = self.ram[driver_seg]
            # driver bit n = driver COM(3 - n); wiring from Cobalt lcd.c:
            # glass COM0 -> driver COM1 (bit 2), glass COM1 -> driver COM2
            # (bit 1), glass COM2 -> driver COM0 (bit 3) when reworked.
            out[0][glass_seg] = bool(nibble & 0b0100)
            out[1][glass_seg] = bool(nibble & 0b0010)
            if self.glass_com2_on_com0:
                out[2][glass_seg] = bool(nibble & 0b1000)
        return out

    def raw_hex(self) -> str:
        """Driver display RAM, one nibble per SEG0..SEG26."""
        return "".join(f"{x:x}" for x in self.ram)

    def set_glass(self, glass: list[list[bool]]) -> None:
        """Populate driver RAM from a glass matrix (useful for fixtures/tests)."""
        self.ram = [0] * DRIVER_SEGS
        for glass_seg in range(GLASS_SEGS):
            driver_seg = self.sensor_seg_to_driver_seg(glass_seg)
            if driver_seg is None or driver_seg >= DRIVER_SEGS:
                continue
            nibble = 0
            if glass[0][glass_seg]:
                nibble |= 0b0100
            if glass[1][glass_seg]:
                nibble |= 0b0010
            if self.glass_com2_on_com0 and glass[2][glass_seg]:
                nibble |= 0b1000
            self.ram[driver_seg] = nibble
