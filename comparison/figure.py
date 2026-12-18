# SPDX-License-Identifier: Apache-2.0
"""Draw the four same-electrode comparisons using the unrounded estimates."""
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
    plot = Plot("Two-block calibration on matched electrodes",
                "40 targets   ·   80 labelled trials   ·   0.50 s EEG window   ·   All two-block combinations",
                595)
    plot.text(42, 151, "Cohort", 19, bold=True)
    plot.text(199, 151, "Mean accuracy (%)", 20, bold=True)
    plot.text(773, 151, "Paired difference (percentage points)", 19, bold=True)
    point(plot, 472, 144, BLUE, True)
    plot.text(487, 151, "DSTCNet", 18, BLUE, bold=True)
    point(plot, 603, 144, TEAL)
    plot.text(618, 151, "Ours", 18, TEAL, bold=True)
    plot.line(42, 174, 1158, 174)
    plot.line(737, 119, 737, 518)
    for percent in range(30, 101, 10):
        x = 208 + (percent - 30) * 7
        plot.line(x, 198, x, 482)
        plot.text(x, 513, percent, 17, MUTED, "middle")
    for tick in [15, 20, 25]:
        x = 788 + (tick - 15) * 18
        plot.line(x, 198, x, 482)
        plot.text(x, 513, tick, 17, MUTED, "middle")
    for index, p in enumerate(pairs):
        ds, ch = p["dataset"], p["channels"]
        y = 223 + index * 77
        if index % 2 == 0:
            plot.text(42, y, "Wang" if ds == "wang" else "BETA", 21, bold=True)
            plot.text(42, y + 27, f"n = {p['people']}", 17, MUTED)
        plot.text(170, y + 7, f"{ch} ch", 18, INK, "end", True)
        d, a = (scores[ds, ch, label] for label in ("DSTCNet", "ours"))
        xd = 208 + (d - 30) * 7
        xa = 208 + (a - 30) * 7
        plot.line(xd, y, xa, y, "#96b5c8", 4)
        point(plot, xd, y, BLUE, True)
        point(plot, xa, y, TEAL)
        plot.text(xd - 14, y + 7, f"{d:.2f}", 19, BLUE, "end", True)
        plot.text(xa + 14, y + 7, f"{a:.2f}", 19, TEAL, bold=True)
        diff, lo, hi = p["accuracy_delta_pp"], p["accuracy_lo"], p["accuracy_hi"]
        left, middle, right = (788 + (value - 15) * 18 for value in (lo, diff, hi))
        plot.line(left, y, right, y, INK, 3)
        for x in (left, right):
            plot.line(x, y - 7, x, y + 7, INK, 2)
        point(plot, middle, y, INK)
        plot.text(1071, y, f"{diff:+.2f}", 21, INK, "middle", True)
        plot.text(1071, y + 24, f"[{lo:.2f}, {hi:.2f}]", 17, MUTED, "middle")
    plot.line(42, 338, 1158, 338)
    plot.line(42, 531, 1158, 531)
    plot.text(42, 569, "Ours minus DSTCNet   ·   95% paired bootstrap intervals   ·   30,000 draws within each cohort",
              18, MUTED)
    return plot.render()
