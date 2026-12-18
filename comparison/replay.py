# SPDX-License-Identifier: Apache-2.0
"""Paired verification. No EEG, network access or third-party dependencies."""
import csv
import gzip
import hashlib
import math
import random
import statistics
from collections import Counter, defaultdict
from itertools import combinations

from study import COHORTS, HEADER, LABELS, LOG, ROOT, SHA256, TIMES, as_csv, itr
from . import fbdw
from .figure import comparison_figure, ordered_figure

BASE = ROOT / "comparison"
DST_HASH = "3da6fc400ab8c65c40f797280130b76e09f08bbda096afccda07cc8eb3e676e4"
FOLD_HASH = "49f3b6dde96ee8797e7eb68ea19012b3f34897b98bd8cc6d8e6ca556de0537e0"
RESAMPLES = 30_000


def verify_file(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Incorrect SHA-256 for {path.name}")


def folds():
    path = BASE / "folds.csv"
    verify_file(path, FOLD_HASH)
    with path.open(encoding="ascii", newline="") as f:
        rows = list(csv.DictReader(f))
    groups = {(r["dataset"], r["participant"]): int(r["fold"]) for r in rows}
    expected = {(ds, f"{prefix}{i:03d}") for ds, (prefix, n, _) in COHORTS.items()
                for i in range(1, n + 1)}
    if set(groups) != expected or len(rows) != len(expected):
        raise ValueError("Incomplete or duplicated fold assignment")
    for ds, (_, n, _) in COHORTS.items():
        counts = Counter(g for (d, _), g in groups.items() if d == ds)
        if counts != {i: n // 5 for i in range(5)}:
            raise ValueError("Invalid fold size")
    return groups


def decisions(path, digest, baseline=False):
    verify_file(path, digest)
    with gzip.open(path, "rt", encoding="ascii", newline="") as stream:
        rows = csv.reader(stream)
        if next(rows, None) != HEADER:
            raise ValueError("Invalid CSV header")
        for row in rows:
            if len(row) != len(HEADER):
                raise ValueError(f"Malformed row in {path.name}")
            if not baseline or row[3].count("+") == 1:
                yield row


def take(rows, key):
    row = next(rows, None)
    if not row or row[:-1] != key or row[-1] not in LABELS:
        raise ValueError(f"Missing, invalid or out-of-order prediction at {key}")
    return row[-1] == key[-1]


def paired_counts(ours, dst, ds, pid, ch, blocks):
    # Array index = 2 * reference_correct + dstcnet_correct.
    counts = [0, 0, 0, 0]
    for i, j in combinations(range(1, blocks + 1), 2):
        for q in range(1, blocks + 1):
            if q in (i, j):
                continue
            prefix = [ds, pid, str(ch), f"{i}+{j}", str(q)]
            for target in LABELS:
                key = prefix + [target]
                a = take(ours, key) if ch != 11 else False
                b = take(dst, key)
                counts[2 * a + b] += 1
    return counts


def load():
    ours = decisions(LOG, SHA256, baseline=True)
    dst = decisions(BASE / "dstcnet.csv.gz", DST_HASH)
    fold_ids = folds()
    people, trials = [], []
    for ds, (letter, size, blocks) in COHORTS.items():
        for i in range(1, size + 1):
            pid = f"{letter}{i:03d}"
            for ch in (3, 9, 11):
                key = dict(dataset=ds, participant=pid, fold=fold_ids[ds, pid], channels=ch)
                counts = paired_counts(ours, dst, ds, pid, ch, blocks)
                neither, only_b, only_a, both = counts
                n = sum(counts)
                hits = {"DSTCNet": only_b + both}
                if ch != 11:
                    hits["ours"] = only_a + both
                    trials.append(dict(**key, both_correct=both, only_ours=only_a,
                                       only_dst=only_b, both_wrong=neither))
                for model, right in hits.items():
                    p = right / n
                    rates = {f"itr_{t}ms": itr(p, t) for t in TIMES}
                    people.append(dict(**key, model=model, correct=right, decisions=n,
                                       accuracy_pct=100 * p, **rates))
    if next(ours, None) is not None or next(dst, None) is not None:
        raise ValueError("Trailing decisions after the final participant")
    return people, trials


def summarize(ds, ch, model, rows):
    ps = [r["correct"] / r["decisions"] for r in rows]
    avg = statistics.mean(ps)
    out = dict(dataset=ds, channels=ch, model=model, people=len(rows),
               decisions=sum(r["decisions"] for r in rows),
               accuracy_pct=100 * avg, sd_accuracy_pct=100 * statistics.stdev(ps))
    for t in TIMES:
        rates = [r[f"itr_{t}ms"] for r in rows]
        out[f"mean_itr_{t}ms"] = statistics.mean(rates)
        out[f"sd_itr_{t}ms"] = statistics.stdev(rates)
        out[f"itr_from_mean_acc_{t}ms"] = itr(avg, t)
    return out


def percentile(values, q):
    # Linear interpolation, as for NumPy's default quantile.
    pos = (len(values) - 1) * q
    i, j = math.floor(pos), math.ceil(pos)
    return values[i] + (values[j] - values[i]) * (pos - i)


def paired_bootstrap(diffs, seed, repeats=RESAMPLES):
    # A single set of participant draws for accuracy and ITR. The other
    # two ITR intervals follow by scaling the 1 s interval by 1000/T_ms.
    rng = random.Random(seed)
    n = len(diffs)
    acc, rate = [], []
    for _ in range(repeats):
        a, b = zip(*rng.choices(diffs, k=n))
        acc.append(math.fsum(a) / n)
        rate.append(math.fsum(b) / n)
    acc.sort()
    rate.sort()
    return [(percentile(v, 0.025), percentile(v, 0.975)) for v in (acc, rate)]


def sign_test(wins, losses):
    n = wins + losses
    tail = sum(math.comb(n, k) for k in range(min(wins, losses) + 1))
    return min(1.0, 2 * tail / 2**n)


def holm(ps):
    adjusted = [0.0] * len(ps)
    last = 0.0
    for rank, index in enumerate(sorted(range(len(ps)), key=ps.__getitem__)):
        last = max(last, min(1.0, ps[index] * (len(ps) - rank)))
        adjusted[index] = last
    return adjusted

def pair(ds, ch, a, b, by_fold):
    if [(r["participant"], r["fold"]) for r in a] != [(r["participant"], r["fold"]) for r in b]:
        raise ValueError("Pairing mismatch")
    deltas = [(x["accuracy_pct"] - y["accuracy_pct"], x["itr_1000ms"] - y["itr_1000ms"])
              for x, y in zip(a, b)]
    for g in sorted({r['fold'] for r in a}):
        subset = [d for r, d in zip(a, deltas) if r["fold"] == g]
        acc, rate = zip(*subset)
        by_fold.append(dict(dataset=ds, channels=ch, fold=g, people=len(subset),
                            acc_diff_pp=statistics.mean(acc), itr1000_diff=statistics.mean(rate)))
    n = len(deltas)
    seed = 20261217 + n + ch
    (alo, ahi), (ilo, ihi) = paired_bootstrap(deltas, seed)
    wins = sum(d > 0 for d, _ in deltas)
    losses = sum(d < 0 for d, _ in deltas)
    result = dict(dataset=ds, channels=ch, people=n, ours_win=wins, tie=n - wins - losses,
                  dst_win=losses, accuracy_delta_pp=statistics.mean(d for d, _ in deltas),
                  accuracy_lo=alo, accuracy_hi=ahi)
    rate_delta = statistics.mean(d for _, d in deltas)
    for t in TIMES:
        for label, value in [("delta", rate_delta), ("lo", ilo), ("hi", ihi)]:
            result[f"itr{t}_{label}"] = value * 1000 / t
    result.update(bootstrap_draws=RESAMPLES, seed=seed)
    return result


def external_checks(groups, ordered):
    """Two pre-specified tests in the external cohort and descriptive forward scores."""
    tests, summary, changes = [], [], []
    for ch in (3, 9):
        a, b = (groups["fbdw", ch, m] for m in ("ours", "DSTCNet"))
        diffs = [x["correct"] - y["correct"] for x, y in zip(a, b)]
        tests.append(dict(dataset="fbdw", channels=ch, people=len(diffs),
                          assignments=2**len(diffs), exact_p=fbdw.sign_flip(diffs)))
        rows = [[r for r in ordered if r["channels"] == ch and r["model"] == model]
                for model in ("ours", "DSTCNet")]
        for group in rows:
            summary.append(summarize("fbdw", ch, group[0]["model"], group))
        stats = pair("fbdw", ch, *rows, [])
        changes.append(stats)
    for test, adj in zip(tests, holm([t["exact_p"] for t in tests])):
        test["exact_p"] = format(test["exact_p"], ".12g")
        test["exact_holm"] = format(adj, ".12g")
    return dict(fbdw_sign_flip=tests, chronological=summary,
                chronological_paired=changes, chronological_participants=ordered)


def build_comparison():
    people, trials = load()
    new_people, new_trials, ordered = fbdw.load()
    extra_people, forward_ref = fbdw.load_reference()
    people.extend(new_people)
    people.extend(extra_people)
    trials.extend(new_trials)
    groups = defaultdict(list)
    for r in people:
        groups[r["dataset"], r["channels"], r["model"]].append(r)
    main, reference, pairs, by_fold, sensitivity = [], [], [], [], []
    for ds in (*COHORTS, "fbdw"):
        for ch in (3, 9):
            a, b = (groups[ds, ch, m] for m in ("ours", "DSTCNet"))
            pairs.append(pair(ds, ch, a, b, by_fold))
            for model, rows in [("ours", a), ("DSTCNet", b)]:
                main.append(summarize(ds, ch, model, rows))
                if ds == "wang":
                    other = [r for r in rows if r["fold"] != 0]
                    sensitivity.append(summarize(ds, ch, model, other))
        reference.append(summarize(ds, 11, "DSTCNet", groups[ds, 11, "DSTCNet"]))
    ps = [sign_test(p["ours_win"], p["dst_win"]) for p in pairs]
    # Preserve the two original families as well as reporting a six-contrast correction.
    local = holm(ps[:4]) + holm(ps[4:])
    for p, raw, adj, within in zip(pairs, ps, holm(ps), local):
        p["sign_test_two_sided"] = f"{raw:.12g}"
        p["sign_holm_six"] = f"{adj:.12g}"
        p["sign_holm"] = f"{within:.12g}"
    tables = dict(summary=main, reference_11=reference, participants=people,
                  paired=pairs, by_fold=by_fold, paired_trials=trials,
                  wang_excluding_fold0=sensitivity,
                  chronological_11=[summarize("fbdw", 11, "DSTCNet", forward_ref)],
                  chronological_11_participants=forward_ref,
                  **external_checks(groups, ordered))
    files = {f"comparison/results/{name}.csv": as_csv(rows) for name, rows in tables.items()}
    files["figures/dstcnet.svg"] = comparison_figure(main, pairs)
    files["figures/fbdw_ordered.svg"] = ordered_figure(ordered)
    matches = sum(r["decisions"] for r in main if r["model"] == "ours")
    extra = sum(r["decisions"] for r in reference)
    print(f"DSTCNet | {matches:,} paired decisions | {extra:,} 11-channel reference decisions")
    for r in reference:
        print(f"{r['dataset']:5s} 11 ch reference | accuracy {r['accuracy_pct']:.2f}%"
              f" | mean ITR {r['mean_itr_1000ms']:.2f} bits/min (1 s)")
    for p in pairs:
        print(f"{p['dataset']:5s} {p['channels']} ch | accuracy difference "
              f"{p['accuracy_delta_pp']:+.2f} pp [{p['accuracy_lo']:.2f}, {p['accuracy_hi']:.2f}]"
              f" | ITR difference {p['itr1000_delta']:+.2f} bits/min (1 s)")
    print("FBCCA-DW | blocks 1+2 to 3+4 | subset of main analysis")
    for r in tables["chronological"]:
        print(f"{r['channels']} ch | {r['model']:7s} | {r['accuracy_pct']:.2f}%")
    return files
