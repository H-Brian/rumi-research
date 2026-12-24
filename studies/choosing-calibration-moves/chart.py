"""Render the locked and alternative step pairs for the additional recordings."""
import json
from pathlib import Path
import sys

folder = Path(sys.argv[1] if len(sys.argv)>1 else "results")
data = json.loads((folder / "summary.json").read_text())["results"]["additional"]
pairs = json.loads((folder / "locked.json").read_text())["pairs"]
rows = [("Fixed    " + " + ".join(f"{int(k)/100:.2f}" for k in pair.split("+")),
         value, "#127460" if i == 5 else "#879BA8")
        for i, (pair, value) in enumerate(zip(pairs, data["fixed_mrad"], strict=True))]
rows += [("AI choice", data["methods_mrad"]["learned"], "#3558B0"),
         ("Physics choice", data["methods_mrad"]["information"], "#3558B0")]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="880" height="504" viewBox="0 0 880 504" role="img">',
       '<title>Prediction error on 12 additional SO-101 recordings</title>',
       '<desc>Using the two largest steps averaged 14.68 milliradians of error. Adaptive selection averaged 14.73.</desc>',
       '<rect width="880" height="504" fill="#FAFBFD" rx="14"/>',
       '<g font-family="DejaVu Sans, Arial, sans-serif" fill="#172B3B">',
       '<text x="30" y="42" font-size="24" font-weight="700">How well did each pair predict new movements?</text>',
       '<text x="30" y="73" fill="#495E70" font-size="16">12 additional SO-101 recordings · Mean joint error in milliradians · Lower is better</text>']
for i, (name, value, color) in enumerate(rows):
    y = 102 + 43*i + (14 if i >= 6 else 0)
    width = value*21
    if i == 6:
        svg.append(f'<path d="M30 {y-20}H850" stroke="#D9E1E9"/>')
    svg.append(f'<text x="30" y="{y+19}" font-size="17">{name}</text>')
    svg.append(f'<rect x="212" y="{y}" rx="3" width="{width:.3f}" height="24" fill="{color}"/>')
    svg.append(f'<text x="{224+width:.3f}" y="{y+19}" font-size="17" font-weight="700">{value:.2f}</text>')
svg += ['<text x="30" y="478" font-size="15" fill="#495E70">Step sizes in radians. Each method used 0.50 seconds of recorded response per joint.</text>', '</g></svg>']
(folder / "pairs.svg").write_text("\n".join(svg)+"\n")
