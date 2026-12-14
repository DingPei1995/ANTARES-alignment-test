# Memo: riser corners from the box — the edge nearest the box line (2026-12-14)

Chinese version: [`2026-12-14_riser_box_snap_memo_zh.md`](2026-12-14_riser_box_snap_memo_zh.md).
Follows [`2026-12-12_riser_edges_memo_en.md`](2026-12-12_riser_edges_memo_en.md) (E12-12).

## Question

The riser finder of 12-12 (*Find the riser corners* window: turn the photo upright, drag a box on the riser) was
tested on ten new top-view phone photos (`Plate Photos/`, 9600 x 5400 px, 200–440 px/mm): standard and gating plates,
tab up, left and right, two with a substrate over a riser edge. Is it good enough, or must the algorithm change? The
window was not to be changed, only the algorithm.

## How it was tested

- **The user drew the boxes** in the program's own window (unchanged): 17 boxes on the ten photos, logged with the
  corners the 12-12 rule found (`src/riser_box_snap_2026-12-14/user_boxes.json`).
- **Reference corners** (`reference_corners.json`): from grey-level profiles across each riser edge, averaged along
  it: the bottom of the dark gap round the riser where there is one, else the middle of the step; checked against the
  plate's length / width (standard 15.5 / 11, gating 10.5 / 11, within 1 %). On 20261120_131042 (an oblique view
  through a plastic box) the corners found from the user's box match it and are taken as reference.
- Error of a box = the largest of its four corner errors, in mm.

Earlier tests with boxes simulated by me (always 3–12 px outside the riser) were misleading: **the user's boxes lie on
the edge, often inside it** (−38 to +41 px of the full photo, most within ±20 px). The 12-12 rule looks for the edge
from 3 px outside to 25 px inside the box line (photo reduced by 4: 12 px outside to 100 px inside on the full
photo), so a box drawn on or inside the edge can leave it out of the band.

## Why the 12-12 rule fails on these photos

It takes, near each box side, the **strongest** straight edge (median gradient along its whole length, any line within
±8° of the side). On these photos the riser edge is often a faint dark gap with a stronger edge beside it:

- the outer side of the gap round the riser (gap → bright back plate), twice as strong as riser → gap
  (20261103_112650: 0.2 mm);
- a substrate edge over the riser edge (20261205_043807: 1.2 mm, 20261205_223836: 0.44 mm);
- on a black plate with low contrast, a line slanting through the strong part of an edge (20260916_064705: 0.36 mm).

The four sides are found independently and their shape was not checked: quadrilaterals 5–10° from a rectangle were
shown as found (orange in the figures).

## The new rule (`alignment/riser_edges.py`)

Each box side is the user's guess of a riser edge:

1. profiles across the box line every 2 px; on each, the step **nearest the box line** within ±8 px (photo as
   analysed), either side of it, among the steps at least 0.3 x the strongest there;
2. the points of the step sense most of them share, RANSAC + least-squares line; again with ±4 px across that line;
3. corners = intersections; each line refined between its corners (±3 px), intersected again;
4. **the four lines must form a rectangle seen from above**: opposite sides parallel and corners square within 5°
   (perspective of a hand-held top view), else the box is refused with "the edges found do not form a rectangle".

The two-corner case (one box side off the photo) uses the same edges. The window and its texts are unchanged.

## Results (the user's 17 boxes, `results.md`)

| rule | ≤ 0.1 mm | ≤ 0.15 mm | median |
|---|---|---|---|
| 12-12: strongest edge in a band inside the box line | 4 / 17 | 7 / 17 | 0.19 mm |
| 12-14: step nearest the box line | 7 / 17 | 12 / 17 | 0.10 mm |

- Fixed: the substrate photos (043807 1.20 → 0.11 mm, 223836 0.44 → 0.11 mm), the dark gap (112650 0.20 → 0.10 mm),
  20261205_174005 (0.23 → 0.00 mm).
- Left (0.18–0.47 mm): 20260526_060615 and 20260916_064705, where the new lines lie on the other side of the dark band
  round the riser edge than the reference (see below); three of the seven boxes on 20261120_131042, drawn looser.
- About 0.3 s per box.

![20261205_043807: the user's box (red), 12-12 rule (orange), new rule (green); right: the corners zoomed](src/riser_box_snap_2026-12-14/figures/box_20261205_043807.png)

![20261103_112650: the 12-12 rule takes the outer side of the dark gap at the top (orange); the new rule the riser edge](src/riser_box_snap_2026-12-14/figures/box_20261103_112650.png)

Other figures: `figures/box_20261205_223836.png`, `figures/box_20260916_064705.png`.

## Also tried (left out)

- Keeping several candidate lines per side and choosing the four that best form a rectangle of the plate's length /
  width; a "riser-like inside" colour score; a score for how much of the line's length has its step there: none
  better than the 12-12 rule on these photos.
- Box corners as rough corners with a wider band (±12, ±16 px): worse (50 % ≤ 0.1 mm).
- Falling back to the 12-12 rule when the nearest edges do not form a rectangle: no difference on the user's boxes;
  left out.

## Tests

`tests/test_riser_edges.py` now uses six of these photos reduced by 4 (as analysed, `tests/data/riser_photos/`, 3.7 MB)
with the user's last box on each (`tests/data/riser_user_boxes.json`, made by `make_test_data.py`): corners within
0.15 mm; also a photo cut across the riser (two corners), a corner off the photo, a photo reduced first. The tests on
the synthetic photo and the oblique gating photo of 12-12 were dropped: those are not top views, and the user's input is
the reference. The photo-window tests use 20261205_174005 with the user's box.

## Open

- **Which side of the dark band is the riser edge** (ISSUES_OPEN #29): the band round the riser edge is 20–50 px wide
  on these photos (0.1–0.2 mm); the rule takes the step nearest the box, the reference its bottom. A human clicking the
  corners meets the same choice. To decide on a photo with known positions (devices found by the beam).
- A substrate over a riser edge (ISSUES_OPEN #26): both such photos now within 0.11 mm, but only because the user's
  box followed the riser edge, not the substrate's.
- The user guide screenshots of the finder (`devtools/guide_screenshots.py`) still use the 12-12 photos; regenerate
  them when the guide is next updated.
