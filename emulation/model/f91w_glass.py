"""F-91W glass segment map and helpers shared by tests/tools/renderers.

The map is the Sensor Watch/Cobalt map: each of the ten digit positions has
eight entries (A..G plus the extra X segment); an entry is
``(glass_com << 6) | glass_seg``.  Indicators are separate glass coordinates.
Source: Cobalt-Watch/CB-91AI ``firmware/tools/lcd_map.py`` (Apache-2.0) and
Sensor Watch ``watch_private_display`` (MIT, (c) 2020 Joey Castillo).
"""

from __future__ import annotations

SEGMENT_MAP = [
    0x4E4F0E8E8F8D4D0D,
    0x0C8C4C4C8B4B4B0B,
    0xC049C00A49890949,
    0xC048088886874707,
    0xC053921252139352,
    0xC054511415559594,
    0xC057965616179716,
    0xC041804000018A81,
    0xC043420203048382,
    0xC045440506468584,
]

POSITION_NAMES = [
    "weekday 1", "weekday 2", "date tens", "date ones", "hour tens",
    "hour ones", "min tens", "min ones", "sec tens", "sec ones",
]

INDICATORS = {
    "signal": (0, 17),
    "bell": (0, 16),
    "PM": (2, 17),
    "24H": (2, 16),
    "LAP": (1, 10),
    "colon": (1, 16),
}

# Cobalt lcd.c character_set: ASCII 0x20..0x7e -> bits A..G + extra X.
CHARACTER_SET = [
    0x00, 0x60, 0x22, 0x63, 0x2D, 0x00, 0x44, 0x20, 0x39, 0x0F, 0xC0, 0x70, 0x04, 0x40, 0x40, 0x12,
    0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F, 0x00, 0x00, 0x58, 0x48, 0x4C, 0x53,
    0xFF, 0x77, 0x7F, 0x39, 0x3F, 0x79, 0x71, 0x3D, 0x76, 0x89, 0x0E, 0x75, 0x38, 0xB7, 0x37, 0x3F,
    0x73, 0x67, 0xF7, 0x6D, 0x81, 0x3E, 0x3E, 0xBE, 0x7E, 0x6E, 0x1B, 0x39, 0x24, 0x0F, 0x23, 0x08,
    0x02, 0x5F, 0x7C, 0x58, 0x5E, 0x7B, 0x71, 0x6F, 0x74, 0x10, 0x42, 0x75, 0x30, 0xB7, 0x54, 0x5C,
    0x73, 0x67, 0x50, 0x6D, 0x78, 0x62, 0x1C, 0xBE, 0x7E, 0x6E, 0x1B, 0x16, 0x36, 0x34, 0x01,
]


def position_segments(position: int) -> list[tuple[int, int]]:
    """Return the eight glass (com, seg) coordinates for a digit position."""
    entry = SEGMENT_MAP[position]
    out = []
    for index in range(8):
        byte = (entry >> (8 * index)) & 0xFF
        out.append((byte >> 6, byte & 0x3F))
    return out


def char_bits(char: str) -> int:
    code = ord(char)
    if not 0x20 <= code <= 0x7E:
        return 0
    return CHARACTER_SET[code - 0x20]


def render_text_to_glass(text: str) -> list[list[bool]]:
    """Create a glass matrix for a 10-character text fixture (uppercase)."""
    glass = [[False] * 24 for _ in range(3)]
    padded = text.upper().ljust(10)[:10]
    for pos, char in enumerate(padded):
        bits = char_bits(char)
        for index, (com, seg) in enumerate(position_segments(pos)):
            if index < 8 and bits & (1 << index):
                if com < 3 and seg < 24:
                    glass[com][seg] = True
    return glass
