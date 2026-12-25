"""Distance to the newly requested goal in the first paired test, using exported geometry."""

import json
from math import dist
from pathlib import Path

data = json.loads(Path("example.json").read_text())
goal = data["targets"][1]


def coord(i, mm):
    return 50 + 24 * i, 273 - 1.06 * mm


def curve(key, color, dash):
    rows = data["traces"][key]["moves"][7:24]
    points = [coord(i, 1000 * dist(row[-2:], goal)) for i, row in enumerate(rows)]
    path = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    tag = f'<polyline points="{path}" stroke="{color}" stroke-width="3.2" stroke-dasharray="{dash}" fill="none"/>'
    x, y = points[8]
    mm = round(1000 * dist(rows[8][-2:], goal))
    return (
        tag
        + f'<circle cx="{x}" cy="{y:.2f}" r="4.5" fill="{color}"/><text x="{x + 10}" y="{y - 4:.2f}" fill="{color}" font-weight="bold">{mm} mm</text>'
    )


svg = [
    """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 333" width="460" height="333" role="img" aria-labelledby="title desc">
<title id="title">Distance from the new target over the first 320 milliseconds</title>
<desc id="desc">In the first simulation the fingertip initially moved away under either timing. At 160 milliseconds it was 90 millimeters away with immediate replacement and 185 with eight old commands.</desc>
<rect width="460" height="333" rx="10" fill="#101317"/>
<g font-family="Arial, sans-serif" font-size="16" fill="#d4d7de">
<text x="22" y="30" font-size="18" font-weight="bold">Distance to the new target (mm)</text>"""
]
for mm in (0, 50, 100, 150, 200):
    y = coord(0, mm)[1]
    svg.append(
        f'<path d="M50 {y}H434" stroke="#363d46"/><text x="42" y="{y + 5}" text-anchor="end">{mm}</text>'
    )
for i in (0, 4, 8, 12, 16):
    x = coord(i, 0)[0]
    svg.append(f'<text x="{x}" y="294" text-anchor="middle">{i * 20}</text>')
svg.append(
    '<text x="242" y="319" text-anchor="middle">Time after the change (ms)</text><path d="M242 61V273" stroke="#68717d" stroke-dasharray="3 5"/>'
)
svg.append(curve("after", "#ffa377", "7 4"))
svg.append(curve("before", "#74dbd3", "none"))
svg.append(
    '<path d="M23 48h27" stroke="#74dbd3" stroke-width="3"/><text x="56" y="53">No old commands</text><path d="M230 48h26" stroke="#ffa377" stroke-width="3" stroke-dasharray="7 4"/><text x="262" y="53">Eight old commands</text></g></svg>'
)
Path("distance.svg").write_text("\n".join(svg) + "\n")
