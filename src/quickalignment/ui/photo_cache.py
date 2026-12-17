"""Photos used while the program runs, kept in a temporary folder so they can be picked again without searching
for the files (plate photos with their registration: the corners clicked need not be clicked again).

The folder is made at the first photo and deleted when the program exits (atexit); folders left by a program that
did not exit normally are deleted at the next start once they are older than STALE_DAYS.

Saving a session (sample configuration) also keeps these photos, with the points clicked on them, in a subfolder
next to the session file (`<session name>_photos/`, see save_photos): opening the session again later brings them
back among the recent photos (restore_photos), so samples or devices can still be added from them after the program
was closed. Such a folder is kept KEEP_DAYS after its last save, then deleted (when a session of that folder is
saved or opened).
"""

from __future__ import annotations

import atexit
import json
import math
import shutil
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

PREFIX = "quickalignment_photos_"
STALE_DAYS = 2.0
PLATE, DEVICE = "plate", "device"
KEEP_DAYS = 14.0  # photos saved with a session are kept two weeks after its last save
PHOTOS_SUFFIX = "_photos"
MANIFEST = "photos.json"
FORMAT = "quickalignment-session-photos"


@dataclass
class CachedPhoto:
    kind: str  # PLATE or DEVICE
    path: Path  # copy in the cache folder
    source: str  # original file
    plate: str | None = None  # plate key (plate photos)
    corners: list[tuple[float, float]] = field(default_factory=list)  # clicked points (plate photos)
    use_3d: bool = False
    two_corners: tuple[int, int] | None = None  # top view showing two neighbouring corners only (their indices)
    pairs: list = field(default_factory=list)  # photo at an angle: plate corners paired [(name, (u, v, w), (x, y))]
    h: np.ndarray | None = None  # plate -> photo homography of the sample-area plane (plate photos)

    @property
    def label(self) -> str:
        name = Path(self.source).name
        return f"{name} (registered)" if self.h is not None else name


class PhotoCache:
    def __init__(self, root: str | Path | None = None):
        self.root = Path(root) if root else Path(tempfile.gettempdir())
        self.folder: Path | None = None
        self.photos: list[CachedPhoto] = []

    def _folder(self) -> Path:
        if self.folder is None or not self.folder.exists():
            self.root.mkdir(parents=True, exist_ok=True)
            remove_stale(self.root)
            self.folder = Path(tempfile.mkdtemp(prefix=PREFIX, dir=self.root))
        return self.folder

    def find(self, kind: str, source: str) -> CachedPhoto | None:
        source = str(Path(source).resolve())
        return next((p for p in self.photos if p.kind == kind and p.source == source), None)

    def add(self, kind: str, source: str, copy_from: str | Path | None = None) -> CachedPhoto | None:
        """Keep a copy of the photo file (once per file and kind); returns its entry (None if it cannot be copied:
        the photo is then simply not remembered). `copy_from`: the file to copy if not `source` itself (a photo
        saved with a session: `source` is the original file, which may be gone)."""
        source = str(Path(source).resolve())
        found = self.find(kind, source)
        if found is not None:
            self.photos.remove(found)
            self.photos.insert(0, found)  # newest first
            return found
        try:
            folder = self._folder()
            target = folder / f"{len(self.photos) + 1:03d}_{Path(source).name}"
            shutil.copy2(copy_from or source, target)
        except OSError:
            return None
        entry = CachedPhoto(kind, target, source)
        self.photos.insert(0, entry)
        return entry

    def remember_registration(self, source: str, plate: str | None, corners, use_3d: bool,
                              h: np.ndarray | None, two_corners: tuple[int, int] | None = None,
                              pairs=()) -> CachedPhoto | None:
        """A plate photo and the points clicked on it (with the registration they give). Two-corner mode: the two
        corners, then the point of each side edge (None: that edge is not on the photo)."""
        entry = self.add(PLATE, source)
        if entry is not None:
            entry.plate, entry.use_3d = plate, bool(use_3d)
            entry.corners = [None if c is None else tuple(map(float, c)) for c in corners]
            entry.two_corners = None if two_corners is None else tuple(two_corners)
            entry.pairs = [(str(n), tuple(map(float, xyz)), tuple(map(float, px))) for n, xyz, px in pairs]
            entry.h = None if h is None else np.array(h, float)
        return entry

    def of_kind(self, kind: str, plate: str | None = None, registered: bool = False) -> list[CachedPhoto]:
        return [p for p in self.photos if p.kind == kind and p.path.exists()
                and (plate is None or p.plate in (None, plate) or kind != PLATE)
                and (not registered or p.h is not None)]

    def save_photos(self, session_path: str | Path, plate: str | None = None) -> Path | None:
        """Keep the photos of this run (plate photos of `plate` with their points, device photos) in the folder
        `<session name>_photos` next to the session file, for KEEP_DAYS. Returns the folder, None if there is no
        photo to keep (a folder saved earlier is then left as it is). Raises OSError if it cannot be written."""
        keep = set(map(id, self.of_kind(PLATE, plate) + self.of_kind(DEVICE)))
        photos = [p for p in self.photos if id(p) in keep]  # newest first, as in the cache
        session_path = Path(session_path)
        remove_old_photo_folders(session_path.parent)
        if not photos:
            return None
        folder = photo_folder(session_path)
        tmp = Path(tempfile.mkdtemp(prefix=f".{folder.name}.", dir=session_path.parent))
        try:
            entries = []
            for i, c in enumerate(photos, 1):
                name = f"{i:03d}_{c.kind}_{Path(c.source).name}"
                shutil.copy2(c.path, tmp / name)
                entries.append({
                    "kind": c.kind, "file": name, "source": c.source, "plate": c.plate,
                    "corners": [None if p is None else [float(p[0]), float(p[1])] for p in c.corners],
                    "use_3d": bool(c.use_3d),
                    "two_corners": None if c.two_corners is None else [int(k) for k in c.two_corners],
                    "pairs": [[str(n), [float(x) for x in xyz], [float(x) for x in px]] for n, xyz, px in c.pairs],
                    "h": None if c.h is None else np.asarray(c.h, float).tolist(),
                })
            manifest = {"format": FORMAT, "version": 1, "saved": time.time(), "session": session_path.name,
                        "keep_days": KEEP_DAYS, "photos": entries}
            (tmp / MANIFEST).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            if folder.exists():
                shutil.rmtree(folder)
            tmp.rename(folder)
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
        return folder

    def restore_photos(self, session_path: str | Path) -> int:
        """Bring back the photos saved with a session (save_photos) among the recent photos, with their points.
        A folder older than KEEP_DAYS is deleted instead. Returns the number of photos brought back."""
        session_path = Path(session_path)
        remove_old_photo_folders(session_path.parent)
        manifest = read_manifest(photo_folder(session_path))
        if manifest is None:
            return 0
        folder, n = photo_folder(session_path), 0
        for e in reversed(manifest.get("photos", [])):  # oldest first: the cache keeps the newest first
            try:
                kind, file, source = e["kind"], folder / Path(e["file"]).name, str(e["source"])
                if kind not in (PLATE, DEVICE) or not file.is_file():
                    continue
                if self.find(kind, source) is not None:  # already in this run (same original file)
                    continue
                entry = self.add(kind, source, copy_from=file)
                if entry is None:
                    continue
                if kind == PLATE:
                    h = e.get("h")
                    entry.plate = e.get("plate")
                    entry.use_3d = bool(e.get("use_3d", False))
                    entry.corners = [None if p is None else (float(p[0]), float(p[1])) for p in e.get("corners", [])]
                    tc = e.get("two_corners")
                    entry.two_corners = None if tc is None else (int(tc[0]), int(tc[1]))
                    entry.pairs = [(str(nm), tuple(float(x) for x in xyz), tuple(float(x) for x in px))
                                   for nm, xyz, px in e.get("pairs", [])]
                    entry.h = None if h is None else np.array(h, float).reshape(3, 3)
                n += 1
            except (KeyError, TypeError, ValueError, IndexError, OSError):
                continue  # one unreadable entry does not stop the others
        return n

    def clear(self) -> None:
        """Delete the folder and forget the photos (at exit)."""
        if self.folder is not None:
            shutil.rmtree(self.folder, ignore_errors=True)
        self.folder, self.photos = None, []


