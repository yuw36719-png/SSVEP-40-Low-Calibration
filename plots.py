# SPDX-License-Identifier: Apache-2.0
"""Small, dependency-free SVG plots of the main estimate and calibration curves."""
from html import escape

INK, MUTED, RULE = "#122f45", "#486276", "#d6e3eb"
COLORS = {3: "#146297", 9: "#007765"}
FONT = "Arial, Liberation Sans, sans-serif"


class Plot:
    def __init__(self, title, note, height):
        self.svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" '
            f'viewBox="0 0 1200 {height}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(note)}</desc>',
            '<rect width="100%" height="100%" fill="#ffffff"/>']
        self.text(44, 53, title, 32, bold=True)
        self.text(44, 89, note, 19, MUTED)

    def text(self, x, y, label, size=18, color=INK, anchor="start", bold=False):
        weight = 700 if bold else 400
        self.svg.append(f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" '
                        f'font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
                        f'fill="{color}">{escape(str(label))}</text>')

    def line(self, x1, y1, x2, y2, color=RULE, width=1):
        self.svg.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                        f'stroke="{color}" stroke-width="{width}"/>')

    def render(self):
        return "\n".join(self.svg + ["</svg>", ""])


def timing(table):
    plot = Plot("Two calibration blocks  /  Offline ITR",
                "40 targets   ·   80 labelled trials per person   ·   Mean of individual rates in bits/min",
                522)
    cols = [(500, "Decoding only"), (1000, "+ 0.50 s"), (1050, "+ 0.55 s")]
    plot.line(44, 187, 1156, 187)
    plot.line(44, 317, 1156, 317)
    plot.line(44, 448, 1156, 448)
    for i, (period, label) in enumerate(cols):
        left = 236 + i * 310
        plot.text(left, 141, label, 22, bold=True)
        plot.text(left, 169, f"{period / 1000:.2f} s per selection", 17, MUTED)
        for j, (ds, cohort, ch) in enumerate([("wang", "Wang", 3), ("wang", "Wang", 9),
                                              ("beta", "BETA", 3), ("beta", "BETA", 9)]):
            y = 225 + j * 56 + (18 if j >= 2 else 0)
            if i == 0:
                if ch == 3:
                    plot.text(44, y + 34, cohort, 23, bold=True)
                plot.text(202, y + 7, f"{ch} ch", 19, COLORS[ch], "end", True)
            val = table[ds, ch, 2][f"mean_itr_{period}ms"]
            end = left + 204 * val / 540
            plot.line(left, y, left + 204, y, "#edf3f6", 17)
            plot.line(left, y, end, y, COLORS[ch], 17)
            plot.text(left + 282, y + 7, f"{val:.2f}", 20, INK, "end", True)
    plot.text(44, 491, "Shared bar scale   0–540 bits/min     •     The decision window is fixed at 0.50 s.",
              18, MUTED)
    return plot.render()


def accuracy(table):
    plot = Plot("How accuracy changes with calibration",
                "40 targets   ·   0.50 s decision window   ·   Mean participant accuracy (%)",
                585)
    for j, (ds, title) in enumerate([("wang", "Wang Benchmark  /  35 people"),
                                     ("beta", "BETA  /  70 people")]):
        x0 = 105 + j * 576
        plot.text(x0 - 41, 144, title, 22, bold=True)
        for tick in range(50, 101, 10):
            y = 472 - 5.65 * (tick - 50)
            plot.text(x0 - 14, y + 6, tick, 17, MUTED, "end")
            plot.line(x0, y, x0 + 450, y)
        for k in (1, 2, 3):
            plot.text(x0 + 50 + (k - 1) * 175, 506, f"{k} / {40 * k}", 18, MUTED, "middle", k == 2)
        for ch in (9, 3):
            points = []
            for k in (1, 2, 3):
                value = table[ds, ch, k]["accuracy_pct"]
                x = x0 + 50 + (k - 1) * 175
                y = 472 - 5.65 * (value - 50)
                points.append((x, y, value))
            for a, b in zip(points, points[1:]):
                plot.line(a[0], a[1], b[0], b[1], COLORS[ch], 3.5)
            for x, y, value in points:
                if ch == 9:
                    marker = f'<circle cx="{x}" cy="{y:.2f}" r="7"'
                else:
                    marker = f'<rect x="{x - 7}" y="{y - 7:.2f}" width="14" height="14"'
                plot.svg.append(marker + f' fill="{COLORS[ch]}" stroke="white" stroke-width="2"/>')
                plot.text(x, y + (-17 if ch == 9 else 32), f"{value:.2f}", 20, COLORS[ch], "middle", True)
        plot.text(x0 + 225, 552, "Calibration blocks / labelled trials", 18, MUTED, "middle")
    plot.text(838, 53, "■  3 channels", 20, COLORS[3], bold=True)
    plot.text(1014, 53, "●  9 channels", 20, COLORS[9], bold=True)
    return plot.render()


def make_figures(rows):
    table = {(r["dataset"], r["channels"], r["blocks"]): r for r in rows}
    return {"figures/two_blocks.svg": timing(table),
            "figures/calibration.svg": accuracy(table)}
