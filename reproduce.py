# SPDX-License-Identifier: Apache-2.0
"""Rebuild the archived tables and figures from the public decision log."""
import argparse
import csv
import gzip
import hashlib
import statistics
from collections import defaultdict
from itertools import combinations

from plots import make_figures

from study import (ROOT, LOG, SHA256, COHORTS, TIMES, HEADER, LABELS,
                   as_csv, bits_per_selection, itr)
from comparison.replay import build_comparison


def count_person(rows, dataset, pid, channels, k, blocks):
    """Visit every expected split, query block and target in canonical order."""
    correct = total = 0
    for support in combinations(range(1, blocks + 1), k):
        tag = "+".join(map(str, support))
        for query in range(1, blocks + 1):
            if query in support:
                continue
            prefix = [dataset, pid, str(channels), tag, str(query)]
            for target in LABELS:
                row = next(rows, None)
                if not row or len(row) != 7 or row[:-1] != prefix + [target]:
                    raise ValueError(f"Missing or out-of-order decision at {prefix}, target {target}")
                if row[-1] not in LABELS:
                    raise ValueError(f"Invalid prediction at {prefix}, target {target}")
                correct += int(row[-1] == target)
                total += 1
    return correct, total


def read_decisions(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise ValueError("The compressed prediction file fails SHA-256 verification")
    people = []
    with gzip.open(path, "rt", encoding="ascii", newline="") as f:
        rows = csv.reader(f)
        if next(rows, None) != HEADER:
            raise ValueError("Unexpected prediction header")
        for ds, (prefix, size, blocks) in COHORTS.items():
            for i in range(1, size + 1):
                pid = f"{prefix}{i:03d}"
                for ch in (3, 9):
                    for k in (1, 2, 3):
                        hit, total = count_person(rows, ds, pid, ch, k, blocks)
                        p = hit / total
                        people.append(dict(
                            dataset=ds, participant=pid, channels=ch, blocks=k,
                            calibration_trials=40 * k, correct=hit, decisions=total,
                            accuracy_pct=p * 100, bits_per_selection=bits_per_selection(p),
                            **{f"itr_{t}ms": itr(p, t) for t in TIMES}))
        if next(rows, None) is not None:
            raise ValueError("Unexpected extra decisions")
    return people


def summarize(people):
    groups = defaultdict(list)
    for r in people:
        groups[r["dataset"], r["channels"], r["blocks"]].append(r)
    summary = []
    for (ds, ch, k), group in groups.items():
        ps = [r["correct"] / r["decisions"] for r in group]
        p = statistics.mean(ps)
        row = dict(dataset=ds, channels=ch, blocks=k, calibration_trials=k * 40,
                   people=len(group), decisions=sum(r["decisions"] for r in group),
                   accuracy_pct=100 * p, sd_accuracy_pct=100 * statistics.stdev(ps))
        for t in TIMES:
            rates = [r[f"itr_{t}ms"] for r in group]
            row[f"mean_itr_{t}ms"] = statistics.mean(rates)
            row[f"sd_itr_{t}ms"] = statistics.stdev(rates)
            row[f"itr_from_mean_acc_{t}ms"] = itr(p, t)
        summary.append(row)
    return summary


def paired_changes(people):
    by_id = {(r["dataset"], r["channels"], r["blocks"], r["participant"]): r
             for r in people}
    changes = []
    for ds, (prefix, size, _) in COHORTS.items():
        for ch in (3, 9):
            for k in (1, 2):
                differences = []
                for i in range(1, size + 1):
                    pid = f"{prefix}{i:03d}"
                    a = by_id[ds, ch, k, pid]
                    b = by_id[ds, ch, k + 1, pid]
                    differences.append([b[col] - a[col] for col in
                                        ["accuracy_pct", "itr_500ms", "itr_1000ms", "itr_1050ms"]])
                accuracy, *rates = zip(*differences)
                changes.append(dict(
                    dataset=ds, channels=ch, from_blocks=k, to_blocks=k + 1,
                    people=size, accuracy_change_pp=statistics.mean(accuracy),
                    improved=sum(d > 0 for d in accuracy), tied=sum(d == 0 for d in accuracy),
                    declined=sum(d < 0 for d in accuracy),
                    **{f"change_itr_{t}ms": statistics.mean(v) for t, v in zip(TIMES, rates)}))
    return changes

def build():
    people = read_decisions(LOG)
    summary = summarize(people)
    files = {
        "results/participants.csv": as_csv(people),
        "results/summary.csv": as_csv(summary),
        "results/two_blocks.csv": as_csv([r for r in summary if r["blocks"] == 2]),
        "results/paired_changes.csv": as_csv(paired_changes(people)),
        **make_figures(summary),
    }
    print(f"{sum(r['decisions'] for r in people):,} decisions | {len(people)} participant "
          f"conditions | {len(summary)} cohort conditions")
    print("Two calibration blocks. Mean participant ITR (bits/min)")
    print("dataset  channels  accuracy   500 ms   1000 ms   1050 ms")
    for row in summary:
        if row["blocks"] == 2:
            print(f"{row['dataset']:8s}   {row['channels']:5d}   {row['accuracy_pct']:6.2f}%"
                  + "".join(f"{row[f'mean_itr_{t}ms']:10.2f}" for t in TIMES))
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Regenerate the published CSVs and SVGs")
    mode.add_argument("--check", action="store_true", help="Verify the published outputs (default)")
    parser.add_argument("--comparison-only", action="store_true",
                        help="Rebuild only the two-block DSTCNet comparison")
    args = parser.parse_args()
    files = {} if args.comparison_only else build()
    files.update(build_comparison())
    for name, content in files.items():
        path = ROOT / name
        if args.write:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(content.encode("utf-8"))
        elif not path.is_file() or path.read_text(encoding="utf-8") != content:
            raise SystemExit(f"Mismatch: {name}")
    print("Wrote all tables and figures." if args.write else "All tables and figures match.")


if __name__ == "__main__":
    main()
