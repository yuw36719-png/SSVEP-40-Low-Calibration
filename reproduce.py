# SPDX-License-Identifier: Apache-2.0
"""Rebuild tables and figures from the released predictions. Python 3.10+."""
import argparse
import csv
import io
import math
import random
import statistics
from functools import lru_cache
from operator import itemgetter

from study import ROOT, TIMES, as_csv, itr, read_scores

RESAMPLES = 30_000


def mean(values):
    return math.fsum(values) / len(values)


@lru_cache(maxsize=3)
def bootstrap_draws(n):
    # Same participant indices for both metrics, and across contrasts of the same size.
    rng = random.Random(20261218 + n)
    return [itemgetter(*(int(rng.random() * n) for _ in range(n))) for _ in range(RESAMPLES)]


def interval(values):
    samples = sorted(mean(get(values)) for get in bootstrap_draws(len(values)))

    def quantile(p):
        x = (len(samples) - 1) * p
        i = int(x)
        return samples[i] + (x - i) * (samples[i + 1] - samples[i])
    return quantile(.025), quantile(.975)


def sign_test(wins, losses):
    n = wins + losses
    return min(1., 2 * sum(math.comb(n, i) for i in range(min(wins, losses) + 1)) / 2**n)


def adjust(rows):
    for tag in ("two", "two_firstpair", "bench_w0", "bench_all5"):
        for names in (("O3-T3", "O9-T9"), ("T3-D3", "T9-D9", "T11-D11")):
            group = [r for r in rows if r["protocol"] == tag and r["contrast"] in names]
            if len(group) != len(names) * (3 if tag.startswith("two") else 1):
                raise ValueError("Incomplete Holm family")
            previous = 0
            for i, r in enumerate(sorted(group, key=itemgetter("signP"))):
                previous = min(1., max(previous, r["signP"] * (len(group) - i)))
                r["holm_family"] = previous


def compare(tag, ds, models, a, b):
    left, right = models[a], models[b]
    if left.keys() != right.keys():
        raise ValueError("Different participants")
    pairs = [(left[x], right[x]) for x in sorted(left)]
    diff = [100 * (p - q) for p, q in pairs]
    rates = [itr(p, 1000) - itr(q, 1000) for p, q in pairs]
    wins = sum(x > 0 for x in diff)
    losses = sum(x < 0 for x in diff)
    lo, hi = interval(diff)
    low, high = interval(rates)
    return dict(protocol=tag, cohort=ds, contrast=a + "-" + b, n=len(diff),
                delta_pp=mean(diff), lo_pp=lo, hi_pp=hi, wins=wins,
                ties=len(diff) - wins - losses, losses=losses,
                itr1000_delta=mean(rates), itr1000_lo=low, itr1000_hi=high,
                signP=sign_test(wins, losses), holm_family="")


def tables(records):
    scores, people, contrasts = [], [], []
    groups = {}
    for (tag, ds, model, person), (hits, total) in sorted(records.items()):
        p = hits / total
        row = dict(protocol=tag, dataset=ds, model=model, participant=person,
                   correct=hits, decisions=total, accuracy=100 * p)
        row.update({f"itr{ms}": itr(p, ms) for ms in TIMES})
        people.append(row)
        groups.setdefault((tag, ds), {}).setdefault(model, {})[person] = p
    for (tag, ds), models in groups.items():
        for model, entries in models.items():
            pp = list(entries.values())
            hits, total = map(sum, zip(*(records[tag, ds, model, s] for s in entries)))
            row = dict(protocol=tag, dataset=ds, model=model, n=len(pp), decisions=total,
                       correct=hits, accuracy=100 * mean(pp), sd=100 * statistics.stdev(pp))
            for ms in TIMES:
                row[f"itr{ms}"] = mean([itr(p, ms) for p in pp])
                row[f"frommean{ms}"] = itr(mean(pp), ms)
            scores.append(row)
        for ch in ("3", "9", "11"):
            for a, b in (("T"+ch, "D"+ch), ("O"+ch, "T"+ch), ("O"+ch, "D"+ch),
                         ("M"+ch, "T"+ch), ("O"+ch, "T11"), ("M"+ch, "T11")):
                if a in models and b in models:
                    contrasts.append(compare(tag, ds, models, a, b))
    adjust(contrasts)
    if (len(people), len(scores), len(contrasts)) != (4004, 108, 132):
        raise ValueError("Unexpected result coverage")
    return {"participants": people, "scores": scores, "contrasts": contrasts}


def check_csv(actual, expected):
    # Allow insignificant platform differences in log2 and floating point arithmetic.
    left, right = [list(csv.reader(io.StringIO(x))) for x in (actual, expected)]
    if not left or left[0] != right[0] or len(left) != len(right):
        return False
    for a, b in zip(left, right):
        if len(a) != len(b):
            return False
        for x, y in zip(a, b):
            if x != y:
                try:
                    if not math.isclose(float(x), float(y), rel_tol=2e-11, abs_tol=1e-12):
                        return False
                except ValueError:
                    return False
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="compare with distributed files (default)")
    mode.add_argument("--write", action="store_true", help="replace generated tables and plots")
    p.add_argument("--comparison-only", action="store_true", help="legacy alias, all results are comparisons")
    args = p.parse_args()
    from plots import figures
    results = tables(read_scores())
    outputs = {f"results/{key}.csv": as_csv(rows) for key, rows in results.items()}
    outputs.update(figures(results["scores"]))
    for name, expected in outputs.items():
        path = ROOT / name
        if args.write:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(expected.encode("utf-8"))
        else:
            actual = path.read_text(encoding="utf-8")
            if not (check_csv(actual, expected) if name.endswith(".csv") else actual == expected):
                raise SystemExit(f"Mismatch in {name}")
        print("WROTE" if args.write else "OK", name)
    print("4,004 participant conditions | 108 summaries | 132 paired contrasts")


if __name__ == "__main__":
    main()
