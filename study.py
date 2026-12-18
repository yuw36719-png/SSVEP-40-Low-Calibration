# SPDX-License-Identifier: Apache-2.0
"""Shared definitions for the two prediction-level replays."""
import csv
import io
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "data/predictions.csv.gz"
SHA256 = "9bcf8b5740f449bc88637109dbb0843d9613041468ad1ae445eb3f5dddc1727a"
COHORTS = {"wang": ("W", 35, 6), "beta": ("B", 70, 4)}
TIMES = (500, 1000, 1050)
HEADER = ["dataset", "participant", "channels", "calibration_blocks",
          "query_block", "target", "prediction"]
LABELS = tuple(str(i) for i in range(1, 41))


def bits_per_selection(p):
    """40 equiprobable targets with uniform errors among 39 other targets."""
    if not 0 <= p <= 1:
        raise ValueError("Accuracy must be a probability")
    if p <= 1 / 40:
        return 0.0
    if p == 1:
        return math.log2(40)
    return math.log2(40) + p * math.log2(p) + (1 - p) * math.log2((1 - p) / 39)


def itr(p, period_ms):
    return bits_per_selection(p) * 60000 / period_ms


def as_csv(rows):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for r in rows:
        writer.writerow({k: f"{v:.6f}" if isinstance(v, float) else v for k, v in r.items()})
    return buffer.getvalue()
