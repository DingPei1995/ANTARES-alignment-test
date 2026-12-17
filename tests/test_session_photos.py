"""Photos kept with a saved session (sample configuration): back among the recent photos when it is opened again
after the program was closed; deleted two weeks after the last save."""

import json
import os
import time

import numpy as np
import pytest

from quickalignment.ui.photo_cache import (DEVICE, KEEP_DAYS, MANIFEST, PLATE, PhotoCache, photo_folder,  # noqa: E402
                                           remove_old_photo_folders)


def _photo(path, data=b"img"):
    path.write_bytes(data)
    return str(path)


def test_photos_saved_with_the_session_come_back_with_their_points(tmp_path):
    plate, device = _photo(tmp_path / "plate.jpg", b"p"), _photo(tmp_path / "device.png", b"d")
    other_plate = _photo(tmp_path / "gating.jpg", b"g")
    cache = PhotoCache(tmp_path / "cache1")
    h = np.arange(9.0).reshape(3, 3) + np.eye(3)
    cache.remember_registration(plate, "standard", [(1.5, 2.0), None, (3, 4)], False, h, two_corners=(0, 1))
    cache.add(DEVICE, device)
    cache.remember_registration(other_plate, "gating", [(1, 1)], True, None,
                                pairs=[("A", (0, 0, 1), (10, 20))])
    session = tmp_path / "configs" / "flake_2026-12-17.json"
    session.parent.mkdir()
    session.write_text("{}")
    folder = cache.save_photos(session, "standard")
    assert folder == photo_folder(session) == session.parent / "flake_2026-12-17_photos"
    manifest = json.loads((folder / MANIFEST).read_text())
    assert [e["kind"] for e in manifest["photos"]] == [DEVICE, PLATE]  # not the photo of another plate
    cache.clear()  # the program is closed: its own copies are gone
    for f in (plate, device):
        os.unlink(f)  # the originals may go too
    new = PhotoCache(tmp_path / "cache2")
    assert new.restore_photos(session) == 2
    assert new.restore_photos(session) == 0  # once
    p, = new.of_kind(PLATE, "standard", registered=True)
    assert p.source == str((tmp_path / "plate.jpg").resolve()) and p.path.read_bytes() == b"p"
    assert p.corners == [(1.5, 2.0), None, (3.0, 4.0)] and p.two_corners == (0, 1) and not p.use_3d
    assert np.allclose(p.h, h)
    d, = new.of_kind(DEVICE)
    assert d.path.read_bytes() == b"d"
    assert [c.kind for c in new.photos] == [DEVICE, PLATE]  # the order of the run that saved them
    # saved again with no photo in this run: the folder saved earlier stays
    assert PhotoCache(tmp_path / "cache3").save_photos(session) is None and folder.exists()
    new.clear()


def test_photo_folders_deleted_two_weeks_after_their_last_save(tmp_path):
    cache = PhotoCache(tmp_path / "cache")
    cache.add(PLATE, _photo(tmp_path / "plate.jpg"))
    old, young = tmp_path / "old.json", tmp_path / "young.json"
    for s in (old, young):
        s.write_text("{}")
        cache.save_photos(s)
    m = photo_folder(old) / MANIFEST
    data = json.loads(m.read_text())
    data["saved"] = time.time() - (KEEP_DAYS + 0.5) * 86400
    m.write_text(json.dumps(data))
    unrelated = tmp_path / "mine_photos"  # not saved with a session: never touched
    unrelated.mkdir()
    assert remove_old_photo_folders(tmp_path) == [photo_folder(old)]
    assert not photo_folder(old).exists() and photo_folder(young).exists() and unrelated.exists()
    assert PhotoCache(tmp_path / "c2").restore_photos(old) == 0
    cache.clear()


qt = pytest.importorskip("quickalignment.ui._qt")
QtWidgets = qt.QtWidgets


