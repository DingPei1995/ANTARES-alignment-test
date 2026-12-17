"""Tests for Phase 1 (7-DOF zoom-invariant camera, non-tab 3D reference points, live GUI height parallax),
Phase 2 (DualPhotoImportDialog, epipolar height ruler, 2-view unknown height triangulation), and Stage & Optics
riser-photo fixes (SRn rotation pixel verification & disabling overlay on oblique-only photos)."""

import os
import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from quickalignment.alignment.photo import (
    apply_homography, camera_diagnostics, camera_matrix, epipolar_height_line, plane_homography, project,
    reference_points_3d, solve_sample_from_two_views, triangulate_point,
)
from quickalignment.core.geometry import GATING_PLATE, STANDARD_PLATE, SampleLayout
from quickalignment.core.schematic import PlatePhoto, draw_schematic
from quickalignment.core.stage import MotorPositions, OpticsCalibration, StageConfig, StageModel, focus_correction


def _make_camera(f: float, cx: float, cy: float, pitch_deg: float, yaw_deg: float, roll_deg: float, z0: float) -> np.ndarray:
    rx, ry, rz = np.radians([pitch_deg, yaw_deg, roll_deg])
    Rx = np.array([[1, 0, 0], [0, np.cos(rx), -np.sin(rx)], [0, np.sin(rx), np.cos(rx)]])
    Ry = np.array([[np.cos(ry), 0, np.sin(ry)], [0, 1, 0], [-np.sin(ry), 0, np.cos(ry)]])
    Rz = np.array([[np.cos(rz), -np.sin(rz), 0], [np.sin(rz), np.cos(rz), 0], [0, 0, 1]])
    R = Rz @ Ry @ Rx @ np.diag([1.0, -1.0, -1.0])
    K = np.array([[f, 0.0, cx], [0.0, f, cy], [0.0, 0.0, 1.0]])
    return K @ np.c_[R, [0.0, 0.0, z0]]


def test_non_tab_reference_points_appended_preserving_order():
    std = reference_points_3d(STANDARD_PLATE)
    gat = reference_points_3d(GATING_PLATE)
    # First 4 are riser corners at w = 5.0
    assert all(xyz[2] == pytest.approx(5.0) for _, xyz in std[:4])
    # Appended non-tab corners include riser base corners and neck bottom junctions at w = base (1.1 mm)
    names_std = [n for n, _ in std]
    assert "riser base top left" in names_std and "neck bottom left (plate junction)" in names_std
    assert names_std[-6:] == [
        "riser base top left", "riser base top right", "riser base bottom right", "riser base bottom left",
        "neck bottom left (plate junction)", "neck bottom right (plate junction)",
    ]
    assert all(xyz[2] == pytest.approx(STANDARD_PLATE.base_thickness) for _, xyz in std[-6:])
    assert "riser base top left" in [n for n, _ in gat]


def test_physical_7dof_camera_uhv_telephoto_no_tab_beats_dlt():
    """UHV chamber telephoto view (Z0 = 300 mm, f = 18000 px, no EXIF, wobble stick hides tab):
    7-DOF zoom-invariant physical camera achieves sub-30 um median lateral error at H = 1.85 mm."""
    refs = dict(reference_points_3d(STANDARD_PLATE))
    used_names = [
        "top left (tab side)", "top right (tab side)", "bottom right", "bottom left",
        "back plate top left corner", "back plate top right corner",
        "riser base top left", "riser base bottom right",
        "neck bottom left (plate junction)", "neck bottom right (plate junction)",
    ]
    X = np.array([refs[n] for n in used_names])
    cam = _make_camera(f=18000.0, cx=1200.0, cy=900.0, pitch_deg=12.0, yaw_deg=-35.0, roll_deg=-2.0, z0=300.0)
    rng = np.random.default_rng(123)
    sample_top = np.array([(2.0, -1.5, 5.0 + 1.85)])
    errs_phys, errs_dlt = [], []
    for _ in range(25):
        px = project(cam, X) + rng.normal(0, 1.2, (len(X), 2))
        P_phys, _, _ = camera_matrix(X, px, image_size=(2400, 1800), physical=True)
        P_dlt, _, _ = camera_matrix(X, px, physical=False)
        spx = project(cam, sample_top)
        uv_p = apply_homography(np.linalg.inv(plane_homography(P_phys, 6.85)), spx)[0]
        uv_d = apply_homography(np.linalg.inv(plane_homography(P_dlt, 6.85)), spx)[0]
        errs_phys.append(np.hypot(uv_p[0] - 2.0, uv_p[1] + 1.5) * 1000.0)
        errs_dlt.append(np.hypot(uv_d[0] - 2.0, uv_d[1] + 1.5) * 1000.0)
    assert np.median(errs_phys) < 30.0
    assert np.median(errs_phys) < np.median(errs_dlt)
    diag = camera_diagnostics(P_phys, X, px, w_ref=5.0)
    assert 30.0 < diag["tilt_deg"] < 45.0
    assert diag["height_shift_per_mm"] > 0.6


