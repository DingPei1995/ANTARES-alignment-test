"""Photos saved with a session (sample configuration): copied next to the session file and listed in it by relative
path (with a sha256 and their registration), the plate photo resampled on the riser inside the file. Back among the
recent photos when the session is opened again, also after the pair was moved; read again by the agent API (Beamtime
Assistant). Folders saved by QuickAlignment's windows are deleted two weeks after their last save; others never."""

import json
import shutil
import time
from pathlib import Path

import numpy as np
import pytest

from quickalignment.core.geometry import GATING_PLATE, STANDARD_PLATE, SampleLayout
from quickalignment.core.session import (DEVICE_PHOTO, PLATE_PHOTO, RiserPhoto, Session, SessionPhoto,
                                         photo_folder, store_photos)
from quickalignment.ui.photo_cache import (DEVICE, KEEP_DAYS, MANIFEST, PLATE, PhotoCache,
                                           remove_old_photo_folders)

ROOT = Path(__file__).resolve().parent.parent
REAL_PHOTO = ROOT / "tests" / "data" / "gating_plate_photo.jpg"
REAL_CORNERS = [(207.5, 212.0), (543.5, 298.0), (466.5, 624.0), (128.0, 542.0)]


def _photo(path, data=b"img"):
    path.write_bytes(data)
    return str(path)


def _riser(plate="standard"):
    rgba = np.zeros((6, 4, 4), np.uint8)
    rgba[..., 0] = np.arange(24).reshape(6, 4) * 10
    rgba[1:, :, 3] = 255  # first row: not on the photo
    return RiserPhoto(plate, -5.5, 7.75, 20.0, rgba, "IMG_1.jpg")


# -- the session file (core: copied by ANTARES-srv) --------------------------------------------------------------
def test_session_lists_its_photos_by_relative_path_and_keeps_the_riser_photo_inside(tmp_path):
    src = _photo(tmp_path / "IMG_1.jpg", b"plate photo")
    work = tmp_path / "beamtime"
    work.mkdir()
    path = work / "flake.json"
    h = np.arange(9.0).reshape(3, 3) + np.eye(3)
    entries = store_photos(path, [(src, SessionPhoto(PLATE_PHOTO, "", source=src, plate="standard", h=h,
                                                     corners=[(1.0, 2.0), None], two_corners=(0, 1)))])
    session = Session(SampleLayout(plate=STANDARD_PLATE), photos=entries, riser_photo=_riser())
    session.save(path)
    data = json.loads(path.read_text())
    e, = data["photos"]
    assert e["file"] == "flake_photos/001_plate_IMG_1.jpg" and len(e["sha256"]) == 64  # relative, "/"
    assert "png_base64" in data["riser_photo"] and data["riser_photo"]["u0"] == -5.5
    # the pair moved elsewhere (another computer): still found and read
    moved = tmp_path / "elsewhere"
    moved.mkdir()
    shutil.copy(path, moved / path.name)
    shutil.copytree(photo_folder(path), moved / "flake_photos")
    back = Session.load(moved / "flake.json")
    (p, file), = back.usable_photos(moved / "flake.json")
    assert file == moved / "flake_photos" / "001_plate_IMG_1.jpg" and file.read_bytes() == b"plate photo"
    assert np.allclose(p.h, h) and p.corners == [(1.0, 2.0), None] and p.two_corners == (0, 1)
    assert np.array_equal(back.riser_photo.rgba, _riser().rgba) and back.riser_photo.source == "IMG_1.jpg"
    assert back.riser_photo.valid[1:].all() and not back.riser_photo.valid[0].any()
    # a photo changed (or gone) since: left out with a warning, the session is still read
    file.write_bytes(b"another photo")
    assert back.usable_photos(moved / "flake.json") == [] and "changed since" in back.warnings[-1]
    file.unlink()
    assert back.usable_photos(moved / "flake.json") == [] and "missing" in back.warnings[-1]


def test_session_photo_entries_are_checked(tmp_path):
    good = {"kind": "plate", "file": "s_photos/a.jpg"}
    data = {"layout": SampleLayout().to_dict(), "motors": {},
            "photos": [good, {"kind": "plate", "file": "C:/Users/x/a.jpg"}, {"kind": "plate", "file": "../a.jpg"},
                       {"kind": "film", "file": "s_photos/b.jpg"}, {"kind": "plate", "file": "s_photos/c.jpg",
                                                                    "h": [[1, 2], [3, 4]]}],
            "riser_photo": {"plate": "standard", "png_base64": "not a png"}}
    s = Session.from_dict(data)
    assert [p.file for p in s.photos] == ["s_photos/a.jpg"] and len(s.warnings) == 5
    assert s.riser_photo is None
    # Windows separators in a file written by hand are read as "/"
    assert SessionPhoto.from_dict({"kind": "device", "file": "s_photos\\b.jpg"}).file == "s_photos/b.jpg"
    # a session without photos is written as before (older readers see nothing new)
    assert set(Session().to_dict()) == {"layout", "motors"}


