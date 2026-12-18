"""Generate all UI walkthrough and alignment verification figures for AlignmentTest/."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from PIL import Image
import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[2]
TEST_DIR = REPO_ROOT / "AlignmentTest"
OUT_DIR = Path(__file__).resolve().parent
GUIDE_IMG = REPO_ROOT / "QuickAlignment" / "docs" / "images" / "guide"
sys.path.insert(0, str(REPO_ROOT / "src"))

from quickalignment.alignment.photo import apply_homography, corner_points, homography
from quickalignment.core.calibration import CalibrationStore
from quickalignment.core.geometry import PLATES
from quickalignment.core.stage import MotorPositions, StageModel, Y_HAT

plt.rcParams.update({
    "font.sans-serif": ["DejaVu Sans"],
    "axes.edgecolor": "#445566",
    "axes.linewidth": 0.9,
    "figure.facecolor": "white",
})


def load_csv(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) >= 2:
                out[row[0]] = row[1]
    return out


def load_rgb(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"))


def make_ui_composites():
    # 1. Startup + Samples tab + 3-method question dialog
    fig, axes = plt.subplots(1, 3, figsize=(12.4, 3.85), gridspec_kw={"width_ratios": [0.85, 1.35, 0.95]})
    for ax, fname, title in zip(
        axes,
        ["setup_dialog.png", "samples_tab.png", "photo_question.png"],
        [
            "(a) Step 0: Start-up\nChoose Plate Type & Optic",
            "(b) Samples Tab\nClick 'From photo...' to Start",
            "(c) Choose 1 of 3 Photo Methods\n(Top View / 3D Angle / Two Photos)",
        ],
    ):
        ax.imshow(load_rgb(GUIDE_IMG / fname))
        ax.set_title(title, fontsize=9.4, fontweight="bold", color="#1a3a5c", pad=6)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig_ui_startup_methods.png", dpi=170, bbox_inches="tight")
    plt.close(fig)

    # 2. Method 1: Top view (auto riser box -> draw sample box -> Tab 2 microscope devices)
    fig, axes = plt.subplots(1, 3, figsize=(12.4, 4.05))
    for ax, fname, title in zip(
        axes,
        ["photo_find_riser.png", "photo_dialog.png", "photo_devices.png"],
        [
            "(a) 1a. Auto Riser Corner Finder\nRotate Upright -> Draw Box -> Use Corners",
            "(b) 1b. Draw Sample Box & Set H\nCheck Blue Outline -> Add to Plate",
            "(c) 1c. Tab 2: Microscope Devices (Optional)\nDirection -> >=2 Pairs -> Click Devices",
        ],
    ):
        ax.imshow(load_rgb(GUIDE_IMG / fname))
        ax.set_title(title, fontsize=8.8, fontweight="bold", color="#1a3a5c", pad=6)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig_ui_method1_topview.png", dpi=170, bbox_inches="tight")
    plt.close(fig)

    # 3. Method 2: At an angle (3D)
    fig, ax = plt.subplots(1, 1, figsize=(10.0, 5.1))
    ax.imshow(load_rgb(GUIDE_IMG / "photo_angle.png"))
    ax.set_title(
        "Method 2 UI: At an Angle (3D) — 4 Riser Corners + >=2 Off-Riser Pairs -> Live Height Parallax & 3D Prism",
        fontsize=9.6, fontweight="bold", color="#1a3a5c", pad=6,
    )
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig_ui_method2_3d.png", dpi=170, bbox_inches="tight")
    plt.close(fig)

    # 4. Method 3: Two chamber photos (measure H)
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.4))
    for ax, fname, title in zip(
        axes,
        ["photo_dual_step1.png", "photo_dual_step2.png"],
        [
            "(a) Step 1: Near-Front Photo 1\nRegister Plate & Draw Sample Box",
            "(b) Step 2: Oblique Photo 2\nClick Sample Top on Pink Height Ruler -> Measure H",
        ],
    ):
        ax.imshow(load_rgb(GUIDE_IMG / fname))
        ax.set_title(title, fontsize=9.2, fontweight="bold", color="#1a3a5c", pad=6)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig_ui_method3_dual.png", dpi=170, bbox_inches="tight")
    plt.close(fig)

    # 5. Stage & Optics tab
    fig, ax = plt.subplots(1, 1, figsize=(10.2, 5.2))
    ax.imshow(load_rgb(GUIDE_IMG / "stage_tab.png"))
    ax.set_title(
        "Stage & Optics Tab: Start Positions (Green Box), 'Bring target onto the beam', & 'Fine tunings by ZPS/CPS'",
        fontsize=9.6, fontweight="bold", color="#1a3a5c", pad=6,
    )
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig_ui_stage_tab.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def compute_cases():
    store = CalibrationStore(REPO_ROOT / "configs")
    recs = {r.path.name: r for r in store.records()}

    # --- Case 1: KL135 ---
    kl_json = json.loads((TEST_DIR / "KL135/KL135.json").read_text(encoding="utf-8"))
    s1 = kl_json["layout"]["samples"][0]
    kl_plate = PLATES[kl_json["layout"]["plate_type"]]
    kl_u, kl_v, kl_h = s1["u"], s1["v"], s1["height"]
    kl_w = kl_plate.total_thickness + kl_h

    kl_meta = load_csv(
        TEST_DIR / "KL135/KL135_2026-11-28_14-16-40_KL135_2026-11-28_14-16-40.nxs 2_metadata.csv"
    )
    kl_m = MotorPositions(
        st=float(kl_meta["Motor.roughY"]),
        sz=float(kl_meta["Motor.roughX"]),
        sn=float(kl_meta["Motor.focus"]),
        srn=float(kl_meta["Motor.SRn"]),
        srz=float(kl_meta["Motor.SRz"]),
        pix=float(kl_meta["Motor.fine_x"]),
        piy=float(kl_meta["Motor.fine_y"]),
    )
    kl_zps = float(kl_meta["Motor.ZP_ZS"])

    rec27 = recs["calibration_2026-11-27_215418_zone_plate.json"]
    mod27 = StageModel(rec27.config_for(kl_plate.key), kl_plate)
    zps_af_27 = rec27.optics.position_for_focus(mod27, 0.0)
    kl_pred_af = mod27.motors_for_target(kl_u, kl_v, kl_w, srn=120.0, srz=0.0)
    kl_y_act = (kl_zps - zps_af_27) * rec27.optics.optic_sign
    kl_opt_uvw = mod27.lab_to_plate(kl_m, kl_y_act * Y_HAT)
    kl_hit_uvw = mod27.lab_to_plate(kl_m, mod27.beam_hit(kl_m, kl_w))

    rec03 = recs["calibration_2026-12-03_120714_zone_plate.json"]
    mod03_std = StageModel(rec03.config_for(kl_plate.key), kl_plate)
    zps_af_03_std = rec03.optics.position_for_focus(mod03_std, 0.0)
    kl_opt_uvw_03 = mod03_std.lab_to_plate(kl_m, (kl_zps - zps_af_03_std) * rec03.optics.optic_sign * Y_HAT)

    # --- Case 2: AR4 (Front photo + PDF top-down photo) ---
    ar_plate = PLATES["gating"]
    ar_plate_corners = [pt for _, pt in corner_points(ar_plate)]

    # 2a) Front photo: 20261214_120938.JPG
    ar_front_corners = [(445.0, 224.0), (1372.0, 236.0), (1362.0, 1132.0), (435.0, 1122.0)]
    H_front_p2pl = homography(ar_front_corners, ar_plate_corners)
    H_front_pl2p = np.linalg.inv(H_front_p2pl)
    ar_u, ar_v = apply_homography(H_front_p2pl, [[953.0, 684.0]])[0]

    # 2b) Top-down photo from AR4.pdf page 2 top-left (300 dpi crop (0, 0.04h, 0.30w, 0.64h))
    ar_pdf_corners = [(304.0, 533.0), (733.0, 402.0), (861.0, 821.0), (432.0, 952.0)]
    H_pdf_p2pl = homography(ar_pdf_corners, ar_plate_corners)
    H_pdf_pl2p = np.linalg.inv(H_pdf_p2pl)
    ar_u_pdf, ar_v_pdf = apply_homography(H_pdf_p2pl, [[605.0, 668.0]])[0]

    ar_h = 0.525
    ar_w = ar_plate.total_thickness + ar_h
    ar_meta = load_csv(TEST_DIR / "AR4/PIX183PIY104.csv")
    ar_m = MotorPositions(
        st=float(ar_meta["Motor.roughY"]),
        sz=float(ar_meta["Motor.roughX"]),
        sn=float(ar_meta["Motor.focus"]),
        srn=float(ar_meta["Motor.SRn"]),
        srz=float(ar_meta["Motor.SRz"]),
        pix=183.0,
        piy=104.0,
    )
    ar_zps = float(ar_meta["Motor.ZP_ZS"])

    mod03_gat = StageModel(rec03.config_for(ar_plate.key), ar_plate)
    zps_af_03 = rec03.optics.position_for_focus(mod03_gat, 0.0)
    ar_pred_af = mod03_gat.motors_for_target(ar_u, ar_v, ar_w, srn=120.0, srz=0.0)
    ar_hit_uvw = mod03_gat.lab_to_plate(ar_m, mod03_gat.beam_hit(ar_m, ar_w))
    ar_af_uvw = mod03_gat.lab_to_plate(ar_m, np.zeros(3))
    ar_y_act = (ar_zps - zps_af_03) * rec03.optics.optic_sign
    ar_opt_uvw = mod03_gat.lab_to_plate(ar_m, ar_y_act * Y_HAT)

    # Save a valid QuickAlignment sample config JSON for AR4
    ar_session = {
        "layout": {
            "frame": "plate frame, front view with the tab up: origin = centre of the back plate, +u right, +v up, mm; at SRn=120, SRz=0 a point comes onto the beam at ST = ST0 - u, SZ = SZ0 - v, SN = SN_f + H",
            "plate_type": "gating",
            "plate_offset_v": 0.0,
            "samples": [
                {
                    "name": "AR4_front",
                    "u": round(float(ar_u), 3),
                    "v": round(float(ar_v), 3),
                    "length": 0.1,
                    "width": 0.1,
                    "height": 0.525,
                    "devices": [],
                    "sn_checked": None,
                },
                {
                    "name": "AR4_pdf_topview",
                    "u": round(float(ar_u_pdf), 3),
                    "v": round(float(ar_v_pdf), 3),
                    "length": 0.1,
                    "width": 0.1,
                    "height": 0.525,
                    "devices": [],
                    "sn_checked": None,
                },
            ],
        },
        "motors": {
            "st": ar_m.st, "sn": ar_m.sn, "sz": ar_m.sz,
            "srn": 120.0, "srz": 0.0, "pix": ar_m.pix, "piy": ar_m.piy,
        },
    }
    (TEST_DIR / "AR4/AR4_sample_config.json").write_text(
        json.dumps(ar_session, indent=2) + "\n", encoding="utf-8"
    )

    return {
        "kl": {
            "json": kl_json, "u": kl_u, "v": kl_v, "h": kl_h, "w": kl_w, "m": kl_m, "zps": kl_zps,
            "zps_af_27": zps_af_27, "pred_af": kl_pred_af,
            "opt_uvw": kl_opt_uvw, "hit_uvw": kl_hit_uvw, "opt_uvw_03": kl_opt_uvw_03,
        },
        "ar": {
            "front_corners": ar_front_corners, "H_front_pl2p": H_front_pl2p,
            "pdf_corners": ar_pdf_corners, "H_pdf_pl2p": H_pdf_pl2p,
            "u": float(ar_u), "v": float(ar_v),
            "u_pdf": float(ar_u_pdf), "v_pdf": float(ar_v_pdf),
            "h": ar_h, "w": ar_w, "m": ar_m, "zps": ar_zps,
            "zps_af_03": zps_af_03, "pred_af": ar_pred_af,
            "hit_uvw": ar_hit_uvw, "af_uvw": ar_af_uvw, "opt_uvw": ar_opt_uvw,
        },
    }


def make_kl135_fig(data):
    kl = data["kl"]
    P = np.array(kl["json"]["photos"][0]["camera"], float)

    def proj3d(u, v, w):
        q = P @ np.array([u, v, w, 1.0])
        return float(q[0] / q[2]), float(q[1] / q[2])

    img = load_rgb(TEST_DIR / "KL135/KL135_photos/001_plate_20261128_123509.JPG")
    img_ll = load_rgb(TEST_DIR / "KL135/20261128_123722.JPG")

    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.25), gridspec_kw={"width_ratios": [1.0, 1.25, 0.95]})

    ax = axes[0]
    ax.imshow(img)
    corners = np.array(kl["json"]["photos"][0]["corners"])
    poly = np.vstack([corners, corners[0]])
    ax.plot(poly[:, 0], poly[:, 1], color="#00e5ff", lw=1.6, label="Riser corners (4)")
    pairs_px = np.array([p[2] for p in kl["json"]["photos"][0]["pairs"]])
    ax.scatter(pairs_px[:, 0], pairs_px[:, 1], facecolors="none", edgecolors="#ffea00", s=55, lw=1.6, label="Back-plate 3D pairs")
    px_s1, py_s1 = proj3d(kl["u"], kl["v"], kl["w"])
    ax.scatter([px_s1], [py_s1], color="#00ff44", s=65, marker="+", lw=2.0)
    ax.add_patch(Rectangle((600, 260), 1250, 820, fill=False, edgecolor="#ffffff", ls="--", lw=1.2))
    ax.set_title("(a) KL135 3D Registration\n(Method 2: Standard Plate)", fontsize=9.6, fontweight="bold", color="#1a3a5c")
    ax.legend(loc="lower center", fontsize=7.0, framealpha=0.86)
    ax.axis("off")

    ax = axes[1]
    x0, y0, x1, y1 = 600, 260, 1850, 1080
    ax.imshow(img[y0:y1, x0:x1])

    def plot_pt(u, v, w, color, marker, label, size=85):
        px, py = proj3d(u, v, w)
        ax.scatter([px - x0], [py - y0], color=color, marker=marker, s=size, lw=2.0, zorder=6, label=label)
        return px - x0, py - y0

    sx, sy = plot_pt(kl["u"], kl["v"], kl["w"], "#00e639", "o", "S1 photo (1.92, 3.81)", size=70)
    plot_pt(*kl["hit_uvw"], "#ff9800", "^", "Actual @ H=0.525 (dST +0.27, dSZ +0.15)", size=75)
    plot_pt(*kl["opt_uvw"], "#ff1744", "x", "Actual @ ZPS (11-27 cal, H=0.25)", size=85)
    plot_pt(*kl["opt_uvw_03"], "#2979ff", "s", "Actual @ ZPS (12-03 cal)", size=55)

    scale_px = 118.0
    fov = 0.300 * scale_px
    ax.add_patch(Rectangle((sx - fov / 2, sy - fov / 2), fov, fov,
                           fill=False, edgecolor="#00e639", ls=":", lw=1.5, label="300x300 um piezo FOV"))
    ax.plot([70, 70 + scale_px], [y1 - y0 - 55, y1 - y0 - 55], color="white", lw=3)
    ax.text(70 + scale_px / 2, y1 - y0 - 75, "1.0 mm", color="white", fontsize=8.5, ha="center", fontweight="bold")
    ax.set_title("(b) Zoom on Upper Cleaved Crystal\n(All Actual Points Hit Crystal)", fontsize=9.6, fontweight="bold", color="#1a3a5c")
    ax.legend(loc="upper left", fontsize=6.9, framealpha=0.88)
    ax.axis("off")

    ax = axes[2]
    ax.imshow(img_ll)
    ax.set_title("(c) Loadlock Photo (12:37)\n& Alignment Summary", fontsize=9.6, fontweight="bold", color="#1a3a5c")
    ax.text(0.03, 0.03,
            "11-27 ZP cal (95 eV):\n"
            f"Pred: ST={kl['pred_af'].st:.3f}, SZ={kl['pred_af'].sz:.3f}\n"
            f"      SN={kl['pred_af'].sn:.3f}, ZPS={kl['zps_af_27']:.3f}\n"
            f"Meas: ST={kl['m'].st:.3f}, SZ={kl['m'].sz:.3f}\n"
            f"      SN={kl['m'].sn:.3f}, ZPS={kl['zps']:.3f}\n"
            f"      PIX=290, PIY=60 um\n"
            "On-beam dST=+0.268, dSZ=+0.151\n"
            "True H ~ 0.25 mm (dH -0.27)",
            transform=ax.transAxes, fontsize=7.0, family="monospace", color="white",
            va="bottom", bbox=dict(boxstyle="round,pad=0.35", facecolor="#102030", alpha=0.84, edgecolor="#6688aa"))
    ax.axis("off")

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig_kl135_test.png", dpi=175, bbox_inches="tight")
    plt.close(fig)


def make_ar4_fig(data):
    ar = data["ar"]
    img_front = load_rgb(TEST_DIR / "AR4/20261214_120938.JPG")

    doc = pymupdf.open(TEST_DIR / "AR4/AR4.pdf")
    page2 = doc[1]
    pix300 = page2.get_pixmap(dpi=300)
    pdf_full = np.frombuffer(pix300.samples, dtype=np.uint8).reshape(pix300.height, pix300.width, pix300.n)[..., :3]
    doc.close()
    ph, pw = pdf_full.shape[:2]
    pdf_plate = pdf_full[int(ph * 0.04):int(ph * 0.64), 0:int(pw * 0.30)]
    micro_crop = pdf_full[int(ph * 0.01):int(ph * 0.99), int(pw * 0.26):int(pw * 0.995)]

    fig, axes = plt.subplots(2, 2, figsize=(11.6, 8.8))

    # (a) Front plate photo
    ax = axes[0, 0]
    ax.imshow(img_front)
    c_fr = np.array(ar["front_corners"])
    ax.plot(np.vstack([c_fr, c_fr[0]])[:, 0], np.vstack([c_fr, c_fr[0]])[:, 1],
            color="#00e5ff", lw=1.8, label="Gating sample area (11x10.5 mm)")
    px_f, py_f = apply_homography(ar["H_front_pl2p"], [[ar["u"], ar["v"]]])[0]
    ax.scatter([px_f], [py_f], color="#00ff44", s=80, marker="+", lw=2.2)
    ax.add_patch(Rectangle((620, 420), 620, 520, fill=False, edgecolor="white", ls="--", lw=1.3))
    ax.set_title("(a) AR4 Front Photo (20261214_120938.JPG)\nMethod 1 Top View: u = 0.582, v = 2.443 mm",
                 fontsize=9.6, fontweight="bold", color="#1a3a5c")
    ax.legend(loc="lower center", fontsize=7.5, framealpha=0.86)
    ax.axis("off")

    # (b) AR4.pdf top-left rotated top-down photo
    ax = axes[0, 1]
    ax.imshow(pdf_plate)
    c_pdf = np.array(ar["pdf_corners"])
    ax.plot(np.vstack([c_pdf, c_pdf[0]])[:, 0], np.vstack([c_pdf, c_pdf[0]])[:, 1],
            color="#00e5ff", lw=1.8, label="Gating sample area (rotated ~15 deg)")
    px_p, py_p = apply_homography(ar["H_pdf_pl2p"], [[ar["u_pdf"], ar["v_pdf"]]])[0]
    px_pa, py_pa = apply_homography(ar["H_pdf_pl2p"], [[ar["hit_uvw"][0], ar["hit_uvw"][1]]])[0]
    ax.scatter([px_p], [py_p], color="#00ff44", s=85, marker="o", edgecolors="black", lw=1.0, zorder=6,
               label=f"PDF top-down pick ({ar['u_pdf']:.3f}, {ar['v_pdf']:.3f})")
    ax.scatter([px_pa], [py_pa], color="#ff1744", s=95, marker="x", lw=2.2, zorder=7,
               label="Actual on-beam (dST -12 um, dSZ +263 um)")
    ax.set_title("(b) AR4.pdf Top-Left Photo (~15 deg Rotated)\nMethod 1 Top View: u = 0.592, v = 2.549 mm",
                 fontsize=9.6, fontweight="bold", color="#1a3a5c")
    ax.legend(loc="lower center", fontsize=7.2, framealpha=0.90)
    ax.axis("off")

    # (c) Microscope reference
    ax = axes[1, 0]
    ax.imshow(micro_crop)
    ax.set_title("(c) Optical Microscope Map (AR4.pdf)\n3 Gold Leads Converge on 9L-RG Device",
                 fontsize=9.6, fontweight="bold", color="#1a3a5c")
    ax.axis("off")

    # (d) Zoomed overlay comparing BOTH photo targets vs actual beamline positions
    ax = axes[1, 1]
    x0, y0, x1, y1 = 620, 420, 1240, 940
    ax.imshow(img_front[y0:y1, x0:x1])

    def plot_uv(u, v, color, marker, label, size=90):
        px, py = apply_homography(ar["H_front_pl2p"], [[u, v]])[0]
        ax.scatter([px - x0], [py - y0], color=color, marker=marker, s=size, lw=2.0, zorder=6, label=label)
        return px - x0, py - y0

    sx, sy = plot_uv(ar["u"], ar["v"], "#00e639", "o", f"Front photo ({ar['u']:.3f}, {ar['v']:.3f})", size=80)
    plot_uv(ar["u_pdf"], ar["v_pdf"], "#00e5ff", "*", f"PDF top-down ({ar['u_pdf']:.3f}, {ar['v_pdf']:.3f})", size=125)
    plot_uv(ar["hit_uvw"][0], ar["hit_uvw"][1], "#ff1744", "x", "Actual on-beam (12-03 cal, H=0.525)", size=100)
    plot_uv(ar["opt_uvw"][0], ar["opt_uvw"][1], "#ff9800", "^", "Actual @ ZPS (H_eff=0.555 mm)", size=75)
    plot_uv(ar["af_uvw"][0], ar["af_uvw"][1], "#2979ff", "s", "Naive y=0 (ignores dSN +0.406 mm)", size=65)

    scale_px = 85.0
    fov = 0.300 * scale_px
    ax.add_patch(Rectangle((sx - fov / 2, sy - fov / 2), fov, fov,
                           fill=False, edgecolor="#00e639", ls=":", lw=1.7, label="300x300 um piezo FOV"))
    ax.plot([35, 35 + scale_px], [y1 - y0 - 35, y1 - y0 - 35], color="white", lw=3)
    ax.text(35 + scale_px / 2, y1 - y0 - 52, "1.0 mm", color="white", fontsize=8.8, ha="center", fontweight="bold")
    ax.set_title("(d) Zoomed Comparison on AR4 Device\nFront Photo (0.16 mm) vs. PDF Top-Down (0.26 mm)",
                 fontsize=9.6, fontweight="bold", color="#1a3a5c")
    ax.legend(loc="upper left", fontsize=7.0, framealpha=0.88)
    ax.axis("off")

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig_ar4_test.png", dpi=175, bbox_inches="tight")
    plt.close(fig)


def make_summary_fig(data):
    kl, ar = data["kl"], data["ar"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4))

    ax1.axhline(0, color="#999999", lw=0.8)
    ax1.axvline(0, color="#999999", lw=0.8)
    ax1.add_patch(Rectangle((-0.15, -0.15), 0.30, 0.30, facecolor="#e8f5e9", edgecolor="#2e7d32",
                            ls="--", lw=1.5, label="300x300 um piezo scan range"))
    ax1.add_patch(Rectangle((-0.50, -0.50), 1.00, 1.00, facecolor="none", edgecolor="#90a4ae",
                            ls=":", lw=1.2, label="+/-0.5 mm coarse search box"))

    pts = [
        (ar["hit_uvw"][0] - ar["u"], ar["hit_uvw"][1] - ar["v"], "#e53935", "o", 95,
         "AR4 front photo (12-03 cal): +0.015, -0.156 mm"),
        (ar["hit_uvw"][0] - ar["u_pdf"], ar["hit_uvw"][1] - ar["v_pdf"], "#00acc1", "*", 135,
         "AR4 PDF top-down (12-03 cal): +0.005, -0.262 mm"),
        (ar["af_uvw"][0] - ar["u"], ar["af_uvw"][1] - ar["v"], "#1e88e5", "s", 70,
         "AR4 naive y=0 (ignores dSN): +0.423, -0.145 mm"),
        (kl["hit_uvw"][0] - kl["u"], kl["hit_uvw"][1] - kl["v"], "#8e24aa", "D", 80,
         "KL135 on-beam H=0.525 (11-27 cal): -0.271, -0.151 mm"),
        (kl["opt_uvw"][0] - kl["u"], kl["opt_uvw"][1] - kl["v"], "#00897b", "X", 90,
         "KL135 @ ZPS (11-27 cal, H=0.25): -0.541, -0.158 mm"),
    ]
    for dx, dy, col, mk, sz, lbl in pts:
        ax1.scatter([dx], [dy], color=col, marker=mk, s=sz, zorder=6, label=lbl)

    ax1.annotate("", xy=(ar["hit_uvw"][0] - ar["u"] + 0.03, ar["hit_uvw"][1] - ar["v"]),
                 xytext=(ar["af_uvw"][0] - ar["u"] - 0.03, ar["af_uvw"][1] - ar["v"]),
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

    dsn = np.linspace(-0.4, 0.65, 100)
    dzps_theory = np.sqrt(2) * dsn
    ax2.plot(dsn, dzps_theory, color="#1a3a5c", lw=2.2, label="Kinematic law: dZPS = sqrt(2) * dSN")
    ax2.fill_between(dsn, dzps_theory - 0.05, dzps_theory + 0.05, color="#dce6f0", alpha=0.6,
                     label="+/-0.05 mm ZPS focus band")
    ax2.axhline(0, color="#999999", lw=0.8)
    ax2.axvline(0, color="#999999", lw=0.8)

    ar_dsn = ar["m"].sn - ar["pred_af"].sn
    ar_dzps = ar["zps"] - ar["zps_af_03"]
    ax2.scatter([0], [0], color="#2e7d32", s=85, zorder=6, label="Calibration analyzer focus (0, 0)")
    ax2.scatter([ar_dsn], [ar_dzps], color="#e53935", s=100, marker="o", zorder=7,
                label=f"AR4 (12-03 cal): dSN={ar_dsn:+.3f}, dZPS={ar_dzps:+.3f}\n(resid = {ar_dzps - np.sqrt(2)*ar_dsn:+.3f} mm)")

    kl_dsn = kl["m"].sn - kl["pred_af"].sn
    kl_dzps = kl["zps"] - kl["zps_af_27"]
    ax2.scatter([kl_dsn], [kl_dzps], color="#8e24aa", s=95, marker="D", zorder=7,
                label=f"KL135 (11-27 cal, H=0.525): dSN={kl_dsn:+.3f}, dZPS={kl_dzps:+.3f}\n(off line -> real crystal H ~ 0.25 mm)")

    ax2.set_xlim(-0.38, 0.60)
    ax2.set_ylim(-0.45, 0.85)
    ax2.grid(True, linestyle=":", alpha=0.35)
    ax2.set_xlabel("dSN = SN_actual - SN_pred_af (mm)", fontsize=9)
    ax2.set_ylabel("dZPS = ZPS_actual - ZPS_cal_af (mm)", fontsize=9)
    ax2.set_title("(b) Analyzer-Focus Offset vs. Height H Error", fontsize=10.3, fontweight="bold", color="#1a3a5c")
    ax2.legend(loc="upper left", fontsize=6.9, framealpha=0.92)

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig_accuracy_zps_zpz.png", dpi=175, bbox_inches="tight")
    plt.close(fig)


def main():
    make_ui_composites()
    data = compute_cases()
    make_kl135_fig(data)
    make_ar4_fig(data)
    make_summary_fig(data)
    print("Generated all figures and AR4_sample_config.json in AlignmentTest/")


if __name__ == "__main__":
    main()
