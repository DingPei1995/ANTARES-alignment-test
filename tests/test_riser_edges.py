"""Riser corners from a box drawn on a plate photo turned upright (alignment.riser_edges).

The reference is the user's own input: boxes the user drew in the program's window on real plate photos, and the
riser corners judged right on them (docs/reports/2026-12-14_riser_box_snap_memo_en.md). The photos are kept reduced
by 4, as the program analyses them (tests/data/riser_photos/).
"""

import json
from pathlib import Path

import numpy as np
import pytest

from quickalignment.alignment.riser_edges import Box, cut_sides, find_riser, riser_corners

DATA = Path(__file__).parent / "data"
USER_BOXES = json.loads((DATA / "riser_user_boxes.json").read_text())
TOLERANCE_MM = 0.15
# riser corners of the oblique test photo, checked by eye (docs/reports/2026-12-12_riser_edges_memo); used by the photo
# window tests and the guide screenshots
REAL_RISER = np.array([(207.2, 212.4), (543.5, 295.5), (467.3, 623.7), (128.1, 542.3)])


def load(name):
    image = pytest.importorskip("PIL.Image")
    return np.asarray(image.open(DATA / "riser_photos" / f"{name}.jpg").convert("RGB"))


def case(name):
    c = USER_BOXES[name]
    return Box(*c["box"]), np.array(c["corners"]), TOLERANCE_MM * c["px_per_mm"]


def test_box_geometry():
    b = Box(100, 50, 40, 20, np.radians(90))
    assert np.allclose(b.corners(), [(110, 30), (110, 70), (90, 70), (90, 30)])
    assert np.allclose(b.scaled(0.5).corners(), b.corners() * 0.5)


@pytest.mark.parametrize("name", sorted(USER_BOXES))
def test_user_box_on_real_photo(name):
    """The corners from the user's box, in the plate's click order (top left on the tab side first)."""
    box, truth, tol = case(name)
    found = riser_corners(load(name), box)
    assert np.linalg.norm(found - truth, axis=1).max() < tol


def test_large_photo_reduced_first():
    name = "20261205_174005"
    box, truth, tol = case(name)
    big = np.repeat(np.repeat(load(name), 2, axis=0), 2, axis=1)  # 4800 x 2700: reduced by 2 for the search
    found = riser_corners(big, box.scaled(2.0))
    assert np.linalg.norm(found / 2.0 - truth, axis=1).max() < tol


def test_no_riser_in_the_box():
    flat = np.full((300, 300, 3), 120, np.uint8)
    with pytest.raises(ValueError):
        riser_corners(flat, Box(150, 150, 100, 100))


# -- a riser not all on the photo: the box goes past the photo border ----------------------------------------------

def crop_off(rgb, truth, where, depth=0.3):
    """The photo cut `depth` of the riser's extent into it from one border (left, right, top, bottom of the photo):
    (cropped photo, shift of its origin)."""
    lo, hi = truth.min(axis=0), truth.max(axis=0)
    span = hi - lo
    if where == "left":
        x0 = int(lo[0] + depth * span[0]); return rgb[:, x0:], np.array([x0, 0])
    if where == "right":
        x1 = int(hi[0] - depth * span[0]); return rgb[:, :x1], np.array([0, 0])
    if where == "top":
        y0 = int(lo[1] + depth * span[1]); return rgb[y0:], np.array([0, y0])
    y1 = int(hi[1] - depth * span[1]); return rgb[:y1], np.array([0, 0])


@pytest.mark.parametrize("where", ["left", "right", "top", "bottom"])
def test_two_corners_when_one_side_is_off_the_photo(where):
    name = "20261205_174005"
    box, truth, tol = case(name)
    photo, shift = crop_off(load(name), truth, where)
    truth = truth - shift
    box = Box(box.cx - shift[0], box.cy - shift[1], box.w, box.h, box.angle)
    assert len(cut_sides(box, photo.shape)) == 1
    found = find_riser(photo, box)
    rows, cols = photo.shape[:2]
    on = [k for k, (x, y) in enumerate(truth) if 0 <= x < cols and 0 <= y < rows]
    assert sorted(found.pair) == sorted(on)
    assert np.linalg.norm(found.corners - truth[list(found.pair)], axis=1).max() < tol
    # a, b lie on the side edges starting at the two corners, on the photo
    i, j = found.pair
    for (x, y), (a, b) in zip(found.edge_points, ((truth[i], truth[(i - 1) % 4]), (truth[j], truth[(j + 1) % 4]))):
        d = b - a
        assert abs((np.array([x, y]) - a) @ np.array([-d[1], d[0]]) / np.hypot(*d)) < tol
        assert 0 <= x < cols and 0 <= y < rows


def test_corner_off_the_photo_and_too_much_cut():
    name = "20261120_131042"  # the riser about 5° turned on the photo: cut at the right, one corner only goes off
    box, truth, tol = case(name)
    rgb = load(name)
    x1 = int(truth[:, 0].max() - 15)
    assert (truth[:, 0] >= x1).sum() == 1 and not cut_sides(box, rgb[:, :x1].shape)
    found = find_riser(rgb[:, :x1], box)  # that corner off the photo: where its edges meet
    assert found.pair is None and np.linalg.norm(found.corners - truth, axis=1).max() < tol
    name = "20261205_174005"
    box, truth, tol = case(name)
    rgb = load(name)
    span = truth.max(axis=0) - truth.min(axis=0)
    x1, y1 = (truth.max(axis=0) - 0.6 * span).astype(int)
    with pytest.raises(ValueError):
        find_riser(rgb[:y1, :x1], box)  # two sides all off: one corner left
    full = find_riser(rgb, box)  # all on the photo: as riser_corners
    assert full.pair is None and np.allclose(full.corners, riser_corners(rgb, box))