def test_riser_photo_pixels_follow_the_plate_frame():
    r = _riser()
    m = r.plate_to_pixels()
    # pixel (row 2, col 1) has its centre at u = u0 + 1.5 / k, v = v1 - 2.5 / k
    u, v = r.u0 + 1.5 / r.px_per_mm, r.v1 - 2.5 / r.px_per_mm
    x, y, w = m @ [u, v, 1.0]
    assert (x / w, y / w) == pytest.approx((1.5, 2.5))


# -- QuickAlignment's windows: the photo cache -------------------------------------------------------------------
def test_photos_saved_with_the_session_come_back_with_their_points(tmp_path):
    plate, device = _photo(tmp_path / "plate.jpg", b"p"), _photo(tmp_path / "device.png", b"d")
    other_plate = _photo(tmp_path / "gating.jpg", b"g")
    cache = PhotoCache(tmp_path / "cache1")
    h = np.arange(9.0).reshape(3, 3) + np.eye(3)
    cache.remember_registration(plate, "standard", [(1.5, 2.0), None, (3, 4)], False, h, two_corners=(0, 1))
    cache.add(DEVICE, device)
    cache.remember_registration(other_plate, "gating", [(1, 1)], True, None, pairs=[("A", (0, 0, 1), (10, 20))])
    session_path = tmp_path / "configs" / "flake_2026-12-17.json"
    session_path.parent.mkdir()
    entries = cache.save_photos(session_path, "standard")
    assert [e.kind for e in entries] == [DEVICE, PLATE]  # newest first; not the photo of another plate
    assert all(e.file.startswith("flake_2026-12-17_photos/") for e in entries)
    assert (photo_folder(session_path) / MANIFEST).is_file()  # the mark of the windows (deletion after 2 weeks)
    Session(SampleLayout(plate=STANDARD_PLATE), photos=entries).save(session_path)
    cache.clear()  # the program is closed: its own copies are gone
    for f in (plate, device):
        Path(f).unlink()  # the originals may go too
    # opened on another computer: the pair was copied together
    moved = tmp_path / "other_pc" / session_path.name
    moved.parent.mkdir()
    shutil.copy(session_path, moved)
    shutil.copytree(photo_folder(session_path), photo_folder(moved))
    new = PhotoCache(tmp_path / "cache2")
    session = Session.load(moved)
    assert new.restore_photos(moved, session) == 2
    assert new.restore_photos(moved, session) == 0  # once
    p, = new.of_kind(PLATE, "standard", registered=True)
    assert p.source == str((tmp_path / "plate.jpg").resolve()) and p.path.read_bytes() == b"p"
    assert p.corners == [(1.5, 2.0), None, (3.0, 4.0)] and p.two_corners == (0, 1) and not p.use_3d
    assert np.allclose(p.h, h)
    d, = new.of_kind(DEVICE)
    assert d.path.read_bytes() == b"d"
    assert [c.kind for c in new.photos] == [DEVICE, PLATE]  # the order of the run that saved them
    # saved again with no photo in this run: nothing written, the folder saved earlier stays
    assert PhotoCache(tmp_path / "cache3").save_photos(session_path) == [] and photo_folder(session_path).exists()
    new.clear()


def test_session_of_the_first_version_without_the_list_in_the_file(tmp_path):
    """Folders saved before the list went into the session file (2026-12-17 first version): read from MANIFEST."""
    path = tmp_path / "old.json"
    Session().save(path)
    folder = photo_folder(path)
    folder.mkdir()
    (folder / "001_plate_p.jpg").write_bytes(b"p")
    (folder / MANIFEST).write_text(json.dumps({
        "format": "quickalignment-session-photos", "version": 1, "saved": time.time(),
        "photos": [{"kind": "plate", "file": "001_plate_p.jpg", "source": "/x/p.jpg", "plate": "standard",
                    "corners": [[1, 2]], "use_3d": False, "two_corners": None, "pairs": [], "h": np.eye(3).tolist()}]}))
    cache = PhotoCache(tmp_path / "cache")
    assert cache.restore_photos(path, Session.load(path)) == 1
    assert cache.of_kind(PLATE, "standard", registered=True)[0].path.read_bytes() == b"p"
    cache.clear()


