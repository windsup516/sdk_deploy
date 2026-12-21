"""Check record identity, arithmetic and independent evidence of changed gains."""
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from series import HERE, NAMES, checked_sources, extract, read_attempt, summarize


class SeriesTest(unittest.TestCase):
    def setUp(self):
        self.records = checked_sources(HERE, [])

    def test_documented_table_matches_evidence(self):
        self.assertIn(summarize(self.records), (HERE / "README.md").read_text(encoding="utf-8"))

    def test_reject_repeated_or_missing_attempts(self):
        with self.assertRaises(ValueError):
            summarize(self.records[:-1])
        with self.assertRaises(ValueError):
            summarize([self.records[0], self.records[1], self.records[0]])

    def test_starts_from_unrounded_seconds(self):
        a, b = read_attempt(self.records[0])
        self.assertNotEqual(f"{a['edit'][2]:.3f}", f"{Decimal('103.4')/Decimal('36.164'):.3f}")
        self.assertEqual(f"{a['edit'][2]:.3f}", "2.858")
        self.assertEqual(f"{b['full'][2]:.3f}", "18.673")

    def test_toolchain_and_functional_checks(self):
        for old, new in (("arm64 [ros@", "amd64 [ros@"), ("ROS jazzy", "ROS humble"),
                         ("RobotStatus.cdr", "Other.cdr"), ("81.0/2.25", "80.0/2.0"), ("Elapsed full ", "Missing full "),
                         ("960 fields compared", "959 fields compared")):
            for i, text in enumerate(self.records):
                with self.subTest(source=i+1, altered=old):
                    self.assertIn(old, text)
                    with self.assertRaises(ValueError):
                        read_attempt(text.replace(old, new, 1))

    def test_excerpts_and_input_order(self):
        files = [HERE / name for name in NAMES]
        self.assertEqual(checked_sources(HERE, files), self.records)
        with self.assertRaises(ValueError):
            checked_sources(HERE, files[::-1])
        self.assertEqual(extract("Non-measurement line\n" + self.records[0]), self.records[0])

    def test_checksum(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            for f in NAMES + ["measurements.sha256"]:
                (path / f).write_bytes((HERE / f).read_bytes())
            self.assertEqual(checked_sources(path, []), self.records)
            (path / NAMES[1]).write_bytes(b"missing\n")
            with self.assertRaises(ValueError):
                checked_sources(path, [])


if __name__ == "__main__":
    unittest.main()
