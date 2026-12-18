"""Build the anonymized public photo-alignment walkthrough PDF (no user/sample names, photos, dates, or private paths)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
FIGS_DIR = Path(__file__).resolve().parent
PUBLIC_PDF = REPO_ROOT / "QuickAlignment" / "docs" / "pdf" / "QuickAlignment_photo_alignment_walkthrough_en.pdf"
PUBLIC_MD = FIGS_DIR / "public_walkthrough_en.md"

plt.rcParams.update({
    "font.sans-serif": ["DejaVu Sans"],
    "axes.edgecolor": "#445566",
    "axes.linewidth": 0.9,
    "figure.facecolor": "white",
})


def make_public_accuracy_fig() -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.35))

    # Left: anonymized 2D prediction error vs 300x300 um piezo FOV
    ax1.axhline(0, color="#999999", lw=0.8)
    ax1.axvline(0, color="#999999", lw=0.8)
    ax1.add_patch(Rectangle((-0.15, -0.15), 0.30, 0.30, facecolor="#e8f5e9", edgecolor="#2e7d32",
                            ls="--", lw=1.5, label="300x300 um piezo scan range"))
    ax1.add_patch(Rectangle((-0.50, -0.50), 1.00, 1.00, facecolor="none", edgecolor="#90a4ae",
                            ls=":", lw=1.2, label="+/-0.5 mm coarse search box"))

    pts = [
        (+0.015, -0.156, "#e53935", "o", 95, "Case B (micro-device, front photo): +0.015, -0.156 mm"),
        (+0.005, -0.262, "#00acc1", "*", 135, "Case B (micro-device, rotated top-down): +0.005, -0.262 mm"),
        (+0.423, -0.145, "#1e88e5", "s", 70, "Case B without SN offset correction: +0.423, -0.145 mm"),
        (-0.271, -0.151, "#8e24aa", "D", 80, "Case A (bulk crystal, on-beam H=0.525): -0.271, -0.151 mm"),
        (-0.541, -0.158, "#00897b", "X", 90, "Case A (bulk crystal, @ ZPS H~0.25): -0.541, -0.158 mm"),
    ]
    for dx, dy, col, mk, sz, lbl in pts:
        ax1.scatter([dx], [dy], color=col, marker=mk, s=sz, zorder=6, label=lbl)

    ax1.annotate("", xy=(0.045, -0.156), xytext=(0.39, -0.146),
                 arrowprops=dict(arrowstyle="-|>", color="#1e88e5", lw=1.5, ls="--"))
    ax1.text(0.22, -0.22, "-dSN correction", fontsize=7.5, color="#1e88e5", ha="center")

    ax1.set_xlim(-0.72, 0.72)
    ax1.set_ylim(-0.62, 0.48)
    ax1.set_aspect("equal")
    ax1.grid(True, linestyle=":", alpha=0.35)
    ax1.set_xlabel("Horizontal error du (mm, +u = -ST)", fontsize=9)
    ax1.set_ylabel("Vertical error dv (mm, +v = -SZ)", fontsize=9)
    ax1.set_title("(a) Photo Prediction Error vs. Piezo FOV", fontsize=10.3, fontweight="bold", color="#1a3a5c")
    ax1.legend(loc="upper left", fontsize=6.6, framealpha=0.92)

    # Right: anonymized dZPS vs dSN diagnostic
    dsn = np.linspace(-0.4, 0.65, 100)
    dzps_theory = np.sqrt(2) * dsn
    ax2.plot(dsn, dzps_theory, color="#1a3a5c", lw=2.2, label="Kinematic law: dZPS = sqrt(2) * dSN")
    ax2.fill_between(dsn, dzps_theory - 0.05, dzps_theory + 0.05, color="#dce6f0", alpha=0.6,
                     label="+/-0.05 mm ZPS focus band")
    ax2.axhline(0, color="#999999", lw=0.8)
    ax2.axvline(0, color="#999999", lw=0.8)

    ax2.scatter([0], [0], color="#2e7d32", s=85, zorder=6, label="Calibration analyzer focus (0, 0)")
    ax2.scatter([+0.406], [+0.538], color="#e53935", s=100, marker="o", zorder=7,
                label="Case B (micro-device): dSN=+0.406, dZPS=+0.538\n(on line, resid = -0.035 mm -> SN focus offset)")
    ax2.scatter([-0.241], [+0.046], color="#8e24aa", s=95, marker="D", zorder=7,
                label="Case A (bulk crystal): dSN=-0.241, dZPS=+0.046\n(off line -> real crystal H ~ 0.25 mm)")

    ax2.set_xlim(-0.38, 0.60)
    ax2.set_ylim(-0.45, 0.85)
    ax2.grid(True, linestyle=":", alpha=0.35)
    ax2.set_xlabel("dSN = SN_actual - SN_pred_af (mm)", fontsize=9)
    ax2.set_ylabel("dZPS = ZPS_actual - ZPS_cal_af (mm)", fontsize=9)
    ax2.set_title("(b) Analyzer-Focus Offset vs. Height H Error", fontsize=10.3, fontweight="bold", color="#1a3a5c")
    ax2.legend(loc="upper left", fontsize=6.9, framealpha=0.92)

    fig.tight_layout()
    fig.savefig(FIGS_DIR / "fig_public_accuracy_zps.png", dpi=175, bbox_inches="tight")
    plt.close(fig)


PUBLIC_MARKDOWN = """# QuickAlignment — Photo Alignment Walkthrough (Three Methods & Beamline Tips)

