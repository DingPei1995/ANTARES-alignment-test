# QuickAlignment Photo Alignment User Guide & Beamline Verification (KL135 & AR4)

This guide is written for first-time **QuickAlignment** users and beamline staff. Sections 1-3 walk through the actual graphical interface step by step, showing how to create a `sample config` (`.json`) file with **all three photo methods** and locate a sample on the `Stage & Optics` tab. Sections 4-6 verify the workflow on two real beamtime datasets—**KL135** (cleaved bulk crystal) and **AR4** (nine-layer rhombohedral graphene/hBN micro-device, tested with both the front plate photo and the rotated top-down photo from `AR4.pdf`)—including quantitative analysis of the **analyzer-focus (`SN`) offset**, **`ZPS` shift**, **`ZPZ` history**, and **`SZ` residual**.

## 1. Starting QuickAlignment & Interface Overview

1. Double-click `QuickAlignment.pyw` (or run `python QuickAlignment/QuickAlignment.py`).
2. **Start-up dialog (Figure 1a)**: select the mounted plate (**Standard Ta plate**: `11.0 × 15.5 mm` riser; **Gating plate**: `11.0 × 10.5 mm` sample area above the ceramic contact block; or **Custom plate**) and the focusing optic (**Zone plate + OSA** or **Capillary**), then click **OK**. QuickAlignment automatically loads the newest calibration for that optic from `configs/` (shown in the toolbar).
3. **`Samples` tab (Figure 1b)**: the left panel shows the plate front view (tab up, red cross = back-plate centre `x = y = 0`), and the right panel lists the samples and devices. Click **`From photo...`** to open the method chooser (Figure 1c), which offers **three photo methods** to create your `sample config`.

![Figure 1: QuickAlignment start-up and entry UI. (a) Start-up plate and optic chooser; (b) Samples tab — click From photo... to start and Save to write the sample config (.json); (c) the three photo registration methods.](figs/fig_ui_startup_methods.png)

## 2. Three Photo Methods to Create a `sample config` (Step by Step)

| Method | When to Use | Height `H` Input | Example Case |
|---|---|---|---|
| **Method 1: `Top view`** | Single straight-on photo (phone/microscope top view; supports microscope device overlay) | Manual (e.g. `0.525 mm` Si wafer) | **AR4** (front photo & `AR4.pdf` top-down) |
| **Method 2: `At an angle (3D)`** | Single oblique photo (UHV viewport or tilted phone photo; removes height parallax) | Manual (live parallax & 3D prism) | **KL135** (`KL135.json`) |
| **Method 3: `Two chamber photos (measure H)`** | **Unknown height `H`** (e.g. cleaved crystal in UHV; two viewport angles, no tab needed) | **Measured automatically** (2-view) | UHV cleaved crystals |

### 2.1 Method 1: `Top view` (Straight-On Plate Photo + Optional Microscope Devices)
Best for straight-on photos such as `AR4/20261214_120938.JPG` or a slide photo such as the top-left view in `AR4.pdf`:

1. Click **`Top view`** in Figure 1c, then **`Open photo...`** to load the plate photo.
2. **Automatic riser corner finder (Figure 2a)**: the *Find the riser corners* window opens automatically:
   - Drag on the photo to rotate the plate upright (tab up, edges parallel to dashed lines; hold Shift for 15° steps).
   - Click **`Draw box`** and drag a rectangle just outside the four riser edges; on release, the four green corners are detected automatically.
   - Zoom with the mouse wheel to verify, then click **`Use these corners`** (or **Cancel** to click corners 1-4 manually clockwise from top-left; if part of the riser is cropped out, click *Riser not all on the photo?...* for two-corner + two-edge mode).
