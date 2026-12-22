"""Local tests for the S10 original-DDS timing summary."""
from pathlib import Path
import sys
import tempfile
import unittest

from audit_native import COMMIT, IMAGE, extract, summarize

INPUT = Path(__file__).with_name('selected.txt')


class Study(unittest.TestCase):
    def setUp(self):
        self.rows = extract(INPUT)

    def test_measured(self):
        report = summarize(self.rows)
        self.assertEqual(len(report['timings']), 2)
        for pair in report['timings']:
            self.assertFalse(pair['full_goal'])
            self.assertTrue(pair['edit_goal'])
            self.assertLess(pair['full_margin_s'], -19.0)
            self.assertGreater(pair['edit_margin_s'], 2.4)

    def test_invalid_rows(self):
        text = '\n'.join(self.rows)
        for original, replacement in (
            ('Elapsed full', 'Elapsed edit'), ('Elapsed edit', 'Missing'),
            ('=== trial', '=== base'), ('ratio ', 'margin '),
            ('Identical source', 'Unconfirmed'), ('peak error 0', 'peak error 1'),
            ('peak error 0', 'peak error 0.001'), ('81.0/2.25', '80.0/2.25'),
            ('typed DDS', 'without DDS'), ('Installed files: 578', 'Installed files: 5780'),
            ('s10_interface.hpp', 'other_interface.hpp'), ('56.915 ->', '56.916 ->'),
            ('54.141%', '54.460%'), ('56.915477012', 'NaN'), ('31.12738420400001', '0'),
            ('PASS app-only edit', 'missing'),
        ):
            with self.subTest(change=(original, replacement)):
                self.assertIn(original, text)
                with self.assertRaises(ValueError):
                    summarize(text.replace(original, replacement, 1).splitlines())

    def test_missing_and_duplicated(self):
        for i in range(len(self.rows)):
            with self.subTest(row=i):
                for copies in (0, 2):
                    with self.assertRaises(ValueError):
                        summarize(self.rows[:i] + [self.rows[i]] * copies + self.rows[i+1:])

    def test_full_log_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / 'test.log'
            for checkout, image in ((COMMIT, IMAGE), ('wrong', IMAGE), (COMMIT, 'wrong')):
                lines = [checkout, image, *self.rows]
                f.write_text(''.join(f'job\tstep\t2026-12-22T10:00:00Z {s}\n' for s in lines))
                if checkout == COMMIT and image == IMAGE:
                    self.assertEqual(extract(f), self.rows)
                else:
                    with self.assertRaises(ValueError):
                        extract(f)


if __name__ == '__main__':
    if len(sys.argv) > 1 and not sys.argv[1].startswith('-'):
        INPUT = Path(sys.argv.pop(1))
    unittest.main()