def remove_stale(root: Path, days: float = STALE_DAYS) -> None:
    """Cache folders left by runs that did not exit normally (older than `days`)."""
    limit = time.time() - days * 86400
    try:
        for d in root.glob(PREFIX + "*"):
            try:
                if d.is_dir() and d.stat().st_mtime < limit:
                    shutil.rmtree(d, ignore_errors=True)
            except OSError:
                continue
    except OSError:
        pass


def photo_folder(session_path: str | Path) -> Path:
    """Folder of the photos saved with a session file: `<session name>_photos` next to it."""
    session_path = Path(session_path)
    return session_path.parent / (session_path.stem + PHOTOS_SUFFIX)


def read_manifest(folder: Path) -> dict | None:
    """The list of a photo folder saved with a session; None if it is not one (or cannot be read)."""
    try:
        data = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        return None
    return data


def _saved_time(folder: Path, manifest: dict) -> float:
    try:
        t = float(manifest.get("saved"))
        if math.isfinite(t):
            return t
    except (TypeError, ValueError):
        pass
    return (folder / MANIFEST).stat().st_mtime


def remove_old_photo_folders(directory: str | Path, days: float = KEEP_DAYS) -> list[Path]:
    """Delete the photo folders saved with sessions in `directory` whose last save is older than `days` (only
    folders with their list of photos: nothing else is touched). Returns the folders deleted."""
    limit, removed = time.time() - days * 86400, []
    try:
        candidates = list(Path(directory).glob("*" + PHOTOS_SUFFIX))
    except OSError:
        return removed
    for d in candidates:
        try:
            manifest = read_manifest(d) if d.is_dir() else None
            if manifest is not None and _saved_time(d, manifest) < limit:
                shutil.rmtree(d, ignore_errors=True)
                removed.append(d)
        except OSError:
            continue
    return removed


_cache: PhotoCache | None = None


def photo_cache() -> PhotoCache:
    """The cache of this run (deleted at exit)."""
    global _cache
    if _cache is None:
        _cache = PhotoCache()
        atexit.register(_cache.clear)
    return _cache
