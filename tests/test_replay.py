# SPDX-License-Identifier: Apache-2.0
import math
import tempfile
import unittest
from pathlib import Path

from reproduce import check_csv, interval, sign_test
from study import ROOT, bits_per_selection, count_split, itr, read_scores, splits, verify_inputs


class ArchiveTests(unittest.TestCase):
    def test_period(self):
        self.assertEqual(bits_per_selection(0), 0)
        self.assertEqual(bits_per_selection(.025), 0)
        self.assertAlmostEqual(itr(1, 500), 120 * math.log2(40))
        self.assertAlmostEqual(itr(.75, 1050) * 1.05, itr(.75, 1000))
        for invalid in [-.2, 1.01, float("nan")]:
            self.assertRaises(ValueError, bits_per_selection, invalid)
        self.assertRaises(ValueError, itr, .5, 0)

    def test_blocks(self):
        for n in [4, 6]:
            records = list(splits("two", n))
            self.assertEqual(len(records), math.comb(n, 2) * (n - 2))
            for (support, q), tags in records:
                self.assertNotIn(q, support.split("+"))
                self.assertEqual(support == "1+2", "two_firstpair" in tags)
        windows = list(splits("bench", 6))
        self.assertEqual(len(windows), 10)
        self.assertEqual({r[1] for r, _ in windows}, {"5", "6"})

    def test_invalid_labels_and_keys(self):
        prefix = ["wang", "W001", "11", "1+2", "3"]
        rows = [prefix + [str(t), "", str(t), "2"] for t in range(1, 41)]
        self.assertEqual(count_split(iter(rows), prefix, "two", 11), {"D11": 40, "T11": 1})
        for col, wrong in [(4, "1"), (5, "2"), (6, "3"), (7, "41"), (8, "")]:
            bad = [r[:] for r in rows]
            bad[0][col] = wrong
            self.assertRaises(ValueError, count_split, iter(bad), prefix, "two", 11)
        self.assertRaises(ValueError, count_split, iter(rows[:-1]), prefix, "two", 11)

    def test_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "data").mkdir()
            (Path(tmp) / "data/two.csv.gz").write_bytes(b"incomplete")
            self.assertRaises(ValueError, verify_inputs, Path(tmp))

    def test_pairing(self):
        self.assertEqual(sign_test(0, 0), 1.)
        self.assertEqual(sign_test(14, 0), 2 / 2**14)
        self.assertEqual(sign_test(2, 8), sign_test(8, 2))
        self.assertEqual(interval([3.] * 14), (3., 3.))

    def test_score_comparison(self):
        self.assertTrue(check_csv("x\n1.1\n", "x\n1.10\n"))
        for value in ["x\n1.2\n", "x\n\n", "y\n1.1\n", "x\n1.1\n1.1\n"]:
            self.assertFalse(check_csv("x\n1.1\n", value))

    def test_archive(self):
        records = read_scores(ROOT)
        self.assertEqual(len(records), 4004)
        self.assertEqual(records["two", "wang", "O9", "W001"][1], 2400)
        self.assertEqual(records["two_firstpair", "fbdw", "T11", "D014"][1], 80)
        self.assertEqual(records["bench_w0", "wang", "O3", "W002"][1], 80)
        self.assertEqual(records["bench_all5", "wang", "M3", "W002"][1], 400)
        self.assertFalse(any(k[2] in ("M11", "O11") for k in records))
        self.assertEqual(sum(v[0] for k, v in records.items() if k[:3] == ("two", "wang", "D11")), 57009)


if __name__ == "__main__":
    unittest.main()