3. **Draw sample boxes and set height `H` (Figure 2b)**: check that the blue outline follows the plate on the right rectified view. Drag a box around each sample/substrate and enter its name and height **`H`** (e.g. `0.525 mm` preset for a standard Si wafer).
4. **(Optional, for micro-devices) Register a microscope photo (Figure 2c)**: open **`Step 2: Devices (second photo)`**, pick the substrate, and click **`Open device photo...`** (e.g. `×5 / ×10` view from `AR4.pdf`):
   - *Step 1*: click points A and B along the same straight feature on both photos to fix the rotation angle.
   - *Step 2*: click at least **2 matching feature pairs** (gold pad corners, paint dots) on both photos to fit scale and shift without distortion.
   - *Step 3*: click each device directly on the microscope photo; its plate `(x, y)` appears in the table.
5. Click **`Add to plate`**, verify all rows show `ok` on the `Samples` tab, and click **`Save`** in the top toolbar to write your **`sample config` (`.json`)**.

![Figure 2: Method 1 (Top view) UI. (a) Auto riser corner finder (rotate upright -> Draw box -> Use these corners); (b) draw sample box on rectified plate and set H; (c) Step 2 microscope device registration (direction -> >=2 pairs -> click devices).](figs/fig_ui_method1_topview.png)

### 2.2 Method 2: `At an angle (3D)` (Single Oblique Photo)
Use when the plate is photographed at an angle (e.g. through a UHV viewport or tilted phone, as in **KL135**). Because oblique views shift tall samples by `H * tan(theta)`, 3D calibration removes height parallax:

1. Choose **`At an angle (3D)`** in Figure 1c and open the photo.
2. Click the four riser corners **1-4** (`w = 5.0 mm`) on the photo.
3. Add at least **2 (ideally 4) off-riser corner pairs** at least `1.5 mm` below the riser top (back-plate corners `w = 1.1 mm`, riser-base inner corners, or neck junctions): click first on the photo, then on the matching grey circle on the right plate model (numbered **5, 6, ...**).
4. QuickAlignment fits a 7-DOF zoom-invariant physical camera and displays the residual (px rms) and camera tilt angle.
5. Draw sample boxes on the right view and enter **`H`**: editing `H` immediately removes parallax and overlays a **green 3D sample prism** on the left photo (Figure 3). Click **`Add to plate`**, then **`Save`** on the `Samples` tab.

![Figure 3: Method 2 (At an angle 3D) UI. Four riser corners plus >=2 off-riser pairs (magenta 5, 6...) fit a 3D camera, correct height parallax live, and draw the 3D sample prism on the photo.](figs/fig_ui_method2_3d.png)

### 2.3 Method 3: `Two chamber photos (measure H)` (Unknown Sample Height)
When a crystal is cleaved in UHV and its height `H` is unknown, take two viewport photos (free zoom, no top tab needed): **Photo 1 (near-front)** and **Photo 2 (oblique, manipulator turned 25°-45°)**.

1. Choose **`Two chamber photos (measure H)`** in Figure 1c.
2. **Step 1 — Photo 1 (Figure 4a)**: register the four riser corners (enable 3D pairs if tilted >10°) and draw a box around each crystal.
3. **Step 2 — Photo 2 (Figure 4b)**: open the oblique photo, click riser corners **1-4**, and pair ≥2 non-tab corners. A pink **epipolar height ruler (0-4 mm)** appears across the sample on Photo 2. **Click the cleaved top surface centre** to triangulate `H` jointly with Photo 1 (e.g. `H = 1.858 mm`) and verify with the green 3D prism on both photos.
4. Click **`Add to plate`**, then **`Save`** on the `Samples` tab.

*Note: You can also draw or type samples directly on the `Samples` tab (`Add sample / Add device`) and save `.json`; if `H` is unknown without a second photo, use `Set SN by eye` with the chamber camera reference line.*

![Figure 4: Method 3 (Two chamber photos) UI. (a) Step 1 near-front Photo 1 registration and sample box; (b) Step 2 oblique Photo 2 with pink epipolar height ruler triangulating unknown sample height H.](figs/fig_ui_method3_dual.png)