This quick-start guide walks first-time **QuickAlignment** users through creating a `sample config` (`.json`) file from plate photos using **all three photo registration methods**, locating targets on the **`Stage & Optics`** tab, and handling real-world focus (`SN` / `ZPS`) and vertical (`SZ`) offsets at the ANTARES beamline.

## 1. Starting QuickAlignment & Interface Overview

1. Double-click `QuickAlignment.pyw` (or run `python QuickAlignment/QuickAlignment.py`).
2. **Start-up dialog (Figure 1a)**: select the mounted plate (**Standard Ta plate**: `11.0 × 15.5 mm` riser; **Gating plate**: `11.0 × 10.5 mm` sample area above the ceramic contact block; or **Custom plate**) and the focusing optic (**Zone plate + OSA** or **Capillary**), then click **OK**. QuickAlignment automatically loads the newest calibration for that optic from `configs/`.
3. **`Samples` tab (Figure 1b)**: the left view shows the plate front view (tab up, red cross = back-plate centre `x = y = 0`), and the right panel lists samples and devices. Click **`From photo...`** to open the method selector (Figure 1c), which offers **three photo methods** for building your `sample config`.

![Figure 1: QuickAlignment start-up and entry UI. (a) Plate and optic chooser; (b) Samples tab — click From photo... to start and Save to write the sample config (.json); (c) the three photo registration methods.](fig_ui_startup_methods.png)

## 2. Creating a `sample config` File: Three Photo Methods

| Method | When to Use | Height `H` Input | Typical Use Case |
|---|---|---|---|
| **Method 1: `Top view`** | Single straight-on photo (phone or microscope top view; supports microscope device overlay) | Manual (e.g. `0.525 mm` Si wafer) | Standard / gating plates with known wafer thickness |
| **Method 2: `At an angle (3D)`** | Single oblique photo (UHV viewport or tilted phone photo; removes height parallax) | Manual (live parallax & 3D prism) | Angled viewport or phone photos |
| **Method 3: `Two chamber photos (measure H)`** | **Unknown height `H`** (e.g. freshly cleaved crystal in UHV; two viewport angles, no tab needed) | **Measured automatically** (2-view) | UHV cleaved bulk crystals |

### 2.1 Method 1: `Top view` (Straight-On Photo + Optional Microscope Devices)

1. Click **`Top view`** in Figure 1c, then **`Open photo...`** to load the plate photo.
2. **Automatic riser corner finder (Figure 2a)**: the *Find the riser corners* window opens automatically:
   - Drag on the photo to rotate the plate upright (tab up, edges parallel to the dashed lines; hold Shift for 15° steps).
   - Click **`Draw box`** and drag a rectangle just outside the four riser edges; on release, the four green corners are found automatically.
   - Zoom with the mouse wheel to verify, then click **`Use these corners`** (or **Cancel** to click corners 1-4 manually clockwise from top-left; if part of the riser is cut off, click *Riser not all on the photo?...* for two-corner + two-edge mode).
