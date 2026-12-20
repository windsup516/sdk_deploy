"""Test in-memory changes. No tracked file or branch is mutated."""
import unittest

from inventory import compare, SDK, SECTIONS


class TestInventory(unittest.TestCase):
    def setUp(self):
        self.old = {prefix + "sample": ("100644", str(i)) for i, prefix in enumerate(SECTIONS.values())}
        self.old[SDK + "main.cpp"] = ("100644", "a")
        self.old[SDK + "CMakeLists.txt"] = ("100644", "b")

    def test_list_build_change_and_addition(self):
        now = dict(self.old)
        now[SDK + "CMakeLists.txt"] = ("100644", "new")
        now[SDK + "cmake/rule.cmake"] = ("100644", "new_rule")
        out = compare(self.old, now)
        self.assertEqual(out["changed"], [SDK + "CMakeLists.txt"])
        self.assertEqual(out["added"], [SDK + "cmake/rule.cmake"])
        self.assertEqual(out["missing"], [])
        self.assertEqual(out["unchanged"], len(self.old) - 1)

    def test_loss_of_original(self):
        for file in self.old:
            with self.subTest(file=file):
                now = dict(self.old)
                del now[file]
                with self.assertRaises(ValueError):
                    compare(self.old, now)

    def test_section_mode_content_and_extra(self):
        for prefix in SECTIONS.values():
            f = prefix + "sample"
            for change in [{f: ("100755", self.old[f][1])}, {f: ("100644", "new")}, {f + "2": self.old[f]}]:
                with self.subTest(change=change):
                    now = dict(self.old)
                    now.update(change)
                    with self.assertRaises(ValueError):
                        compare(self.old, now)

    def test_empty_section_in_reference(self):
        for prefix in SECTIONS.values():
            with self.subTest(section=prefix):
                now = dict(self.old)
                del now[prefix + "sample"]
                with self.assertRaises(ValueError):
                    compare(now, now)


if __name__ == "__main__":
    unittest.main()
