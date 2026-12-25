"""Render both sets of 128 matched Slide starts as two case grids, in seed order."""

import csv
from pathlib import Path


def render():
    with open("cases.csv") as f:
        slide = {
            (int(r["batch"]), int(r["case"]), int(r["substep_multiplier"])): bool(
                int(r["success_bits_hex"], 16) & (1 << 49)
            )
            for r in csv.DictReader(f)
            if r["task"] == "slide"
        }
    svg = [
        """<svg xmlns="http://www.w3.org/2000/svg" width="500" height="650" viewBox="0 0 500 650" role="img" aria-labelledby="grid-title grid-desc">
<title id="grid-title">Fetch Slide at command 50</title>
<desc id="grid-desc">Each square shows one matched start in seed order, comparing the standard 2 millisecond physics step with 0.5 milliseconds. Plus signs are gains. Minus signs are losses.</desc>
<rect width="500" height="650" fill="#101419" rx="12"/>
<defs>
<g id="stay"><rect width="23" height="23" fill="#57738c" rx="4"/></g>
<g id="miss"><rect x="1" y="1" width="21" height="21" fill="#1b232b" stroke="#46515c" rx="3"/></g>
<g id="loss"><rect width="23" height="23" fill="#ffa66e" rx="4"/><path d="M5 11.5H18" stroke="#13161c" stroke-width="3"/></g>
<g id="gain"><rect width="23" height="23" fill="#79e4cd" rx="4"/><path d="M5 11.5H18M11.5 5V18" stroke="#13161c" stroke-width="3"/></g>
</defs>
<g font-family="Arial, sans-serif" fill="#e9edf5" font-size="18">
<text x="28" y="35" font-size="23" font-weight="bold">Same start, smaller physics step</text>"""
    ]
    for style, x, y, label in (
        ("stay", 28, 52, "Success both times"),
        ("miss", 267, 52, "Miss both times"),
        ("loss", 28, 84, "Became a miss"),
        ("gain", 267, 84, "Became a success"),
    ):
        svg.append(
            f'<use href="#{style}" x="{x}" y="{y}"/><text x="{x + 32}" y="{y + 18}">{label}</text>'
        )
    for b, name in enumerate(["First 128 starts", "Next 128 starts"]):
        y = 145 + 258 * b
        marks = []
        for i in range(128):
            a, z = slide[b, i, 1], slide[b, i, 4]
            marks.append(
                ("stay" if a else "miss") if a == z else ("loss" if a else "gain")
            )
        svg.append(
            f'<text x="28" y="{y}" font-weight="bold">{name}</text><text x="472" y="{y}" text-anchor="end">{marks.count("loss")} lost, {marks.count("gain")} gained</text>'
        )
        for i, key in enumerate(marks):
            svg.append(
                f'<use href="#{key}" x="{28 + i % 16 * 28}" y="{y + 15 + i // 16 * 28}"/>'
            )
    svg.append("</g></svg>")
    Path("starts.svg").write_text("\n".join(svg) + "\n")


if __name__ == "__main__":
    render()