def test_only_folders_saved_by_the_windows_are_deleted_after_two_weeks(tmp_path):
    cache = PhotoCache(tmp_path / "cache")
    cache.add(PLATE, _photo(tmp_path / "plate.jpg"))
    old, young = tmp_path / "old.json", tmp_path / "young.json"
    for s in (old, young):
        cache.save_photos(s)
    m = photo_folder(old) / MANIFEST
    data = json.loads(m.read_text())
    data["saved"] = time.time() - (KEEP_DAYS + 0.5) * 86400
    m.write_text(json.dumps(data))
    # saved by the agent API (Beamtime Assistant): no mark, never deleted
    agent = store_photos(tmp_path / "assistant.json", [(tmp_path / "plate.jpg", SessionPhoto(PLATE_PHOTO, ""))])
    unrelated = tmp_path / "mine_photos"  # not saved with a session: never touched
    unrelated.mkdir()
    assert remove_old_photo_folders(tmp_path) == [photo_folder(old)]
    assert not photo_folder(old).exists() and photo_folder(young).exists() and unrelated.exists()
    assert agent and photo_folder(tmp_path / "assistant.json").exists()
    assert PhotoCache(tmp_path / "c2").restore_photos(old) == 0
    cache.clear()


# -- the agent API (what the Beamtime Assistant uses) ------------------------------------------------------------
@pytest.fixture
def alignment(tmp_path):
    from quickalignment.agent.alignment import AlignmentSession
    folder = tmp_path / "configs"
    shutil.copytree(ROOT / "configs", folder)
    return lambda: AlignmentSession(folder)


def test_agent_session_keeps_its_photos_and_the_riser_photo(alignment, tmp_path):
    a = alignment()
    a.start("gating", "capillary")
    photo = tmp_path / "IMG_plate.jpg"
    shutil.copy(REAL_PHOTO, photo)
    a.register_photo(REAL_CORNERS, path=str(photo))
    a.add_sample_from_photo([REAL_CORNERS[0], (300, 230), (280, 400), (160, 380)], 0.525, "SampleA")
    (tmp_path / "work").mkdir()
    out = a.save_session(str(tmp_path / "work" / "s.json"))
    assert out["photos"]["files"] == ["s_photos/001_plate_IMG_plate.jpg"] and out["riser_photo_in_file"]
    before = a._photo(None, "plate")
    pts = [(0.0, 3.0), (-4.0, 6.0)]
    # moved to another computer, read by a new session: the plate photo is registered again
    moved = tmp_path / "assistant_pc"
    shutil.copytree(tmp_path / "work", moved)
    photo.unlink()
    b = alignment()
    loaded = b.load_session(str(moved / "s.json"))
    assert loaded["photos_restored"] == ["001_plate_IMG_plate"] and "photo_warnings" not in loaded
    after = b._photo(None, "plate")
    assert Path(after.path) == moved / "s_photos" / "001_plate_IMG_plate.jpg" and after.rgb is not None
    assert np.allclose(after.pixels(pts), before.pixels(pts)) and len(after.corners) == 4
    # without the folder: the riser photo inside the file stands in for the plate photo
    shutil.rmtree(moved / "s_photos")
    c = alignment()
    loaded = c.load_session(str(moved / "s.json"))
    assert loaded["photos_restored"] == ["riser_photo"] and "missing" in loaded["photo_warnings"][0]
    riser = c._photo(None, "plate")
    # the same plate point shows the same colour on the riser photo as on the photo (resampled, bilinear)
    u, v = 1.5, 6.0
    x0, y0 = before.pixels([(u, v)])[0]
    x1, y1 = riser.pixels([(u, v)])[0]
    c0 = before.rgb[int(y0), int(x0)].astype(int)
    c1 = riser.rgb[int(y1), int(x1)].astype(int)
    assert np.abs(c0 - c1).max() < 60
    # saved again from the stand-in: the riser photo stays in the file
    assert c.save_session(str(moved / "s2.json"))["riser_photo_in_file"]


