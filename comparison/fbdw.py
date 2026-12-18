# SPDX-License-Identifier: Apache-2.0
"""Validate FBCCA-DW pairs, including the ordered subset, from one public log."""
import csv
import gzip
import hashlib
from itertools import combinations, product

from study import LABELS, ROOT, TIMES, itr

LOG = ROOT / "comparison" / "fbdw.csv.gz"
DIGEST = "bfa9d148156decf1192865d3179a0c35a0d17a52da0bacb2bec44733be4100da"
HEADER = "dataset participant channels calibration_blocks query_block target ours dstcnet".split()


def counts(rows, pid, ch):
    """Return 2x2 correctness counts for all rotations and the first pair only."""
    full, early = [0] * 4, [0] * 4
    for a, b in combinations(range(1, 5), 2):
        for test in range(1, 5):
            if test in (a, b):
                continue
            for label in LABELS:
                key = ["fbdw", pid, str(ch), f"{a}+{b}", str(test), label]
                r = next(rows, None)
                if (not r or r[:-2] != key or r[-2] not in LABELS or r[-1] not in LABELS):
                    raise ValueError(f"Incorrect FBCCA-DW trial or prediction at {key}")
                cell = 2 * (r[-2] == label) + (r[-1] == label)
                full[cell] += 1
                if (a, b) == (1, 2):
                    early[cell] += 1
    return full, early


def participant_rows(key, tally):
    neither, dst, ours, both = tally
    n = sum(tally)
    for model, correct in (("DSTCNet", dst + both), ("ours", ours + both)):
        p = correct / n
        rates = {f"itr_{t}ms": itr(p, t) for t in TIMES}
        yield dict(**key, model=model, correct=correct, decisions=n, accuracy_pct=100*p, **rates)


def read(rows):
    if next(rows, None) != HEADER:
        raise ValueError("Incorrect FBCCA-DW header")
    people, cross, ordered = [], [], []
    for i, ch in product(range(14), (3, 9)):
        pid = f"D{i + 1:03d}"
        key = dict(dataset="fbdw", participant=pid, fold=i, channels=ch)
        full, early = counts(rows, pid, ch)
        people.extend(participant_rows(key, full))
        ordered.extend(participant_rows(key, early))
        neither, dst, ours, both = full
        cross.append(dict(**key, both_correct=both, only_ours=ours,
                          only_dst=dst, both_wrong=neither))
    if next(rows, None) is not None:
        raise ValueError("Unexpected records after final FBCCA-DW trial")
    return people, cross, ordered


def load():
    if hashlib.sha256(LOG.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Invalid FBCCA-DW archive checksum")
    with gzip.open(LOG, "rt", newline="", encoding="ascii") as f:
        return read(csv.reader(f))


def sign_flip(differences):
    """Exact two-sided test of the mean using integer paired hit differences."""
    if len(differences) != 14:
        raise ValueError("FBCCA-DW requires 14 paired participants")
    observed = abs(sum(differences))
    extreme = sum(abs(sum(s * d for s, d in zip(signs, differences))) >= observed
                  for signs in product((-1, 1), repeat=14))
    return extreme / 2**14


LOG_11 = ROOT / "comparison" / "fbdw_11.csv.gz"
DIGEST_11 = "10536eaaa3532a4860bde0d80cbc299142c774cf3107cc7f12a9e3d0a6483933"


def reference_rows(rows):
    """Independent eleven-electrode results, never treated as a head-to-head pair."""
    from study import HEADER as single_header
    if next(rows, None) != single_header:
        raise ValueError("Incorrect reference header")
    full, early = [], []
    for i in range(14):
        pid = f"D{i + 1:03d}"
        hits = forward = 0
        for a, b in combinations(range(1, 5), 2):
            for q in range(1, 5):
                if q in (a, b):
                    continue
                for y in LABELS:
                    key = ["fbdw", pid, "11", f"{a}+{b}", str(q), y]
                    r = next(rows, None)
                    if not r or r[:-1] != key or r[-1] not in LABELS:
                        raise ValueError(f"Invalid eleven-channel trial at {key}")
                    hits += r[-1] == y
                    if (a, b) == (1, 2):
                        forward += r[-1] == y
        for dest, n, k in [(full, 480, hits), (early, 80, forward)]:
            rates = {f"itr_{t}ms": itr(k/n, t) for t in TIMES}
            dest.append(dict(dataset="fbdw", participant=pid, fold=i, channels=11,
                             model="DSTCNet", correct=k, decisions=n,
                             accuracy_pct=100*(k/n), **rates))
    if next(rows, None) is not None:
        raise ValueError("Trailing eleven-channel records")
    return full, early


def load_reference():
    if hashlib.sha256(LOG_11.read_bytes()).hexdigest() != DIGEST_11:
        raise ValueError("Invalid eleven-channel archive checksum")
    with gzip.open(LOG_11, "rt", newline="", encoding="ascii") as f:
        return reference_rows(csv.reader(f))
