# SPDX-License-Identifier: Apache-2.0
import math
import unittest

from comparison import replay as r


class PairingTests(unittest.TestCase):
    def test_counts_and_strict_trial_identity(self):
        def rows(prediction):
            return iter([["toy", "P", "3", tag, q, t, prediction(t)]
                         for tag, q in [("1+2", "3"), ("1+3", "2"), ("2+3", "1")]
                         for t in r.LABELS])

        correct = rows(lambda t: t)
        first = rows(lambda t: "1")
        self.assertEqual(r.paired_counts(correct, first, "toy", "P", 3, 3), [0, 0, 117, 3])
        bad = [["toy", "P", "3", "1+2", "2", "1", "1"]]
        with self.assertRaises(ValueError):
            r.paired_counts(rows(str), iter(bad), "toy", "P", 3, 3)
        with self.assertRaises(ValueError):
            r.paired_counts(rows(str), iter([]), "toy", "P", 3, 3)

    def test_repeated_trial(self):
        key = ["wang", "W001", "3", "1+2", "3", "1"]
        stream = iter([key + ["1"], key + ["1"]])
        self.assertTrue(r.take(stream, key))
        with self.assertRaises(ValueError):
            r.take(stream, key[:-1] + ["2"])

    def test_bootstrap_scaling_and_sign(self):
        ci = r.paired_bootstrap([(1, 2), (3, 6), (-2, -4)], seed=10, repeats=200)
        self.assertEqual(ci[1], tuple(2 * x for x in ci[0]))
        self.assertAlmostEqual(r.percentile([1, 3], 0.25), 1.5)
        self.assertEqual(r.sign_test(0, 0), 1)
        self.assertAlmostEqual(r.sign_test(35, 0), 2**-34)
        self.assertEqual(r.holm([0.02, 0.01, 0.9]), [0.04, 0.03, 0.9])


class ComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.people, cls.trials = r.load()

    def test_design_and_reference(self):
        self.assertEqual(len(self.people), 525)
        self.assertEqual(len(self.trials), 210)
        self.assertTrue(all(x["channels"] in (3, 9) for x in self.trials))
        self.assertEqual(sum(x["decisions"] for x in self.people
                             if x["model"] == "DSTCNet"), 352800)
        reference = [x for x in self.people if x["channels"] == 11]
        self.assertEqual(len(reference), 105)
        self.assertEqual(sum(x["decisions"] for x in reference), 117600)
        self.assertTrue(all(x["model"] == "DSTCNet" for x in reference))

    def test_joint_counts(self):
        index = {(x["participant"], x["channels"], x["model"]): x for x in self.people}
        self.assertEqual(len(index), 525)
        for t in self.trials:
            key = t["participant"], t["channels"]
            a, b = index[key + ("ours",)], index[key + ("DSTCNet",)]
            self.assertEqual(a["fold"], b["fold"])
            self.assertEqual(a["correct"], t["both_correct"] + t["only_ours"])
            self.assertEqual(b["correct"], t["both_correct"] + t["only_dst"])
            n = sum(t[k] for k in ("only_ours", "only_dst", "both_correct", "both_wrong"))
            self.assertEqual(n, a["decisions"])
            self.assertEqual(n, b["decisions"])

    def test_dstcnet_summary(self):
        expected = {("wang", 3): (52.17, 114.65), ("wang", 9): (67.15, 166.44),
                    ("beta", 3): (44.71, 91.02), ("beta", 9): (56.71, 129.51),
                    ("wang", 11): (67.87, 168.93), ("beta", 11): (57.42, 131.82)}
        for (ds, ch), pair in expected.items():
            rows = [p for p in self.people if p["dataset"] == ds and p["channels"] == ch
                    and p["model"] == "DSTCNet"]
            g = r.summarize(ds, ch, "DSTCNet", rows)
            self.assertEqual((round(g["accuracy_pct"], 2), round(g["mean_itr_1000ms"], 2)), pair)
            self.assertTrue(math.isclose(g["mean_itr_500ms"], g["mean_itr_1050ms"] * 2.1))


if __name__ == "__main__":
    unittest.main()
