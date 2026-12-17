"""The public repository (ANTARES-stage-alignment) gets only the user-facing part: devtools/publish_public.py."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "devtools"))

import publish_public as pub  # noqa: E402


def test_public_files_do_not_point_to_private_ones():
    assert pub.private_links() == []


def test_published_paths():
    for rel in ("README.md", "src/quickalignment/core/session.py", "configs/optics_vs_hv.json",
                "QuickAlignment/docs/pdf/QuickAlignment_user_guide_en.pdf", "RealSampleCalibration/RealSampleCalibration.py",
                "Agent/quickalignment_mcp.py", "docs/correction_buttons_en.md", "docs/images/spem_compare.png"):
        assert pub.is_public(rel), rel
    for rel in ("tests/test_publish.py", "devtools/publish_public.py", "docs/reports/README.md", "CLAUDE.md",
                "DEVELOPMENT.md", "OpticsGeometry/OpticsGeometry.py", "docs/rotation_formula/x.html",
                "src/quickalignment/__pycache__/x.pyc"):
        assert not pub.is_public(rel), rel


def test_private_links_are_found(tmp_path):
    (tmp_path / "QuickAlignment" / "docs").mkdir(parents=True)
    (tmp_path / "QuickAlignment" / "docs" / "USER_GUIDE_en.md").write_text("x")
    (tmp_path / "README.md").write_text(
        "[memo](docs/reports/m.pdf) · [guide](QuickAlignment/docs/USER_GUIDE_en.md) · run `python devtools/x.py`\n"
        "photo `tests/data/p.jpg`, [web](https://example.org/docs/reports/a)\n")
    (tmp_path / "QuickAlignment" / "README.md").write_text("sources `docs/USER_GUIDE_*.md`; [up](../tests/t.py)\n")
    found = pub.private_links(tmp_path, ["README.md", "QuickAlignment/README.md"])
    assert found == ["README.md:1: docs/reports/m.pdf", "README.md:1: `devtools/x.py`", "README.md:2: `tests/data/p.jpg`",
                     "QuickAlignment/README.md:1: ../tests/t.py"]