3. **Draw sample boxes and set height `H` (Figure 2b)**: check that the blue outline follows the plate on the right rectified view. Drag a box around each sample or substrate and set its name and height **`H`** (e.g. `0.525 mm` preset for a standard Si wafer).
4. **(Optional, for micro-devices) Register a microscope photo (Figure 2c)**: switch to **`Step 2: Devices (second photo)`**, choose the substrate, and click **`Open device photo...`**:
   - *Step 1*: click points A and B along the same straight feature on both photos to fix the rotation angle.
   - *Step 2*: click at least **2 matching feature pairs** (gold pad corners, paint dots) on both photos to fit scale and shift without distortion.
   - *Step 3*: click each device directly on the microscope photo; its plate `(x, y)` is added to the table.
5. Click **`Add to plate`**, verify that every row shows `ok` on the `Samples` tab, and click **`Save`** in the top toolbar to write your **`sample config` (`.json`)**.

![Figure 2: Method 1 (Top view) UI. (a) Auto riser corner finder (rotate upright -> Draw box -> Use these corners); (b) draw sample box on rectified plate and set H; (c) Step 2 microscope device registration (direction -> >=2 pairs -> click devices).](fig_ui_method1_topview.png)

### 2.2 Method 2: `At an angle (3D)` (Single Oblique Photo)
Use when the plate is photographed at an angle (e.g. through a UHV viewport or with a tilted phone). Because oblique views shift tall samples by `H * tan(theta)`, 3D calibration removes height parallax:

1. Choose **`At an angle (3D)`** in Figure 1c and open the photo.
2. Click the four riser corners **1-4** (`w = 5.0 mm`) on the photo.
3. Add at least **2 (ideally 4) off-riser corner pairs** at least `1.5 mm` below the riser top (back-plate corners `w = 1.1 mm`, riser-base inner corners, or neck junctions): click first on the photo, then on the matching grey circle on the right plate model (numbered **5, 6, ...**).
4. QuickAlignment fits a 7-DOF zoom-invariant physical camera (no EXIF needed, arbitrary zoom) and reports the residual (px rms) and camera tilt angle.
5. Draw sample boxes on the right view and enter **`H`**: editing `H` immediately removes parallax and draws a **green 3D sample prism** on the left photo (Figure 3). Click **`Add to plate`**, then **`Save`** on the `Samples` tab.

![Figure 3: Method 2 (At an angle 3D) UI. Four riser corners plus >=2 off-riser pairs (magenta 5, 6...) fit a 3D camera, correct height parallax live, and draw the 3D sample prism on the photo.](fig_ui_method2_3d.png)

### 2.3 Method 3: `Two chamber photos (measure H)` (Unknown Sample Height)
When a crystal is cleaved in UHV and its height `H` is unknown, take two viewport photos (free zoom, no top tab needed): **Photo 1 (near-front)** and **Photo 2 (oblique, manipulator turned 25°-45°)**.

1. Choose **`Two chamber photos (measure H)`** in Figure 1c.
2. **Step 1 — Photo 1 (Figure 4a)**: register the four riser corners (enable 3D pairs if tilted >10°) and draw a box around each crystal.
3. **Step 2 — Photo 2 (Figure 4b)**: open the oblique photo, click riser corners **1-4**, and pair ≥2 non-tab corners. A pink **epipolar height ruler (0-4 mm)** appears across the sample on Photo 2. **Click the cleaved top surface centre** to triangulate `H` jointly with Photo 1 and verify with the green 3D prism on both photos.
4. Click **`Add to plate`**, then **`Save`** on the `Samples` tab.

*Tip: You can also draw or type samples directly on the `Samples` tab (`Add sample / Add device`) and save `.json`; if `H` is unknown without a second photo, use `Set SN by eye` with the chamber camera reference line.*

![Figure 4: Method 3 (Two chamber photos) UI. (a) Step 1 near-front Photo 1 registration and sample box; (b) Step 2 oblique Photo 2 with pink epipolar height ruler triangulating unknown sample height H.](fig_ui_method3_dual.png)

### 2.4 Exact Clicking Order & 3D Solid/Dashed Line Legend (Common Questions)
Two visual details in 3D mode often puzzle first-time users (also shown directly in the 3D dialog legend and illustrated in Figure 5):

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

![Figure 5: (a) Exact clicking sequence between the left photo and right plate model (riser 1-4 -> 3D pairs 5a/5b -> drag sample box on right); (b) visual legend explaining blue solid vs. dashed back-plate outlines, magenta dot fit residuals, and why the green sample box shifts to true (x, y) while leaving a dashed H=0 reference box.](fig_ui_clicking_and_legend.png)

## 3. Finding the Sample at the Beamline (`Stage & Optics` Tab)

