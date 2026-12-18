# AlignmentTest — Photo-to-Beamline Alignment Verification & User Guide

This folder collects the real beamtime alignment test datasets (**KL135** and **AR4**) together with the beginner-friendly illustrated QuickAlignment UI user guide and quantitative verification reports.

## Contents

- **Illustrated User Guide & Test Report (PDF / Markdown)**:
  - Chinese: [`Photo_Alignment_User_Guide_and_Test_zh.pdf`](Photo_Alignment_User_Guide_and_Test_zh.pdf) · [`Photo_Alignment_User_Guide_and_Test_zh.md`](Photo_Alignment_User_Guide_and_Test_zh.md)
  - English: [`Photo_Alignment_User_Guide_and_Test_en.pdf`](Photo_Alignment_User_Guide_and_Test_en.pdf) · [`Photo_Alignment_User_Guide_and_Test_en.md`](Photo_Alignment_User_Guide_and_Test_en.md)
- **Test Data Folders**:
  - [`KL135/`](KL135/) — Standard Ta plate, cleaved bulk crystal (`KL135.json`, beamtime CSV `2026-11-28`, original plate & loadlock photos).
  - [`AR4/`](AR4/) — Gating plate, 9-layer RG/hBN micro-device (`AR4.pdf`, `PIX183PIY104.csv`, front plate photos, and `AR4_sample_config.json` containing both the front-photo and `AR4.pdf` top-down photo coordinates).
- **Figures & Script**:
  - [`figs/make_figs.py`](figs/make_figs.py) — Reproduces all UI walkthrough figures, photo overlays, `AR4_sample_config.json`, and diagnostic plots.
