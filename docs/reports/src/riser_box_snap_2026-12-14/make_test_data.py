"""Test data for tests/test_riser_edges.py from the user's boxes (memo 2026-12-14_riser_box_snap).

For the photos where the nearest-edge rule finds the corners within 0.15 mm from the user's last box: the photo
reduced by 4 as the program analyses it (rgb[::4, ::4], 2400 x 1350 px, JPEG) in tests/data/riser_photos/, and
tests/data/riser_user_boxes.json with the user's box and the reference corners in the reduced photo's pixels.
Usage: python docs/reports/src/riser_box_snap_2026-12-14/make_test_data.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[4]
F = 4  # 9600 x 5400 px photos are analysed reduced by 4
PHOTOS = ["20261103_112341", "20261103_112650", "20261120_131042", "20261205_043807", "20261205_174005",
          "20261205_223836"]


def main() -> None:
    boxes = json.loads((HERE / "user_boxes.json").read_text())
    ref = json.loads((HERE / "reference_corners.json").read_text())
    out_dir = ROOT / "tests" / "data" / "riser_photos"
    out_dir.mkdir(parents=True, exist_ok=True)
    data = {}
    for name in PHOTOS:
        last = [e for e in boxes if e.get("photo") == name and e.get("corners")][-1]
        cx, cy, w, h, angle = last["box"]
        r = np.array(ref[name]) / F
        data[name] = {"box": [cx / F, cy / F, w / F, h / F, angle], "corners": np.round(r, 2).tolist(),
                      "px_per_mm": round(float(np.linalg.norm(r[1] - r[0]) / 11.0), 2)}
        rgb = np.asarray(Image.open(ROOT / "Plate Photos" / f"{name}.JPG").convert("RGB"))[::F, ::F]
        Image.fromarray(np.ascontiguousarray(rgb)).save(out_dir / f"{name}.jpg", quality=90)
    (ROOT / "tests" / "data" / "riser_user_boxes.json").write_text(json.dumps(data, indent=1) + "\n")
    print(f"{len(data)} photos written to {out_dir}")


if __name__ == "__main__":
    main()
