# SPDX-License-Identifier: Apache-2.0
"""SVG plots with exact values, independently readable in light or dark themes."""
from html import escape

INK, MUTED, TEAL, BLUE, GOLD = "#102d45", "#47627a", "#007569", "#2855b0", "#a1520a"


def chart(scores, bench):
    values = {(r["protocol"], r["dataset"], r["model"]): r["accuracy"] for r in scores}
    groups = ([("bench_w0", "wang", "First window   /   80 decisions per person"),
               ("bench_all5", "wang", "All five offsets   /   400 decisions per person")]
              if bench else [("two", "wang", "Wang Benchmark    /    35 participants"),
                             ("two", "beta", "BETA    /    70 participants"),
                             ("two", "fbdw", "FBCCA-DW    /    14 participants")])
    h = 208 + 192 * len(groups)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{h}" '
           f'viewBox="0 0 1200 {h}" font-family="DejaVu Sans, sans-serif">',
           '<rect width="100%" height="100%" fill="#fff"/>']

    def label(x, y, string, color=INK, size=19, weight=400, anchor="start"):
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                   f'font-weight="{weight}" text-anchor="{anchor}">{escape(string)}</text>')

    def line(x, y, x2, y2, color="#dbe5ee", w=1):
        out.append(f'<path d="M{x:.2f} {y} L{x2:.2f} {y2}" fill="none" stroke="{color}" '
                   f'stroke-width="{w}"/>')

    def dot(x, y, color):
        out.append(f'<circle cx="{x:.2f}" cy="{y}" r="6" fill="{color}"/>')

    title = ("Wang   /   Five-window training" if bench else "Two calibration blocks   /   All block pairs")
    label(32, 45, title, size=31, weight=700)
    label(32, 80, "Participant mean accuracy (%)     •     40 targets     •     0.50 s per decision", MUTED)
    columns = [("D", "Original", MUTED), ("T", "Tuned", BLUE),
               ("O", "Ours (15)" if bench else "Ours", TEAL)]
    if bench:
        columns.append(("M", "Matched", GOLD))
    for t in range(0, 101, 20):
        label(175 + 5*t, 124, str(t), MUTED, 16, anchor="middle")
    for i, (_, text, color) in enumerate(columns):
        label(795 + i*116, 124, text, color, 17, 700, "middle")
    for ix, (tag, ds, desc) in enumerate(groups):
        start = 140 + ix*192
        out.append(f'<rect x="25" y="{start}" width="1150" height="35" rx="5" fill="#edf3f8"/>')
        label(40, start+24, desc, size=18, weight=700)
        for t in range(0, 101, 20):
            line(175 + 5*t, start+41, 175 + 5*t, start+182)
        for j, ch in enumerate(("3", "9", "11")):
            y = start+64+j*48
            label(42, y+6, ch + (" ch ref." if ch == "11" else " ch"), size=18)
            for i, (key, _, color) in enumerate(columns):
                p = values.get((tag, ds, key+ch))
                label(795 + i*116, y+6, f"{p:.2f}" if p is not None else "—",
                      color, 19, 700, "middle")
                if p is None:
                    continue
                x = 175 + 5*p
                offset = [-12, -4, 4, 12][i] if bench else [-10, 0, 10][i]
                line(175, y+offset, x, y+offset, color, 4)
                dot(x, y+offset, color)
    line(32, h-60, 1168, h-60)
    label(32, h-25, "Original and tuned refer to DSTCNet. " +
          ("Matched uses 3 same-offset supports. No voting across test windows." if bench else
           "11 channels are a reference configuration for DSTCNet only."), MUTED, 17)
    return "\n".join(out + ["</svg>", ""])


def figures(scores):
    return {"figures/two.svg": chart(scores, False), "figures/benchmark.svg": chart(scores, True)}