def test_two_view_triangulation_and_epipolar_height_ruler():
    """Two UHV chamber views at different zooms (f=12000 vs f=18000 px) recover unknown sample height H = 2.15 mm."""
    refs = reference_points_3d(STANDARD_PLATE)
    X = np.array([refs[i][1] for i in (0, 1, 2, 3, 4, 5, -6, -4, -2, -1)])
    cam1 = _make_camera(f=12000.0, cx=1000.0, cy=800.0, pitch_deg=5.0, yaw_deg=8.0, roll_deg=1.0, z0=300.0)
    cam2 = _make_camera(f=18000.0, cx=1000.0, cy=800.0, pitch_deg=10.0, yaw_deg=-38.0, roll_deg=-2.0, z0=300.0)
    P1, rms1, _ = camera_matrix(X, project(cam1, X), image_size=(2000, 1600))
    P2, rms2, _ = camera_matrix(X, project(cam2, X), image_size=(2000, 1600))
    assert rms1 < 0.05 and rms2 < 0.05

    truth = np.array([1.5, 2.5, 5.0 + 2.15])
    px1 = project(cam1, [truth])[0]
    px2 = project(cam2, [truth])[0]
    xyz, rms = triangulate_point(P1, px1, P2, px2)
    assert np.allclose(xyz, truth, atol=0.01) and rms < 0.1

    # Epipolar height ruler at H = 2.15 mm passes right through px2
    ruler_pt = epipolar_height_line(P2, px1, 5.0, [2.15], p1=P1)[0]
    assert np.linalg.norm(ruler_pt - px2) < 0.2

    # Full sample box solve
    H1 = plane_homography(P1, 5.0)
    box_top = np.array([(0.5, 1.5, 7.15), (2.5, 1.5, 7.15), (2.5, 3.5, 7.15), (0.5, 3.5, 7.15)])
    uv1 = apply_homography(np.linalg.inv(H1), project(cam1, box_top))
    box1_rect = (uv1[:, 0].min(), uv1[:, 1].min(), uv1[:, 0].max(), uv1[:, 1].max())
    sol = solve_sample_from_two_views(H1, box1_rect, P2, px2, 5.0, p1=P1)
    assert sol["height"] == pytest.approx(2.15, abs=0.02)
    assert (sol["u"], sol["v"], sol["length"], sol["width"]) == pytest.approx((1.5, 2.5, 2.0, 2.0), abs=0.02)