### 2.4 Exact Clicking Order & 3D Solid/Dashed Line Legend (Common Questions)
Two visual details in 3D mode often puzzle first-time users (now also shown directly in the 3D dialog legend and illustrated in Figure 5):

1. **Exact clicking order (left photo vs. right model)**:
   - **Clicks `1 -> 2 -> 3 -> 4` (riser corners)**: watch the red corner marker on the right model, and click those 4 corners clockwise on the **left photo** (`w = 5.0 mm`).
   - **3D reference pairs (`5a -> 5b`, `6a -> 6b`, ...)**: for each pair, click **first on the left photo (`5a`)** and **then on the matching grey circle on the right plate model (`5b`)**.
   - **Drawing sample boxes**: once registered, drag a box around the sample's visible top surface on the **right rectified view**.
2. **Back-plate blue solid vs. dashed outlines & why draggable magenta dots (`5, 6...`) may not sit on the blue corner**:
   - **Dark blue SOLID** = back-plate **TOP face (`w = 1.1 mm`)**; **light blue DASHED** = back-plate **BOTTOM face (`w = 0.0 mm`)**. Always click pairs `5, 6...` on the **top face (solid)**, not the lower outer silhouette.
   - Each draggable magenta dot stays at your **exact clicked pixel**, whereas the dark blue outline is the **7-DOF physical camera least-squares reprojection**. A few pixels of offset is normal fit residual; a large gap usually means a point was clicked on the bottom (`0 mm`) edge instead of the top (`1.1 mm`) face.
3. **Why the green sample box jumps after you draw it and shows an extra dashed box**:
   - The right view is rectified at the riser top (`H = 0`). When 3D mode is active, releasing the mouse immediately removes viewing parallax for your entered height `H`:
     - **Green SOLID box** = the sample's **TRUE `(x, y)` plate position** (right view) / **sample top at height `H`** (left 3D prism).
     - **Grey / light DASHED box** = where you originally dragged (**apparent `H = 0` projection** on the right view / **prism base on the riser** on the left photo). It is a reference overlay, not a duplicate sample.

![Figure 5: (a) Exact clicking sequence between the left photo and right plate model (riser 1-4 -> 3D pairs 5a/5b -> drag sample box on right); (b) visual legend explaining blue solid vs. dashed back-plate outlines, magenta dot fit residuals, and why the green sample box shifts to true (x, y) while leaving a dashed H=0 reference box.](figs/fig_ui_clicking_and_legend.png)

## 3. Finding the Sample at the Beamline (`Stage & Optics` Tab)

Click **`Samples placed -> Stage`** to open **`Stage & Optics`** (Figure 5):

1. **Read start positions (green box)**: lists `(ST, SZ, SN)` at `SRn = 120°`, `SRz = 0°`, `PIX = PIY = 150 μm` for every target at the analyzer focus.
2. **Go to target**: select a *Target*, enter the current stage motors, and click **`Bring target onto the beam`**:
   - Keeps the operator's current **`SN`** and computes the on-beam `ST / SZ` (piezo centred at `150 μm`) plus the refocused **`ZPS / CPS`** automatically.
   - Click **`Correct SN`** only if the sample is too far (>50 μm) from the analyzer focal plane.
3. **Close the loop once found**: after locating and focusing the target, enter the actual motors and `ZPS / CPS`, and click **`Fine tunings by ZPS/CPS`**. At `SRz = 0`, this corrects the plate seating offset (`plate_offset_v` in `SZ`), sample `x`, and exact height `H` so all remaining targets on the plate land within tens of microns.

![Figure 5: Stage & Optics tab UI showing start positions (green box), Bring target onto the beam, Correct SN, and Fine tunings by ZPS/CPS.](figs/fig_ui_stage_tab.png)

## 4. Beamline Test 1: KL135 (Standard Plate, Method 2 3D Photo)

