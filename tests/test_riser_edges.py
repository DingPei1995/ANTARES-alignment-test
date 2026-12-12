"""Riser corners from a box drawn around the riser on a plate photo turned upright (alignment.riser_edges)."""

from pathlib import Path

import numpy as np
import pytest

from quickalignment.alignment.riser_edges import Box, riser_corners
from test_photo import PHOTO_CORNERS, synthetic_photo

REAL_PHOTO = Path(__file__).parent / "data" / "gating_plate_photo.jpg"
# riser corners of the real photo, found from its edges and checked by eye (docs/reports/2026-12-12_riser_edges_memo)
REAL_RISER = np.array([(207.2, 212.4), (543.5, 295.5), (467.3, 623.7), (128.1, 542.3)])


def hugging_box(corners, angle, margins):
    """A box turned by `angle` around the corners, each side `margins` (top, right, bottom, left) px outside."""
    e1, e2 = np.array([np.cos(angle), np.sin(angle)]), np.array([-np.sin(angle), np.cos(angle)])
    loc = np.c_[corners @ e1, corners @ e2]
    lo = loc.min(axis=0) - [margins[3], margins[0]]
    hi = loc.max(axis=0) + [margins[1], margins[2]]
    m = (lo + hi) / 2
    c = m[0] * e1 + m[1] * e2
    return Box(c[0], c[1], hi[0] - lo[0], hi[1] - lo[1], angle)


def top_angle(corners):
    d = corners[1] - corners[0]
    return float(np.arctan2(d[1], d[0]))


def test_box_geometry():
    b = Box(100, 50, 40, 20, np.radians(90))
    assert np.allclose(b.corners(), [(110, 30), (110, 70), (90, 70), (90, 30)])
    assert np.allclose(b.scaled(0.5).corners(), b.corners() * 0.5)


def test_synthetic_photo_corners_found():
    img, _ = synthetic_photo()
    truth = np.array(PHOTO_CORNERS) - 0.5  # synthetic_photo samples pixel (x, y) at x + 0.5
    rng = np.random.default_rng(0)
    for _ in range(4):
        box = hugging_box(truth, top_angle(truth) + np.radians(rng.uniform(-2, 2)), rng.uniform(3, 12, 4))
        found = riser_corners(img, box)
        assert np.abs(found - truth).max() < 0.5  # plate click order: top left (tab side) first


def test_real_photo_corners_found():
    rgb = np.asarray(pytest.importorskip("PIL.Image").open(REAL_PHOTO).convert("RGB"))
    rng = np.random.default_rng(1)
    for _ in range(3):
        box = hugging_box(REAL_RISER, top_angle(REAL_RISER) + np.radians(rng.uniform(-2, 2)), rng.uniform(3, 12, 4))
        assert np.linalg.norm(riser_corners(rgb, box) - REAL_RISER, axis=1).max() < 2.0


def test_large_photo_reduced_first():
    img, _ = synthetic_photo()
    big = np.repeat(np.repeat(img, 2, axis=0), 2, axis=1)  # 2400 x 2600: reduced by 2 for the search
    truth = (np.array(PHOTO_CORNERS) - 0.5) * 2 + 0.5
    box = hugging_box(truth, top_angle(truth), (16, 16, 16, 16))
    assert np.abs(riser_corners(big, box) - truth).max() < 1.5


def test_no_riser_in_the_box():
    flat = np.full((300, 300, 3), 120, np.uint8)
    with pytest.raises(ValueError):
        riser_corners(flat, Box(150, 150, 100, 100))


# -- a riser not all on the photo: the box goes past the photo border ----------------------------------------------

@pytest.mark.parametrize("cut, crop, shift, pair", [
    ("bottom", (slice(0, 600), slice(None)), (0, 0), (0, 1)),
    ("top", (slice(450, None), slice(None)), (0, 450), (2, 3)),
    ("left", (slice(None), slice(520, None)), (520, 0), (1, 2)),
    ("right", (slice(None), slice(0, 700)), (0, 0), (3, 0)),
])
def test_two_corners_when_one_side_is_off_the_photo(cut, crop, shift, pair):
    from quickalignment.alignment.riser_edges import cut_sides, find_riser
    img, _ = synthetic_photo()
    truth = np.array(PHOTO_CORNERS) - 0.5 - np.array(shift)
    photo = img[crop]
    box = hugging_box(truth, top_angle(truth), (6, 6, 6, 6))
    assert len(cut_sides(box, photo.shape)) == 1
    found = find_riser(photo, box)
    assert found.pair == pair
    assert np.abs(found.corners - truth[list(pair)]).max() < 0.2
    # a, b lie on the side edges starting at the two corners, on the photo
    i, j = pair
    for (x, y), (a, b) in zip(found.edge_points, ((truth[i], truth[(i - 1) % 4]), (truth[j], truth[(j + 1) % 4]))):
        d = b - a
        assert abs((np.array([x, y]) - a) @ np.array([-d[1], d[0]]) / np.hypot(*d)) < 0.2
        assert 0 <= x < photo.shape[1] and 0 <= y < photo.shape[0]


def test_corner_off_the_photo_and_too_much_cut():
    from quickalignment.alignment.riser_edges import find_riser
    img, _ = synthetic_photo()
    truth = np.array(PHOTO_CORNERS) - 0.5
    box = hugging_box(truth, top_angle(truth), (6, 6, 6, 6))
    found = find_riser(img[:980], box)  # the bottom right corner (y 1009.5) off the photo: where its edges meet
    assert found.pair is None and np.abs(found.corners - truth).max() < 0.2
    with pytest.raises(ValueError):
        find_riser(img[:900, :850], box)  # two sides all off: one corner left
    full = find_riser(img, box)  # all on the photo: as riser_corners
    assert full.pair is None and np.allclose(full.corners, riser_corners(img, box))
