# SPDX-License-Identifier: Apache-2.0
"""Protocol, arithmetic and archival regression checks."""
import math
import unittest

import reproduce as r


class ProtocolTests(unittest.TestCase):
    def test_endpoints(self):
        self.assertEqual(r.itr(1 / 40, 1000), 0)
        self.assertAlmostEqual(r.itr(1, 1000), 60 * math.log2(40))
        self.assertAlmostEqual(r.itr(0.8, 1050) * 1.05, r.itr(0.8, 1000))
        self.assertAlmostEqual(r.itr(0.8, 500), 2 * r.itr(0.8, 1000))
        with self.assertRaises(ValueError):
            r.bits_per_selection(1.1)

    def test_reject_overlap_or_bad_label(self):
        for query, pred in [("1", "17"), ("3", "41"), ("3", "0")]:
            rows = iter([["beta", "B001", "3", "1+2", query, "1", pred]])
            with self.assertRaisesRegex(ValueError, "target 1$"):
                r.count_person(rows, "beta", "B001", 3, 2, 4)

    def test_perfect_toy_split(self):
        rows = (["demo", "A", "3", cal, query, t, t]
                for cal, query in (("1", "2"), ("2", "1")) for t in r.LABELS)
        self.assertEqual(r.count_person(rows, "demo", "A", 3, 1, 2), (80, 80))


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.people = r.read_decisions(r.LOG)
        cls.summary = r.summarize(cls.people)

    def test_denominators(self):
        self.assertEqual(len(self.people), 630)
        self.assertEqual(len(self.summary), 12)
        self.assertEqual(sum(p["decisions"] for p in self.people), 576800)
        for p in self.people:
            sizes = (1200, 2400, 2400) if p["dataset"] == "wang" else (480, 480, 160)
            self.assertEqual(p["decisions"], sizes[p["blocks"] - 1])

    def test_two_block_reference(self):
        refs = {("wang", 3): (73.71, 385.28, 192.64, 183.47, 186.10),
                ("wang", 9): (88.16, 512.23, 256.12, 243.92, 250.28),
                ("beta", 3): (65.31, 322.88, 161.44, 153.75, 153.44),
                ("beta", 9): (78.29, 423.51, 211.76, 201.67, 205.17)}
        for g in self.summary:
            if g["blocks"] == 2:
                columns = ["accuracy_pct", "mean_itr_500ms", "mean_itr_1000ms",
                           "mean_itr_1050ms", "itr_from_mean_acc_1000ms"]
                got = tuple(round(g[field], 2) for field in columns)
                self.assertEqual(got, refs.pop((g["dataset"], g["channels"])))
        self.assertFalse(refs)

    def test_pairs(self):
        pairs = r.paired_changes(self.people)
        self.assertEqual(len(pairs), 8)
        for g in pairs:
            self.assertEqual(g["improved"] + g["tied"] + g["declined"], g["people"])


if __name__ == "__main__":
    unittest.main()
