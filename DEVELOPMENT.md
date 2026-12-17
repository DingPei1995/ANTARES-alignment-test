# Development of QuickAlignment (private repository)

This repository, DingPei1995/ANTARES-quickalignment (private), is where QuickAlignment, RealSampleCalibration,
the Agent and OpticsGeometry are developed. The public repository DingPei1995/ANTARES-stage-alignment holds only
their user-facing part (programs, shared code, configurations, guides) and is updated from here.

## The two repositories

| | here (private) | ANTARES-stage-alignment (public) |
|---|---|---|
| programs, `src/`, `configs/`, guides | yes | yes (copied from here) |
| `tests/`, `devtools/`, `docs/reports/` (reports, memos, issue lists), `docs/alignment_procedure/`, `docs/rotation_formula/`, `OpticsGeometry/`, `CLAUDE.md`, this file | yes | no |

The published paths are the list `PUBLIC` of `devtools/publish_public.py`. To publish, with a checkout of the public
repository next to this one (`../ANTARES-stage-alignment`):

```bash
python devtools/publish_public.py --check     # what would change
python devtools/publish_public.py             # copy / delete there; then commit and push there
```

It refuses to run while a public Markdown file links to a path that is not published (a memo, a test, a tool);
`tests/test_publish.py` makes the same check. ANTARES-srv copies the code and the configurations from the public
repository (its `devtools/sync_upstream.py`): publish first, then sync it.

## Tests, tools, reports

- Tests: `python -m pytest` (Qt tests run offscreen). Test photo of the gating plate: `tests/data/gating_plate_photo.jpg`
  (SampleA); riser photos: `tests/data/riser_photos/`.
- Agent: `python -m quickalignment.agent.catalog --write` after every change to the tools, the API or the workflow
  (`tests/test_catalog.py` fails while `src/quickalignment/agent/API.md` is out of date); tests: `tests/test_agent.py`.
- Guides: the screenshots are made by `python devtools/guide_screenshots.py`, the PDFs by
  `python devtools/build_guides.py` (needs pandoc and Playwright with Chromium). Sources: `QuickAlignment/docs/USER_GUIDE_*.md`,
  `RealSampleCalibration/docs/STAFF_GUIDE_*.md`.
- Geometry figure of `QuickAlignment/README.md`: `python devtools/draw_geometry.py`.
- Reports and memos: `docs/reports/` (rules in `CLAUDE.md`), e.g. the beamline reports of 2026-11-14 (capillary
  real-sample calibration), 2026-11-15 (zone plate, SRz axis) and 2026-11-29 (SRz / SN drift) the guides refer to.
- `OpticsGeometry/`: 3-D geometry of the zone plate and the capillary (separate tool, not used by the programs).