- **Sample config**: `AlignmentTest/KL135/KL135.json` (Method 2 3D registration of `001_plate_20261128_123509.JPG`), target **`S1`** (`u = 1.924 mm, v = 3.806 mm, H = 0.525 mm`).
- **Measured motors** (2026-11-28 14:16:40, Zone Plate 95 eV, `ZPZ = 23.5100 mm`, `ZPX = 0.4662 mm`):
  `ST = -2.5032 mm`, `SZ = 37.4260 mm`, `SN = -0.6709 mm`, `SRn = 120.001°`, `SRz = 0.001°`, `PIX = 290 μm`, `PIY = 60 μm`, `ZPS = 53.9391 mm`.
- **Against closest calibration `2026-11-27 ZP`** (`ST0 = -0.9464`, `SZ0 = 41.1557`, `SN_f = -1.0517`, `ZPS_af = 53.8927`):
  - **Using `H = 0.525` + actual `SN`**: predicted `(ST, SZ, ZPS) = (-2.7716, 37.2755, 53.5517)` → residual **`ΔST = +0.268 mm`, `ΔSZ = +0.151 mm`** (2D error `0.31 mm`).
  - **Using actual `SN + ZPS`**: `ZPS = 53.939` sits right at analyzer focus (`+0.046 mm`), showing true crystal height **`H_eff = 0.253 mm`** (`0.27 mm` thinner than default); predicted `(ST, SZ) = (-3.0423, 37.2679)` → **`ΔST = +0.539 mm`, `ΔSZ = +0.158 mm`**.
- **Result**: back-projected measured positions land squarely on the upper cleaved crystal (Figure 6b).

![Figure 6: KL135 beamline verification. (a) Method 2 3D photo registration; (b) zoom on upper cleaved crystal showing all measured points hitting the crystal; (c) post-loadlock photo and numeric summary.](figs/fig_kl135_test.png)

## 5. Beamline Test 2: AR4 (Gating Plate, Front Photo & PDF Top-Down Photo)

- **Sample & measurement**: nine-layer RG/hBN gated micro-device (`H = 0.525 mm` Si wafer, Gating plate). Measured in `AlignmentTest/AR4/PIX183PIY104.csv` (2026-12-14 13:01:47, 95 eV, SPEM map `PIX 180-220`, `PIY 70-105`, device at filename **`PIX = 183 μm, PIY = 104 μm`**):
  `ST = -1.6528 mm`, `SZ = 38.4730 mm`, `SN = +0.2004 mm`, `SRn = 120.002°`, `SRz = 0.002°`, `ZPS = 54.0797 mm`, `ZPZ = 23.3612 mm`, `ZPX = 0.3551 mm`.
- **Two photo sources tested (saved in `AlignmentTest/AR4/AR4_sample_config.json`)**:
  1. **Front plate photo (`20261214_120938.JPG`, ~85 px/mm, Method 1 Top view)**: cross-referenced with `AR4.pdf` microscope maps (`×5-×100`), device at **`u = 0.582 mm, v = 2.443 mm`** (8-point 3D parallax check confirms `Δv = -5 μm`).
  2. **Rotated top-down slide photo (`AR4.pdf` page 2 top-left, ~15° rotated, ~41 px/mm, Method 1 Top view)**: gives **`u = 0.592 mm, v = 2.549 mm`**, agreeing with the front photo within `Δu = +10 μm, Δv = +106 μm`.
- **Against closest calibration `2026-12-03 ZP`** (`ST0 = -0.6107`, `SZ0 = 40.7898`, `SN_f = -0.7954`, `ZPS_af = 53.5414`, including `plate_tilt_u = -0.263°, plate_tilt_v = +1.595°`):

