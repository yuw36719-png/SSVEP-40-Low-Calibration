# SPDX-License-Identifier: Apache-2.0
import csv
import gzip
import unittest
from collections import Counter

from comparison import fbdw, replay


class ExternalStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.full, cls.pairs, cls.ordered = fbdw.load()
        with gzip.open(fbdw.LOG, "rt", encoding="ascii", newline="") as stream:
            cls.rows = list(csv.reader(stream))

    def test_participants_and_coverage(self):
        self.assertEqual(len(self.rows), 13441)
        self.assertEqual(len(self.pairs), 28)
        self.assertEqual(len(self.full), 56)
        self.assertEqual(len(self.ordered), 56)
        identifiers = {f"D{i:03d}" for i in range(1, 15)}
        self.assertEqual({p["participant"] for p in self.full}, identifiers)
        counts = Counter((pid, ch, q, t) for ds, pid, ch, s, q, t, a, b in self.rows[1:])
        self.assertEqual(set(counts.values()), {3})
        self.assertEqual(len(counts), 4480)
        for p in self.full:
            self.assertEqual(p["participant"], f"D{p['fold'] + 1:03d}")
            self.assertEqual(p["decisions"], 480)
            self.assertIn(p["channels"], (3, 9))

    def test_chronological_is_exact_subset(self):
        subset = [row for row in self.rows[1:] if row[3] == "1+2"]
        self.assertEqual(len(subset), 2240)
        self.assertEqual({r[4] for r in subset}, {"3", "4"})
        for p in self.ordered:
            prediction = 6 if p["model"] == "ours" else 7
            matches = [r for r in subset if r[1] == p["participant"] and int(r[2]) == p["channels"]]
            self.assertEqual(len(matches), 80)
            self.assertEqual(p["correct"], sum(r[5] == r[prediction] for r in matches))
            self.assertEqual(p["decisions"], 80)

    def test_scores_and_both_rate_aggregations(self):
        for rows, expected in [(self.full, [(58.17, 136.15, 127.82), (33.29, 57.89, 52.69),
                                           (71.86, 184.46, 178.64), (38.30, 70.65, 66.05)]),
                               (self.ordered, [(56.79, 134.72, 123.07), (32.68, 57.60, 51.13),
                                               (69.46, 179.17, 169.22), (39.73, 76.14, 70.03)])]:
            actual = []
            for ch in (3, 9):
                for m in ("ours", "DSTCNet"):
                    sub = [r for r in rows if r["channels"] == ch and r["model"] == m]
                    result = replay.summarize("fbdw", ch, m, sub)
                    actual.append(tuple(round(result[k], 2) for k in
                                        ["accuracy_pct", "mean_itr_1000ms", "itr_from_mean_acc_1000ms"]))
            self.assertEqual(actual, expected)

    def test_reject_overlap_swapped_subject_bad_predictions_and_trailing_rows(self):
        head, first = self.rows[:2]
        for column, invalid in [(1, "D002"), (4, "2"), (6, "41"), (7, "0")]:
            row = first.copy()
            row[column] = invalid
            with self.assertRaises(ValueError):
                fbdw.read(iter([head, row]))
        for malformed in (self.rows[:-1], self.rows + [first], [head, first, first]):
            with self.assertRaises(ValueError):
                fbdw.read(iter(malformed))

    def test_exact_flip(self):
        self.assertEqual(fbdw.sign_flip([1]*14), 2/16384)
        self.assertEqual(fbdw.sign_flip([0]*14), 1)
        self.assertEqual(fbdw.sign_flip([1, -1]*7), 1)
        with self.assertRaises(ValueError):
            fbdw.sign_flip([1]*13)


class ElevenReference(unittest.TestCase):
    def test_reference_only_and_order(self):
        records, early = fbdw.load_reference()
        self.assertEqual(len(records), 14)
        self.assertEqual(len(early), 14)
        self.assertEqual(sum(r["decisions"] for r in records), 6720)
        self.assertEqual(sum(r["decisions"] for r in early), 1120)
        with gzip.open(fbdw.LOG_11, "rt", encoding="ascii", newline="") as f:
            rows = list(csv.DictReader(f))
        for r in records + early:
            self.assertEqual((r["model"], r["channels"]), ("DSTCNet", 11))
            selected = [x for x in rows if x["participant"] == r["participant"]
                        and (r["decisions"] == 480 or x["calibration_blocks"] == "1+2")]
            self.assertEqual(len(selected), r["decisions"])
            self.assertEqual(sum(x["target"] == x["prediction"] for x in selected), r["correct"])

    def test_keys_match_both_montages(self):
        def keys(path, ch):
            with gzip.open(path, "rt", encoding="ascii", newline="") as f:
                return [(r["participant"], r["calibration_blocks"], r["query_block"], r["target"])
                        for r in csv.DictReader(f) if r["channels"] == str(ch)]
        ref = keys(fbdw.LOG_11, 11)
        self.assertEqual(len(set(ref)), 6720)
        for ch in (3, 9):
            self.assertEqual(ref, keys(fbdw.LOG, ch))

    def test_no_duplicates_or_overlap(self):
        with gzip.open(fbdw.LOG_11, "rt", encoding="ascii", newline="") as f:
            rows = list(csv.reader(f))
        for invalid in (rows[:2] + rows[1:], rows[:-1], rows + rows[1:2]):
            with self.assertRaises(ValueError):
                fbdw.reference_rows(iter(invalid))
        rows[1][4] = "1"
        with self.assertRaises(ValueError):
            fbdw.reference_rows(iter(rows))
