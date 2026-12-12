"""A substrate (e.g. a Si wafer) lying over a riser edge: does the box finder (alignment.riser_edges) still find the
riser corners? Synthetic photo of tests/test_photo.py (about 52 px/mm), a substrate covering a part of the left edge
of the riser (fraction of its length), its edge `overhang` mm past the riser edge (negative: inside the riser).
Box: hugging the riser, 6 px outside each side. Prints the largest corner error (px) or "refused".

Usage: python docs/reports/src/riser_edges_2026-12-12/substrate_cover.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]
from quickalignment.alignment.riser_edges import find_riser  # noqa: E402
from quickalignment.core.geometry import STANDARD_PLATE  # noqa: E402
from test_photo import PHOTO_CORNERS, synthetic_photo  # noqa: E402
from test_riser_edges import hugging_box, top_angle  # noqa: E402

COLOURS = {"dark (Si)": (85, 90, 105), "light": (225, 225, 230), "like the plate": (150, 150, 150)}
truth = np.array(PHOTO_CORNERS) - 0.5
box = hugging_box(truth, top_angle(truth), (6, 6, 6, 6))
r0, s0, r1, s1 = STANDARD_PLATE.riser_bounds()
print(f"{'substrate':16s} {'overhang mm':>11s} " + " ".join(f"{f:>6.0%}" for f in (0.2, 0.4, 0.5, 0.6, 0.8, 1.0)))
for name, colour in COLOURS.items():
    for over in (1.0, 0.2, 0.0, -0.2, -0.5):
        row = []
        for frac in (0.2, 0.4, 0.5, 0.6, 0.8, 1.0):
            v0 = s0 - 1 if frac == 1.0 else s0 + (s1 - s0) * (0.5 - frac / 2)
            v1 = s1 + 1 if frac == 1.0 else s0 + (s1 - s0) * (0.5 + frac / 2)
            img, _ = synthetic_photo(samples=[((r0 - over, v0, r0 + 4.0, v1), colour)])
            try:
                err = np.abs(find_riser(img, box).corners - truth).max()
                row.append(f"{err:6.1f}")
            except ValueError:
                row.append(" refus")
        print(f"{name:16s} {over:11.1f} " + " ".join(row))
