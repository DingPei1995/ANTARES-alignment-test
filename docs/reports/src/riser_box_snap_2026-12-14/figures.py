"""Figures of the memo 2026-12-14_riser_box_snap: a photo turned upright as the user turned it, the user's box (red),
the corners found by the 2026-12-12 rule (orange, as logged in the window) and by the present rule (green); right: the
four corners of the present rule zoomed (±150 px, contrast stretched). Writes figures/box_<photo>.png.
Usage: python docs/reports/src/riser_box_snap_2026-12-14/figures.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))
from quickalignment.alignment.riser_edges import Box, find_riser  # noqa: E402

PHOTOS = ["20261103_112650", "20261205_043807", "20261205_223836", "20260916_064705"]


def figure(name: str, entry: dict) -> Path:
    rgb = np.asarray(Image.open(ROOT / "Plate Photos" / f"{name}.JPG").convert("RGB"))
    box = Box(*entry["box"])
    new = find_riser(rgb, box).corners
    old = np.array(entry["corners"])
    a = np.degrees(box.angle)
    im = Image.fromarray(rgb)
    w0, h0 = im.size
    rot = im.rotate(a, resample=Image.BICUBIC, expand=True)  # the photo turned upright (PIL: counter-clockwise)
    th = np.radians(a)
    turn = np.array([[np.cos(th), np.sin(th)], [-np.sin(th), np.cos(th)]])

    def up(pts):
        return np.array([np.array(rot.size) / 2 + (np.asarray(p) - [w0 / 2, h0 / 2]) @ turn.T for p in pts])

    sets = [(up(box.corners()), (230, 0, 0)), (up(old), (255, 150, 0)), (up(new), (0, 220, 0))]

    def draw(img, origin, scale, width):
        d = ImageDraw.Draw(img)
        for pts, colour in sets:
            p = [tuple((q - origin) * scale) for q in pts]
            d.line(p + [p[0]], fill=colour, width=width)

    every = np.vstack([s[0] for s in sets])
    lo, hi = every.min(axis=0) - 150, every.max(axis=0) + 150
    overview = rot.crop((*lo.astype(int), *hi.astype(int)))
    scale = 600 / overview.width
    overview = overview.resize((600, int(overview.height * scale)))
    draw(overview, lo.astype(int), scale, 2)
    out = Image.new("RGB", (600 + 720, max(overview.height, 720)), "white")
    out.paste(overview, (0, 0))
    for k, q in enumerate(sets[2][0]):
        o = (q - 150).astype(int)
        tile = ImageOps.autocontrast(rot.crop((*o, *(o + 300))).resize((360, 360)), cutoff=1)
        draw(tile, o, 1.2, 2)
        out.paste(tile, (600 + 360 * (k % 2), 360 * (k // 2)))
        ImageDraw.Draw(out).text((606 + 360 * (k % 2), 4 + 360 * (k // 2)), str(k + 1), fill=(255, 0, 255))
    (HERE / "figures").mkdir(exist_ok=True)
    path = HERE / "figures" / f"box_{name}.png"
    out.save(path)
    return path


def main() -> None:
    boxes = json.loads((HERE / "user_boxes.json").read_text())
    for name in PHOTOS:
        entry = [e for e in boxes if e.get("photo") == name and e.get("corners")][-1]
        print(figure(name, entry))


if __name__ == "__main__":
    main()
