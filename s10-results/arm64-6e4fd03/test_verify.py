import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from verify import verify


class Evidence(unittest.TestCase):
    text = Path(__file__).with_name("measurements.txt").read_text(encoding="utf-8")

    def test_record(self):
        with redirect_stdout(io.StringIO()):
            verify(self.text)

    def test_mismatches(self):
        changes = [
            ("Elapsed full 55.54", "Elapsed full 51.54"),
            ("ratio 18.673%", "ratio 17.673%"),
            ("Workspace order: trial base", "Workspace order: base trial"),
            ("80, 80, 80, 0. -> 81", "80, 80, 80, 0. -> 80"),
            ("PASS installed edit: 960 fields compared, peak error 0", "unexpected output"),
            ("split PASS gamepad", "standalone PASS gamepad"),
            ("PASS app-only edit", "PASS app-only full"),
            ("PASS: 1274 inference ticks", "incomplete"),
            ("  full.trace", "  edit.trace"),
            ("907 in 11 libraries", "906 in 11 libraries"),
            ("read /work/base.cdr: 29", "read /work/base.cdr: 28"),
            ("-DBUILD_PLATFORM=arm", "-DBUILD_PLATFORM=x86"),
        ]
        for original, replacement in changes:
            with self.subTest(original=original), redirect_stdout(io.StringIO()):
                self.assertIn(original, self.text)
                with self.assertRaises(ValueError):
                    verify(self.text.replace(original, replacement, 1))


if __name__ == "__main__":
    unittest.main()