Click **`Samples placed -> Stage`** to open **`Stage & Optics`** (Figure 5):

1. **Read start positions (green box)**: lists `(ST, SZ, SN)` at `SRn = 120°`, `SRz = 0°`, `PIX = PIY = 150 μm` for every target at the analyzer focus.
2. **Go to target**: select a *Target*, enter the current stage motors, and click **`Bring target onto the beam`**:
   - Keeps the operator's current **`SN`** and computes the on-beam `ST / SZ` (piezo centred at `150 μm`) plus the refocused **`ZPS / CPS`** automatically.
   - Click **`Correct SN`** only if the sample is too far (>50 μm) from the analyzer focal plane.
3. **Close the loop once found**: after locating and focusing the target, enter the actual motors and `ZPS / CPS`, and click **`Fine tunings by ZPS/CPS`**. At `SRz = 0`, this corrects the plate seating offset (`plate_offset_v` in `SZ`), sample `x`, and exact height `H` so all remaining targets on the plate land within tens of microns.

![Figure 5: Stage & Optics tab UI showing start positions (green box), Bring target onto the beam, Correct SN, and Fine tunings by ZPS/CPS.](fig_ui_stage_tab.png)

## 4. Typical Beamline Accuracy & Focus (`SN` / `ZPS`) Diagnostics

Benchmarked on anonymized ANTARES Zone Plate (95 eV) beamtime cases—**Case A** (bulk cleaved crystal on a standard Ta plate, Method 2 3D photo) and **Case B** (10 μm gated micro-device on a gating plate, Method 1 front photo and ~15° rotated top-down photo)—photo-based alignment reliably hits the target within the piezo or small coarse-scan range (Figure 6):

| Anonymized Benchmark Case | Method | Horizontal Residual `|ΔST|` | Vertical Residual `|ΔSZ|` | `|ΔZPS|` | Outcome |
|---|---|---|---|---|---|
| **Case A (bulk crystal, standard plate)** | Method 2 (3D) | `0.27 mm` (`H=0.525`) | `0.15 mm` | `0.05 mm` (at true `H~0.25`) | Direct hit on cleaved crystal |
| **Case B (micro-device, front photo)** | Method 1 (Top view) | **`0.019-0.049 mm`** | **`0.156 mm`** (`0.058 mm` vs same-plate cal) | **`0.035 mm`** | Inside `300 × 300 μm` piezo FOV |
| **Case B (micro-device, rotated top-down)** | Method 1 (Top view) | **`0.012-0.041 mm`** | `0.262 mm` | **`0.031 mm`** | Small `SZ` scan to device |

### Practical Troubleshooting Cheat Sheet (At the Beamline)

| Observation (Measured - Predicted) | Physical Cause | Recommended Action |
|---|---|---|
| `ΔSN ≠ 0` and **`ΔZPS ≈ +√2 ΔSN`**, `ΔST ≈ -ΔSN` | **Operator's visual analyzer focus (`SN`) is offset**; sample height `H` is accurate | Use **`Bring target onto the beam`** (keeps `SN`, compensates `ST` and `ZPS`), or click **`Correct SN`** |
| `ΔSN ≠ 0` while **`ΔZPS ≈ 0`** | **Sample height `H` differs from default** (`H_true ≈ H_cfg + ΔSN`) | Update `H` (or run **`Fine tunings by ZPS/CPS`**) so `SRz` rotations stay in focus |
| `ΔSZ` of `0.06-0.25 mm` with small `ΔST / ΔZPS` | Normal mechanical plate-seating repeatability (`plate_offset_v`) | Click **`Fine tunings by ZPS/CPS`** once any feature is found to correct the whole plate in `SZ` |

![Figure 6: Anonymized beamline accuracy benchmark. (a) 2D photo prediction errors vs. the 300x300 um piezo scan range; (b) dZPS vs dSN diagnostic separating an operator analyzer-focus offset (lying on the sqrt(2) line) from a sample height H difference (dZPS near zero).](fig_public_accuracy_zps.png)
"""


def main() -> None:
    make_public_accuracy_fig()
    PUBLIC_MD.write_text(PUBLIC_MARKDOWN, encoding="utf-8")
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "docs/reports/src/memo_to_pdf.py"), str(PUBLIC_MD), str(PUBLIC_PDF)],
        check=True,
    )
    print("Built sanitized public PDF:", PUBLIC_PDF)


if __name__ == "__main__":
    main()