def test_schematic_riser_photo_rotates_with_srn():
    """Pixel-level regression test: all 4 coloured quadrants of the riser photo rotate in exact lockstep with SRn."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    u0, v0, u1, v1 = STANDARD_PLATE.riser_bounds()
    k = 12.0
    cols, rows = int(round((u1 - u0) * k)), int(round((v1 - v0) * k))
    px = np.zeros((rows, cols, 3), np.uint8)
    px[:rows // 2, :cols // 2] = (255, 0, 0)    # TL (u < 0, v > 0) red
    px[:rows // 2, cols // 2:] = (0, 255, 0)    # TR (u > 0, v > 0) green
    px[rows // 2:, :cols // 2] = (0, 0, 255)    # BL (u < 0, v < 0) blue
    px[rows // 2:, cols // 2:] = (255, 255, 0)  # BR (u > 0, v < 0) yellow
    photo = PlatePhoto(px, np.ones((rows, cols), bool), u0, v1, k, "quads")

    model = StageModel(StageConfig(), STANDARD_PLATE)
    layout = SampleLayout(STANDARD_PLATE, [])
    cal = OpticsCalibration()
    c = model.config

    for srn in (75.0, 120.0, 150.0, 180.0, 210.0):
        m = MotorPositions(srn=srn)
        res = focus_correction(model, m, layout, cal, 0.0)
        fig = Figure(figsize=(8, 4), dpi=100)
        canvas = FigureCanvasAgg(fig)
        _, ax = draw_schematic(fig, model, m, layout, res, photo=photo)
        canvas.draw()
        buf = np.asarray(canvas.buffer_rgba())
        H = buf.shape[0]
        for (u, v), expected in (
            ((-2.5, 3.5), (255, 0, 0)),
            ((2.5, 3.5), (0, 255, 0)),
            ((-2.5, -3.5), (0, 0, 255)),
            ((2.5, -3.5), (255, 255, 0)),
        ):
            q = model.stage_frame(m, u, v)
            disp = ax.transData.transform((c.st0 - q[0], c.sz0 - q[1]))
            got = buf[int(round(H - disp[1])), int(round(disp[0])), :3].astype(float)
            assert np.linalg.norm(got - np.array(expected, float)) < 25.0, f"SRn={srn}, uv={(u,v)}, got={got}"


# -- Qt GUI tests -----------------------------------------------------------------------------------------------
qt = pytest.importorskip("quickalignment.ui._qt")
QtWidgets = qt.QtWidgets


@pytest.fixture
def qapp():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_oblique_dialog_live_height_parallax_and_disabled_riser_overlay(qapp, tmp_path):
    """In oblique 3D mode:
    1. Contact-block corners (only 0.2 mm off riser) do NOT satisfy pairs_off_top (>= 1.5 mm required).
    2. Drawing a box around a 1.5 mm tall sample corrects (x, y) live as H changes and exports true (u, v).
    3. Stage & Optics keeps riser photo disabled when only an oblique photo is registered."""
    from PIL import Image
    from quickalignment.ui.photo_cache import photo_cache
    from quickalignment.ui.photo_dialog import PhotoImportDialog
    from quickalignment.ui.stage_panel import StagePanel

    photo_cache().clear()
    cam = _make_camera(f=14000.0, cx=600.0, cy=450.0, pitch_deg=15.0, yaw_deg=-35.0, roll_deg=0.0, z0=300.0)
    img_path = tmp_path / "oblique_uhv.png"
    Image.fromarray(np.full((900, 1200, 3), 120, np.uint8)).save(img_path)

    dlg = PhotoImportDialog(GATING_PLATE, default_height=1.5, top_view=False)
    assert dlg.load_photo(str(img_path))
    refs = reference_points_3d(GATING_PLATE)
    dlg.set_corners([tuple(project(cam, [xyz])[0]) for _, xyz in refs[:4]])

    # Contact block corners are only 0.2 mm off riser -> must NOT count toward pairs_off_top
    cb_pairs = [(xyz, tuple(project(cam, [xyz])[0])) for name, xyz in refs if "contact block" in name]
    dlg.reg.set_pairs(cb_pairs)
    assert dlg.reg.pairs_off_top() == 0 and dlg.reg.camera is None

    # Pair 4 non-tab back-plate / riser-base corners (>= 1.5 mm off riser)
    good_pairs = [(xyz, tuple(project(cam, [xyz])[0])) for _, xyz in refs[-4:]]
    dlg.reg.set_pairs(good_pairs)
    assert dlg.reg.pairs_off_top() == 4 and dlg.reg.camera is not None

    # A 1.5 mm tall sample truly centered at (u=1.0, v=2.0), size 2.0 x 2.0 mm:
    # its top face projects onto the riser-plane view shifted by parallax
    top_corners_3d = np.array([(0.0, 1.0, 6.5), (2.0, 1.0, 6.5), (2.0, 3.0, 6.5), (0.0, 3.0, 6.5)])
    uv_apparent = apply_homography(np.linalg.inv(dlg.reg.h), project(cam, top_corners_3d))
    # Without parallax correction, apparent centre is shifted > 0.8 mm!
    assert np.hypot(uv_apparent[:, 0].mean() - 1.0, uv_apparent[:, 1].mean() - 2.0) > 0.8

    dlg.add_box(uv_apparent[:, 0].min(), uv_apparent[:, 1].min(), uv_apparent[:, 0].max(), uv_apparent[:, 1].max())
    s_at_15 = dlg.samples()[0]
    assert (s_at_15.u, s_at_15.v, s_at_15.height) == pytest.approx((1.0, 2.0, 1.5), abs=0.06)

    # Editing H in the table live-updates (x, y)
    dlg.table.item(0, 5).setText("0.000")
    s_at_0 = dlg.samples()[0]
    assert np.hypot(s_at_0.u - 1.0, s_at_0.v - 2.0) > 0.8
    dlg.height_box.setValue(1.5)
    dlg.set_height_of_all()
    assert (dlg.samples()[0].u, dlg.samples()[0].v) == pytest.approx((1.0, 2.0), abs=0.06)

    # Closing dialog remembers the oblique photo with its camera matrix
    dlg.done(0)
    cached = photo_cache().of_kind("plate", GATING_PLATE.key, registered=True)
    assert len(cached) == 1 and cached[0].camera is not None and cached[0].use_3d

    # Stage & Optics MUST NOT offer riser photo overlay for oblique-only photo
    layout = SampleLayout(GATING_PLATE, [])
    st = StagePanel(lambda: layout)
    st.refresh_photo_choice()
    assert not st.photo_check.isEnabled() and not st.photo_check.isChecked()
    assert st.riser_photo() is None
    photo_cache().clear()


def test_dual_photo_dialog_measures_unknown_height_end_to_end(qapp):
    """DualPhotoImportDialog: Photo 1 near-front (slightly tilted) + Photo 2 twisted 38 deg at a different zoom
    recovers unknown post-cleave sample height H = 1.85 mm and parallax-corrected (u, v, L, W)."""
    from quickalignment.ui.dual_photo_dialog import DualPhotoImportDialog

    cam1 = _make_camera(f=12000.0, cx=600.0, cy=450.0, pitch_deg=6.0, yaw_deg=8.0, roll_deg=0.0, z0=300.0)
    cam2 = _make_camera(f=18000.0, cx=600.0, cy=450.0, pitch_deg=10.0, yaw_deg=-38.0, roll_deg=-2.0, z0=300.0)
    refs = reference_points_3d(STANDARD_PLATE)

    dlg = DualPhotoImportDialog(STANDARD_PLATE, default_height=0.5)
    dlg.set_photo1(np.full((900, 1200, 3), 110, np.uint8))
    dlg.tilt1_check.setChecked(True)
    dlg.set_corners1([tuple(project(cam1, [xyz])[0]) for _, xyz in refs[:4]])
    dlg.set_pairs1([(xyz, tuple(project(cam1, [xyz])[0])) for _, xyz in refs[-4:]])
    assert dlg.reg1.camera is not None

    # True sample: u=1.5, v=-2.0, L=2.0, W=1.6, unknown H=1.85 mm
    top_3d = np.array([(0.5, -2.8, 6.85), (2.5, -2.8, 6.85), (2.5, -1.2, 6.85), (0.5, -1.2, 6.85)])
    uv1 = apply_homography(np.linalg.inv(dlg.reg1.h), project(cam1, top_3d))
    dlg.add_box(uv1[:, 0].min(), uv1[:, 1].min(), uv1[:, 0].max(), uv1[:, 1].max())
    assert len(dlg.detections) == 1

    # Step 2: register oblique Photo 2 (different zoom, no tab)
    dlg.set_photo2(np.full((900, 1200, 3), 90, np.uint8))
    dlg.set_corners2([tuple(project(cam2, [xyz])[0]) for _, xyz in refs[:4]])
    dlg.set_pairs2([(xyz, tuple(project(cam2, [xyz])[0])) for _, xyz in refs[-4:]])
    assert dlg.reg2.camera is not None and dlg.measure_btn.isEnabled() and dlg.measure_btn.isChecked()
    assert len(dlg._ruler_overlay2) > 0  # epipolar height ruler is drawn on Photo 2

    # Click sample top centre on Photo 2
    x2, y2 = project(cam2, [(1.5, -2.0, 6.85)])[0]
    dlg._on_photo2_click(float(x2), float(y2))
    s = dlg.samples()[0]
    assert s.height == pytest.approx(1.85, abs=0.05)
    assert (s.u, s.v, s.length, s.width) == pytest.approx((1.5, -2.0, 2.0, 1.6), abs=0.06)
    assert "2-view" in dlg.table.item(0, 6).text()
    dlg.done(0)