def test_main_window_saves_and_restores_the_photos(monkeypatch, tmp_path):
    import quickalignment.ui.main_window as app_module
    from quickalignment.core.calibration import CalibrationStore
    from quickalignment.core.geometry import STANDARD_PLATE
    from quickalignment.ui.photo_cache import photo_cache

    monkeypatch.setattr(app_module, "ask_setup", lambda *a, **k: (STANDARD_PLATE, "zone plate + OSA"))
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])  # noqa: F841 (kept alive)
    win = app_module.MainWindow(store=CalibrationStore(tmp_path / "configs"))
    photo_cache().remember_registration(_photo(tmp_path / "plate.jpg"), STANDARD_PLATE.key, [(1, 2)], False, np.eye(3))
    path = tmp_path / "s.json"
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", lambda *a, **k: (str(path), ""))
    win.save_session()
    assert photo_folder(path).is_dir() and "photos kept 14 days" in win.statusBar().currentMessage()
    photo_cache().clear()  # as after closing the program
    monkeypatch.setattr(QtWidgets.QFileDialog, "getOpenFileName", lambda *a, **k: (str(path), ""))
    win.open_session()
    assert len(photo_cache().of_kind(PLATE, STANDARD_PLATE.key, registered=True)) == 1
    assert "1 photo(s)" in win.statusBar().currentMessage()
    win.close()


def test_plate_photo_on_the_riser_in_stage_and_optics(monkeypatch, tmp_path):
    """Stage & Optics: a registered plate photo can be laid on the riser (tick box, off by default, grey without
    a photo); the samples are then outlined on it."""
    import quickalignment.ui.main_window as app_module
    from matplotlib.image import AxesImage
    from quickalignment.core.calibration import CalibrationStore
    from quickalignment.core.geometry import STANDARD_PLATE
    from quickalignment.core.schematic import plate_to_axes
    from quickalignment.ui.photo_cache import photo_cache
    from test_photo import PHOTO_CORNERS, synthetic_photo
    from quickalignment.ui.photo_dialog import PhotoImportDialog

    monkeypatch.setattr(app_module, "ask_setup", lambda *a, **k: (STANDARD_PLATE, "zone plate + OSA"))
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])  # noqa: F841 (kept alive)
    win = app_module.MainWindow(store=CalibrationStore(tmp_path / "configs"))
    st = win.stage
    assert not st.photo_check.isEnabled() and not st.photo_check.isChecked()
    assert "No registered plate photo" in st.photo_check.toolTip()
    st.update_view()
    assert not st._plane[0].get_images()
    # a photo registered in the Samples tab
    img, _ = synthetic_photo()
    path = tmp_path / "plate.png"
    from PIL import Image
    Image.fromarray(img).save(path)
    dlg = PhotoImportDialog(STANDARD_PLATE, 0.5)
    assert dlg.load_photo(str(path))
    dlg.set_corners(PHOTO_CORNERS)
    dlg.done(0)
    st.update_view()
    assert st.photo_check.isEnabled() and not st._plane[0].get_images()  # off by default
    st.photo_check.setChecked(True)  # draws again
    im, = st._plane[0].get_images()
    assert isinstance(im, AxesImage) and "plate.png" in st._plane[0].get_title()
    photo = st.plate_photo()
    assert photo.valid.any()
    # the photo sits on the riser: its extent is the riser in plate mm, mapped as the plate is drawn
    u0, v0, u1, v1 = STANDARD_PLATE.riser_bounds()
    assert photo.extent == pytest.approx((u0, u1, v0, v1), abs=0.06)
    t = plate_to_axes(st.model(), st.motors.value())
    c = st.model().config
    q = st.model().stage_frame(st.motors.value(), 1.0, 2.0)
    assert t.transform([1.0, 2.0]) == pytest.approx((c.st0 - q[0], c.sz0 - q[1]))
    photo_cache().clear()
    st.update_view()
    assert not st.photo_check.isEnabled() and not st._plane[0].get_images()
    win.close()