def test_agent_reads_sessions_of_the_windows(alignment, tmp_path):
    """A session saved by QuickAlignment's windows (plate photo with its h) is read by the agent API."""
    from quickalignment.alignment.photo import corner_points, homography
    path = tmp_path / "w.json"
    h = homography([p for _, p in corner_points(GATING_PLATE)], REAL_CORNERS)
    entries = store_photos(path, [(REAL_PHOTO, SessionPhoto(PLATE_PHOTO, "", source=str(REAL_PHOTO), plate="gating",
                                                            h=h, corners=list(REAL_CORNERS)))])
    Session(SampleLayout(plate=GATING_PLATE), photos=entries).save(path)
    a = alignment()
    assert a.load_session(str(path))["photos_restored"] == ["001_plate_gating_plate_photo"]
    assert np.allclose(a._photo(None, "plate").to_photo, h)


# -- the main window ---------------------------------------------------------------------------------------------
qt = pytest.importorskip("quickalignment.ui._qt")
QtWidgets = qt.QtWidgets


def _window(monkeypatch, tmp_path, plate=STANDARD_PLATE):
    import quickalignment.ui.main_window as app_module
    from quickalignment.core.calibration import CalibrationStore
    monkeypatch.setattr(app_module, "ask_setup", lambda *a, **k: (plate, "zone plate + OSA"))
    return app_module.MainWindow(Session(SampleLayout(plate=plate)), store=CalibrationStore(tmp_path / "configs"))


def _register(plate, photo, corners):
    from quickalignment.ui.photo_dialog import PhotoImportDialog
    dlg = PhotoImportDialog(plate, 0.5)
    assert dlg.load_photo(str(photo))
    dlg.set_corners(corners)
    dlg.done(0)


def test_main_window_saves_and_restores_the_photos(monkeypatch, tmp_path):
    from quickalignment.ui.photo_cache import photo_cache
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])  # noqa: F841 (kept alive)
    win = _window(monkeypatch, tmp_path, GATING_PLATE)
    _register(GATING_PLATE, REAL_PHOTO, REAL_CORNERS)
    path = tmp_path / "s.json"
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", lambda *a, **k: (str(path), ""))
    win.save_session()
    assert photo_folder(path).is_dir() and "photos kept 14 days" in win.statusBar().currentMessage()
    data = json.loads(path.read_text())
    assert data["photos"][0]["file"].startswith("s_photos/") and data["riser_photo"]["plate"] == "gating"
    photo_cache().clear()  # as after closing the program
    monkeypatch.setattr(QtWidgets.QFileDialog, "getOpenFileName", lambda *a, **k: (str(path), ""))
    win.open_session()
    assert len(photo_cache().of_kind(PLATE, GATING_PLATE.key, registered=True)) == 1
    assert "1 photo(s)" in win.statusBar().currentMessage()
    # the folder gone (deleted after two weeks): the riser photo inside the file is still shown
    photo_cache().clear()
    shutil.rmtree(photo_folder(path))
    win.open_session()
    st = win.stage
    assert "missing" in win.statusBar().currentMessage()
    assert st.photo_check.isEnabled() and "inside the session file" in st.photo_check.toolTip()
    st.photo_check.setChecked(True)
    assert len(st._plane[0].get_images()) == 1
    # and saved again with it
    win.save_session()
    assert "riser_photo" in json.loads(path.read_text())
    win.close()


def test_plate_photo_on_the_riser_in_stage_and_optics(monkeypatch, tmp_path):
    """Stage & Optics: a registered plate photo can be laid on the riser (tick box, off by default, grey without
    a photo); the samples are then outlined on it."""
    from matplotlib.image import AxesImage
    from quickalignment.core.schematic import plate_to_axes
    from quickalignment.ui.photo_cache import photo_cache
    from PIL import Image
    from test_photo import PHOTO_CORNERS, synthetic_photo

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])  # noqa: F841 (kept alive)
    win = _window(monkeypatch, tmp_path)
    st = win.stage
    assert not st.photo_check.isEnabled() and not st.photo_check.isChecked()
    assert "No registered plate photo" in st.photo_check.toolTip()
    st.update_view()
    assert not st._plane[0].get_images()
    img, _ = synthetic_photo()
    path = tmp_path / "plate.png"
    Image.fromarray(img).save(path)
    _register(STANDARD_PLATE, path, PHOTO_CORNERS)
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


# -- sessions without photos: saved and read exactly as before ---------------------------------------------------
OLD_SESSION = ROOT / "tests" / "data" / "session_2026-12-01_gating_D1.json"