| Photo Source | Estimation Mode | Predicted `(ST, SZ)` (actual PIX/PIY) | Measured `(ST, SZ)` | **Residual `ΔST`** | **Residual `ΔSZ`** | `ΔZPS` |
|---|---|---|---|---|---|---|
| **Front photo (`120938.JPG`)** | Actual `SN` + `H=0.525` | `(-1.6336, 38.3163)` | `(-1.6528, 38.4730)` | **`-0.019 mm`** (`-19 μm`) | **`+0.157 mm`** (`+157 μm`) | `-0.035 mm` |
| **Front photo (`120938.JPG`)** | Actual `SN + ZPS` (`H_eff=0.555`) | `(-1.6042, 38.3171)` | `(-1.6528, 38.4730)` | **`-0.049 mm`** (`-49 μm`) | **`+0.156 mm`** (`+156 μm`) | `0` |
| **`AR4.pdf` top-left photo** | Actual `SN` + `H=0.525` | `(-1.6409, 38.2105)` | `(-1.6528, 38.4730)` | **`-0.012 mm`** (`-12 μm`) | **`+0.263 mm`** (`+263 μm`) | `-0.031 mm` |
| **`AR4.pdf` top-left photo** | Actual `SN + ZPS` (`H_eff=0.555`) | `(-1.6114, 38.2113)` | `(-1.6528, 38.4730)` | **`-0.041 mm`** (`-41 μm`) | **`+0.262 mm`** (`+262 μm`) | `0` |

![Figure 7: AR4 verification with both front photo and AR4.pdf top-down photo. (a) Front photo registration; (b) AR4.pdf top-left rotated photo registration and measured hit; (c) optical microscope map from AR4.pdf; (d) zoomed overlay showing both photo picks hitting the device junction and actual on-beam position landing inside the 300x300 um piezo FOV.](figs/fig_ar4_test.png)

## 6. Diagnostic Breakdown (ZPS, ZPZ, Tilt, and SZ Residual)

1. **Colleague's analyzer-focus offset explains `ZPS` quantitatively (Figure 8b)**:
   - Ideal focus for AR4 was `SN = -0.205 mm, ZPS = 53.541 mm`, whereas the operator set `SN = +0.200 mm` (**`ΔSN = +0.406 mm`**).
   - Under 45° beam geometry, this shifts the surface `+√2 ΔSN = +0.574 mm` downstream, predicting `ZPS = 54.115 mm` (measured `54.080 mm`, residual **`-35 μm`**) and compensating `ST` by `-0.406 mm` (residual **`-19 μm`**).
2. **`ZPZ` check and true source of the `+0.156 mm` `SZ` residual**:
   - `ZPZ` moved from `23.51` to `23.36 mm` (`ZPX 0.47 -> 0.36 mm`) on **2026-12-01** and did **not** move between `2026-12-01`, `2026-12-03`, and `2026-12-14` (`AR4`: `ZPZ = 23.3612 mm`).
   - Plate tilt (`plate_tilt_v = +1.595°`) is already included in the model: it improves `ST` by `+63 μm` on AR4, but shifts `SZ` by only `+16 μm` (`H sin 1.6°`), and 3D photo parallax in `v` is only `-5 μm`.
   - Using the **gating-plate `2026-12-01` calibration** (`sz0 = 40.8881`, same `ZPZ = 23.36`), AR4's `SZ` residual is only **`+58 μm`**. The extra `+98 μm` against `2026-12-03` (`sz0 = 40.7898`, single-point standard-plate calibration) comes from `sz0` calibration offset plus normal plate-seating repeatability (`~0.06-0.15 mm`), which **`Fine tunings by ZPS/CPS`** removes in one click.

![Figure 8: (a) 2D prediction error for KL135, AR4 front photo, and AR4 PDF top-down photo vs. the 300x300 um piezo scan window; (b) dZPS vs dSN diagnostic separating AR4's analyzer-focus offset (on the sqrt(2) line) from KL135's crystal height difference.](figs/fig_accuracy_zps_zpz.png)
