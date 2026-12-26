import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("make_flash", ROOT / "scripts" / "make_flash.py")
make_flash = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(make_flash)


def ihex_record(kind, addr, data):
    count = len(data)
    body = bytes([count, (addr >> 8) & 0xff, addr & 0xff, kind]) + bytes(data)
    checksum = (-sum(body)) & 0xff
    return ":" + (body + bytes([checksum])).hex().upper()


class FlashLayoutTests(unittest.TestCase):
    def test_flash_image_and_bootstrap_blobs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            fw = tmp / "fw"
            fw.mkdir()
            # tiny synthetic MCUboot: 4 bytes at 0x0 + 4 bytes at 0x1000
            (fw / "boot.hex").write_text(
                ihex_record(0, 0, [0xAA, 0xBB, 0xCC, 0xDD]) + "\n"
                + ihex_record(0, 0x1000, [1, 2, 3, 4]) + "\n"
                + ":00000001FF\n"
            )
            (fw / "cb91ai-slot0.bin").write_bytes(b"slot0" * 100)
            (fw / "cb91ai-slot1.bin").write_bytes(b"slot1" * 100)
            args = type("Args", (), {
                "firmware_dir": fw,
                "out_dir": tmp / "out",
                "mcuboot_hex": fw / "boot.hex",
            })()
            meta = make_flash.build(args)
            flash = (tmp / "out" / "full-flash.bin").read_bytes()
            self.assertEqual(len(flash), 0x100000)
            self.assertEqual(flash[:4], bytes([0xAA, 0xBB, 0xCC, 0xDD]))
            self.assertEqual(flash[0x1000:0x1004], bytes([1, 2, 3, 4]))
            self.assertEqual(flash[0xC000:0xC005], b"slot0")
            self.assertEqual(flash[0x7E000:0x7E005], b"slot1")
            self.assertEqual(meta["regions"]["slot0"][0], 0xC000)
            uicr = (tmp / "out" / "periph" / "uicr.bin").read_bytes()
            self.assertEqual(int.from_bytes(uicr[0x304:0x308], "little"), 0xFFFFFFFC)
            ficr = (tmp / "out" / "periph" / "ficr.bin").read_bytes()
            self.assertEqual(int.from_bytes(ficr[0x130:0x134], "little"), 0x41414430)


if __name__ == "__main__":
    unittest.main()
