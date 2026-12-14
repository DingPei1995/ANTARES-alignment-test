"""Riser corners from the boxes the user drew in the program's window (memo 2026-12-14_riser_box_snap).

user_boxes.json: every box the user drew on the ten photos of 'Plate Photos' (photo turned upright in the window,
box drawn, corners found by the rule of 2026-12-12 logged); reference_corners.json: the riser corners judged right
(from grey-level profiles across each edge: the bottom of the dark gap round the riser, or the middle of the step;
20261120_131042: the corners found from the user's box, which match it).

For each box: the largest corner error (mm; px per mm from the reference riser width / 11 mm) of
- the 2026-12-12 rule (strongest straight edge in a band inside the box line), as logged in the window;
- the present rule (alignment.riser_edges: the step nearest the box line).
Writes results.md here.  Usage: python docs/reports/src/riser_box_snap_2026-12-14/evaluate.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))
from quickalignment.alignment.riser_edges import Box, find_riser  # noqa: E402

PHOTOS = ROOT / "Plate Photos"


def main() -> None:
    boxes = json.loads((HERE / "user_boxes.json").read_text())
    ref = {k: np.array(v) for k, v in json.loads((HERE / "reference_corners.json").read_text()).items()}
    rows, cache = [], {}
    for e in boxes:
        if "box" not in e or e["corners"] is None:
            continue
        name = e["photo"]
        if name not in cache:
            cache[name] = np.asarray(Image.open(PHOTOS / f"{name}.JPG").convert("RGB"))
        r = ref[name]
        px_mm = np.linalg.norm(r[1] - r[0]) / 11.0
        old = np.linalg.norm(np.array(e["corners"]) - r, axis=1).max() / px_mm
        try:
            new = np.linalg.norm(find_riser(cache[name], Box(*e["box"])).corners - r, axis=1).max() / px_mm
        except ValueError as exc:
            new, why = np.inf, str(exc)
        rows.append((name, px_mm, old, new))
        print(f"{name}  {px_mm:4.0f} px/mm  2026-12-12 rule {old:5.2f} mm   nearest rule {new:5.2f} mm", flush=True)
    old = np.array([r[2] for r in rows])
    new = np.array([r[3] for r in rows])
    lines = ["# Riser corners from the user's boxes", "",
             f"{len(rows)} boxes drawn by the user on {len({r[0] for r in rows})} photos. Largest corner error per box (mm).",
             "", "| photo | px/mm | 2026-12-12 rule (strongest edge) | nearest edge to the box line |", "|---|---|---|---|"]
    lines += [f"| {n} | {p:.0f} | {o:.2f} | {w:.2f} |" for n, p, o, w in rows]
    lines += ["", "| | ≤ 0.1 mm | ≤ 0.15 mm | median |", "|---|---|---|---|"]
    for label, v in (("2026-12-12 rule", old), ("nearest rule", new)):
        lines.append(f"| {label} | {np.sum(v <= 0.1)} / {len(v)} | {np.sum(v <= 0.15)} / {len(v)} | {np.median(v):.2f} mm |")
    (HERE / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-4:]))


if __name__ == "__main__":
    main()