def test_session_without_photos_core(tmp_path):
    """A session file made before the photos (or without any photo) reads and writes as before: same keys, same
    content, no photo folder, no warning. A plain layout file (no "layout" key) too."""
    old = json.loads(OLD_SESSION.read_text())
    s = Session.load(OLD_SESSION)
    assert s.photos == [] and s.riser_photo is None and s.warnings == []
    path = tmp_path / "again.json"
    s.save(path)
    assert json.loads(path.read_text()) == old  # nothing added
    assert not photo_folder(path).exists()
    assert store_photos(path, []) == [] and not photo_folder(path).exists()
    plain = tmp_path / "layout.json"
    plain.write_text(json.dumps(old["layout"]))
    p = Session.load(plain)
    assert p.layout.to_dict() == s.layout.to_dict() and p.photos == [] and p.riser_photo is None


def test_session_without_photos_agent(alignment, tmp_path):
    a = alignment()
    loaded = a.load_session(str(OLD_SESSION))
    assert loaded["photos_restored"] == [] and "photo_warnings" not in loaded and loaded["photos"] == []
    assert loaded["samples"]  # the samples of the file
    out = a.save_session(str(tmp_path / "agent.json"))
    assert "photos" not in out and out["riser_photo_in_file"] is False and "photos_not_saved" not in out
    data = json.loads((tmp_path / "agent.json").read_text())
    assert set(data) == {"layout", "motors"} and not photo_folder(tmp_path / "agent.json").exists()
    assert data["layout"] == json.loads(OLD_SESSION.read_text())["layout"]
    # a photo registered without its file (corners read on an image in the chat): not saved, said so
    b = alignment()
    b.start("gating", "capillary")
    b.register_photo(REAL_CORNERS, image_size=[700, 800])
    out = b.save_session(str(tmp_path / "nofile.json"))
    assert out["photos_not_saved"]["photo_ids"] and out["riser_photo_in_file"] is False
    assert set(json.loads((tmp_path / "nofile.json").read_text())) == {"layout", "motors"}
    assert b.load_session(str(tmp_path / "nofile.json"))["photos_restored"] == []


def test_session_without_photos_main_window(monkeypatch, tmp_path):
    """QuickAlignment's windows: Open, Save and Save as sample configuration of a session made without photos."""
    from quickalignment.ui.photo_cache import photo_cache
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])  # noqa: F841 (kept alive)
    win = _window(monkeypatch, tmp_path, GATING_PLATE)
    old = json.loads(OLD_SESSION.read_text())
    copy = tmp_path / "old.json"
    shutil.copy(OLD_SESSION, copy)
    monkeypatch.setattr(QtWidgets.QFileDialog, "getOpenFileName", lambda *a, **k: (str(copy), ""))
    win.open_session()
    msg = win.statusBar().currentMessage()
    assert msg == f"Loaded {copy}"  # no photo note, no warning
    assert [s.name for s in win.editor.layout_model.samples] == [s["name"] for s in old["layout"]["samples"]]
    assert not win.stage.photo_check.isEnabled() and photo_cache().photos == []
    win.save_session()  # to the same file
    assert win.statusBar().currentMessage() == f"Saved {copy}"
    data = json.loads(copy.read_text())
    assert set(data) == {"layout", "motors"} and data["layout"] == old["layout"]
    assert not photo_folder(copy).exists()
    # a new file
    path = tmp_path / "new.json"
    win._path = None
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", lambda *a, **k: (str(path), ""))
    win.save_session()
    assert set(json.loads(path.read_text())) == {"layout", "motors"} and not photo_folder(path).exists()
    # Save as sample configuration… (Quick sample rotation) without photos
    panel, st = win.quick_rotation, win.stage
    model, cal = panel.model(), st.calibration()
    point = (1.2, 3.0, model.plate.total_thickness + 0.31)
    m = model.motors_for_target(*point, srn=120, srz=0)
    panel.measured.set_value(m)
    panel.measured_optic.setValue(cal.position_for_focus(model, model.beam_position(m, *point)))
    found = tmp_path / "found.json"
    monkeypatch.setattr(win, "ask_found_sample", lambda default: ("Flake", True))
    monkeypatch.setattr(win, "ask_save_path", lambda default: str(found))
    assert win.save_found_sample() == str(found)
    data = json.loads(found.read_text())
    assert set(data) == {"layout", "motors"} and not photo_folder(found).exists()
    assert "photos kept" not in win.statusBar().currentMessage()
    assert Session.load(found).layout.samples[-1].name == "Flake"
    # a folder next to a session without photos, not saved by QuickAlignment: left alone, nothing restored
    (tmp_path / "old_photos").mkdir()
    win.open_session()
    assert win.statusBar().currentMessage() == f"Loaded {copy}" and (tmp_path / "old_photos").exists()
    win.close()
