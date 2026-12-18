# SPDX-License-Identifier: Apache-2.0
"""Draw matched accuracy, paired intervals and the ordered FBCCA-DW subset."""
from plots import Plot, INK, MUTED

BLUE, TEAL = "#2c5f9e", "#007765"


def point(p, x, y, color, square=False):
    if square:
        shape = f'<rect x="{x-7:.2f}" y="{y-7}" width="14" height="14"'
    else:
        shape = f'<circle cx="{x:.2f}" cy="{y}" r="8"'
    p.svg.append(shape + f' fill="{color}" stroke="#fff" stroke-width="1.5"/>')


def comparison_figure(main, pairs):
    scores = {(r["dataset"], r["channels"], r["model"]): r["accuracy_pct"] for r in main}
    names = {"wang": "Wang", "beta": "BETA", "fbdw": "FBCCA-DW"}
    p = Plot("Two calibration blocks on matched electrodes",
             "40 targets   ·   80 labelled trials per person   ·   0.50 s EEG window   ·   All two-block combinations", 725)
    p.text(42, 149, "Cohort", 19, bold=True)
    p.text(243, 149, "Mean accuracy (%)", 19, bold=True)
    point(p, 477, 142, BLUE, True)
    p.text(493, 149, "DSTCNet", 18, BLUE, bold=True)
    point(p, 615, 142, TEAL)
    p.text(632, 149, "Ours", 18, TEAL, bold=True)
    p.text(764, 149, "Paired difference (percentage points)", 19, bold=True)
    p.line(42, 170, 1158, 170)
    p.line(731, 119, 731, 637)
    for tick in range(20, 101, 20):
        x = 262 + (tick - 20) * 5.25
        p.line(x, 190, x, 601)
        p.text(x, 630, tick, 17, MUTED, "middle")
    for tick in [10, 20, 30, 40]:
        x = 769 + (tick - 10) * 7
        p.line(x, 190, x, 601)
        p.text(x, 630, tick, 17, MUTED, "middle")
    for index, row in enumerate(pairs):
        ds, ch = row["dataset"], row["channels"]
        y = 217 + index * 71
        if index % 2 == 0:
            p.text(42, y + 28, names[ds], 20, bold=True)
            p.text(42, y + 54, f"n = {row['people']}", 17, MUTED)
            if index:
                p.line(42, y-35, 1158, y-35)
        p.text(215, y+6, f"{ch} ch", 18, INK, "end", True)
        d, a = (scores[ds, ch, label] for label in ("DSTCNet", "ours"))
        xd, xa = (262 + (value-20) * 5.25 for value in (d, a))
        p.line(xd, y, xa, y, "#96b5c8", 4)
        point(p, xd, y, BLUE, True)
        point(p, xa, y, TEAL)
        p.text(xd-14, y+7, f"{d:.2f}", 19, BLUE, "end", True)
        p.text(xa+14, y+7, f"{a:.2f}", 19, TEAL, bold=True)
        diff, lo, hi = row["accuracy_delta_pp"], row["accuracy_lo"], row["accuracy_hi"]
        left, mid, right = (769 + (value - 10) * 7 for value in (lo, diff, hi))
        p.line(left, y, right, y, INK, 3)
        for x in (left, right):
            p.line(x, y-7, x, y+7, INK, 2)
        point(p, mid, y, INK)
        p.text(1084, y, f"{diff:+.2f}", 21, INK, "middle", True)
        p.text(1084, y+24, f"[{lo:.2f}, {hi:.2f}]", 17, MUTED, "middle")
    p.line(42, 653, 1158, 653)
    p.text(42, 692, "Ours minus DSTCNet   ·   95% paired bootstrap intervals   ·   30,000 draws within each cohort",
           18, MUTED)
    return p.render()


def ordered_figure(rows):
    vals = {(r["participant"], r["channels"], r["model"]): r["accuracy_pct"] for r in rows}
    p = Plot("FBCCA-DW   /   Earlier calibration, later testing",
             "Blocks 1 + 2 for calibration   ·   Blocks 3 + 4 for testing   ·   80 test trials per person   ·   Accuracy (%)", 717)
    ids = sorted({r["participant"] for r in rows})
    p.line(42, 114, 1158, 114)
    p.line(599, 136, 599, 636)
    for ch, x0 in [(3, 42), (9, 636)]:
        p.text(x0, 151, f"{ch} channels", 21, bold=True)
        point(p, x0+270, 144, BLUE, True)
        p.text(x0+285, 151, "DSTCNet", 18, BLUE, bold=True)
        point(p, x0+425, 144, TEAL)
        p.text(x0+441, 151, "Ours", 18, TEAL, bold=True)
        for tick in range(0, 101, 20):
            x = x0 + 82 + 4.18*tick
            p.line(x, 180, x, 602)
            p.text(x, 631, tick, 17, MUTED, "middle")
        for j, pid in enumerate(ids):
            y = 195 + j*30
            p.text(x0, y+6, pid, 16, INK, bold=True)
            d, a = (x0 + 82 + 4.18*vals[pid, ch, key] for key in ("DSTCNet", "ours"))
            shift = 8 if abs(a-d) < 17 else 0
            p.line(d, y-shift, a, y+shift, "#9ab2c2", 3)
            point(p, d, y-shift, BLUE, True)
            point(p, a, y+shift, TEAL)
    p.line(42, 652, 1158, 652)
    p.text(42, 688, "Each row is one participant. This ordered split is one of the six rotations in the main analysis.",
           18, MUTED)
    return p.render()
