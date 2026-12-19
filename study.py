# SPDX-License-Identifier: Apache-2.0
"""Read the public, pseudonymous archive with exact split and label checks."""
import csv
import gzip
import hashlib
import io
import itertools
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TIMES = (500, 1000, 1050)
COHORTS = {"wang": ("W", 35, 6), "beta": ("B", 70, 4), "fbdw": ("D", 14, 4)}
DIGESTS = {
    "two.csv.gz": "565b3d75ad7d86002d02860b36913b6d8f0b28f59255453082f35d5ecb5a3d74",
    "benchmark.csv.gz": "d3250acb00a6c97e7420b310bd5cf2c8d720516c69d2d8bd7508a7f5003047d9",
    "folds.csv": "49f3b6dde96ee8797e7eb68ea19012b3f34897b98bd8cc6d8e6ca556de0537e0",
    "selected.csv": "192600aa98550df14eaf8081e278140ffbd4dbdd7a9ba9a8bafded3f4cf4c2b2",
}
LABELS = tuple(str(i) for i in range(1, 41))
COMMON = "dataset participant channels calibration_blocks query_block "
HEAD = {
    "two": (COMMON + "target ours dst_original dst_tuned").split(),
    "bench": (COMMON + "window target ours ours_matched dst_original dst_tuned").split(),
}


def bits_per_selection(p):
    if not 0 <= p <= 1:
        raise ValueError("Invalid accuracy")
    if p <= 1 / 40:
        return 0.0
    if p == 1:
        return math.log2(40)
    return math.log2(40) + p * math.log2(p) + (1 - p) * math.log2((1 - p) / 39)


def itr(p, ms):
    if ms <= 0:
        raise ValueError("Invalid period")
    return bits_per_selection(p) * 60000 / ms


def as_csv(rows):
    buf = io.StringIO()
    out = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    out.writeheader()
    for row in rows:
        out.writerow({k: format(v, ".12g") if isinstance(v, float) else v for k, v in row.items()})
    return buf.getvalue()


def verify_inputs(root=ROOT):
    for name, digest in DIGESTS.items():
        if hashlib.sha256((root / "data" / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch for {name}")


def participants(ds):
    prefix, n, _ = COHORTS[ds]
    return [f"{prefix}{i:03d}" for i in range(1, n + 1)]


def metadata(root=ROOT):
    with (root / "data/folds.csv").open(encoding="ascii", newline="") as f:
        folds = list(csv.DictReader(f))
    if len(folds) != 105:
        raise ValueError("Wrong fold count")
    for ds in ("wang", "beta"):
        selected = [r for r in folds if r["dataset"] == ds]
        sizes = Counter(r["fold"] for r in selected)
        if sorted(r["participant"] for r in selected) != participants(ds) or any(
                sizes[str(t)] != len(selected) // 5 for t in range(5)):
            raise ValueError("Inconsistent source folds")
    expected = set()
    for ds in COHORTS:
        for ch in ("3", "9", "11"):
            group = participants(ds) if ds == "fbdw" else [f"fold{i}" for i in range(5)]
            expected.update(("two", ds, u, ch) for u in group)
            if ds == "wang":
                expected.update(("bench", ds, u, ch) for u in participants(ds))
    with (root / "data/selected.csv").open(encoding="ascii", newline="") as f:
        for r in csv.DictReader(f):
            key = tuple(r[k] for k in ("protocol", "dataset", "unit", "channels"))
            if key not in expected or r["mode"] not in ("all", "stem", "bn", "fc"):
                raise ValueError("Unknown or duplicate selection")
            expected.remove(key)
            if not (1 <= int(r["source_epoch"]) <= 100 and 1 <= int(r["epochs"]) <= 150
                    and 0 < float(r["lr"]) <= .003 and 0 <= float(r["decay"]) <= .05):
                raise ValueError("Invalid training settings")
    if expected:
        raise ValueError("Missing selections")


def splits(protocol, blocks):
    if protocol == "bench":
        if blocks != 6:
            raise ValueError("The script comparison uses Wang only")
        for query, offset in itertools.product((5, 6), range(5)):
            yield ["1+2+3", str(query), str(offset)], ("bench_all5", f"bench_w{offset}")
    elif protocol == "two":
        for a, b in itertools.combinations(range(1, blocks + 1), 2):
            for q in range(1, blocks + 1):
                if q not in (a, b):
                    tags = ("two", "two_firstpair") if (a, b) == (1, 2) else ("two",)
                    yield [f"{a}+{b}", str(q)], tags
    else:
        raise ValueError("Unknown protocol")


def count_split(reader, prefix, protocol, ch):
    methods = ("O", "M", "D", "T") if protocol == "bench" else ("O", "D", "T")
    correct = [0] * len(methods)
    skip = len(methods) - 2 if ch == 11 else 0
    for y in LABELS:
        row = next(reader, None)
        if not row or row[:-len(methods)] != prefix + [y]:
            raise ValueError(f"Missing, misordered or overlapping query at {prefix} target {y}")
        pred = row[-len(methods):]
        if any(pred[:skip]) or any(x not in LABELS for x in pred[skip:]):
            raise ValueError(f"Invalid label or unpaired electrode configuration at {prefix}")
        for k in range(skip, len(methods)):
            correct[k] += int(pred[k] == y)
    return {f"{methods[k]}{ch}": correct[k] for k in range(skip, len(methods))}


def read_scores(root=ROOT):
    verify_inputs(root)
    metadata(root)
    records = defaultdict(lambda: [0, 0])
    for protocol, name in (("two", "two.csv.gz"), ("bench", "benchmark.csv.gz")):
        with gzip.open(root / "data" / name, "rt", encoding="ascii", newline="") as f:
            rows = csv.reader(f)
            if next(rows, None) != HEAD[protocol]:
                raise ValueError(f"Unexpected header in {name}")
            for ds in COHORTS if protocol == "two" else ("wang",):
                for person in participants(ds):
                    for ch in (3, 9, 11):
                        for fields, tags in splits(protocol, COHORTS[ds][2]):
                            scores = count_split(rows, [ds, person, str(ch)] + fields, protocol, ch)
                            for tag in tags:
                                for model, correct in scores.items():
                                    cell = records[tag, ds, model, person]
                                    cell[0] += correct
                                    cell[1] += 40
            if next(rows, None) is not None:
                raise ValueError(f"Extra rows in {name}")
    if len(records) != 4004:
        raise ValueError("Unexpected number of participant conditions")
    return records
