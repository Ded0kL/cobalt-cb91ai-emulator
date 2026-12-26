import unittest

from emulation.model.bu97930 import (
    BU97930,
    CMD_ADSET,
    CMD_APOFF,
    CMD_APON,
    CMD_DISCTL,
    CMD_MODESET,
    CMD_RAMWR,
)
from emulation.model.f91w_glass import INDICATORS, position_segments, render_text_to_glass


class BU97930Tests(unittest.TestCase):
    def test_modeset_and_display_control(self):
        drv = BU97930()
        drv.transaction(bytes([CMD_MODESET, 0x0C]))  # display on, line inversion
        self.assertTrue(drv.display_on)
        self.assertTrue(drv.line_inversion)
        self.assertFalse(drv.apoff)
        drv.transaction(bytes([CMD_DISCTL, 0x06]))  # 1/3 duty, 65 Hz
        self.assertEqual(drv.duty_coms, 3)
        self.assertEqual(drv.frame_code, 2)

    def test_apoff_apon(self):
        drv = BU97930()
        drv.transaction(bytes([CMD_APOFF]))
        self.assertTrue(drv.apoff)
        drv.transaction(bytes([CMD_APON]))
        self.assertFalse(drv.apoff)

    def test_ram_write_adsets_then_writes_packed_nibbles(self):
        drv = BU97930()
        drv.transaction(bytes([CMD_ADSET, 0x00]))
        payload = bytes([0x12, 0x34, 0x56])
        drv.transaction(bytes([CMD_RAMWR]) + payload)
        self.assertEqual(drv.ram[:6], [1, 2, 3, 4, 5, 6])

    def test_ram_write_in_single_transaction(self):
        drv = BU97930()
        drv.transaction(bytes([CMD_ADSET, 0x00, CMD_RAMWR, 0xAB, 0xCD]))
        self.assertEqual(drv.ram[:4], [0xA, 0xB, 0xC, 0xD])

    def test_glass_wiring_roundtrip(self):
        drv = BU97930(glass_com2_on_com0=True)
        glass = [[False] * 24 for _ in range(3)]
        glass[0][0] = True   # glass COM0 SEG0
        glass[1][5] = True   # glass COM1 SEG5
        glass[2][17] = True  # glass COM2 SEG17
        drv.set_glass(glass)
        self.assertEqual(drv.glass(), glass)
        # SEG0 -> driver output 23, SEG5 -> 18, SEG17 -> 1
        self.assertEqual(drv.ram[23] & 0b0100, 0b0100)
        self.assertEqual(drv.ram[18] & 0b0010, 0b0010)
        self.assertEqual(drv.ram[1] & 0b1000, 0b1000)

    def test_v1_seg18_is_unreachable(self):
        drv = BU97930()
        glass = [[False] * 24 for _ in range(3)]
        glass[0][18] = True
        drv.set_glass(glass)
        self.assertFalse(any(any(row) for row in drv.glass()))

    def test_character_table_reaches_real_glass_coordinates(self):
        positions = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
        for pos in positions:
            for com, seg in position_segments(pos):
                self.assertLessEqual(com, 3)  # 3 means no such glass segment
                self.assertLess(seg, 24)

    def test_render_text_fixture(self):
        glass = render_text_to_glass("12:34:5678"[:10])
        self.assertEqual(len(glass), 3)
        self.assertTrue(any(any(row) for row in glass))

    def test_indicator_coordinates(self):
        self.assertEqual(INDICATORS["colon"], (1, 16))
        self.assertEqual(INDICATORS["bell"], (0, 16))


if __name__ == "__main__":
    unittest.main()
