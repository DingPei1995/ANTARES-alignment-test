"""Publish the user-facing part of this (private) repository to the public one, DingPei1995/ANTARES-stage-alignment.

The public repository holds only what users and beamline staff run and read: the programs (QuickAlignment,
RealSampleCalibration, the MCP server of Agent), the shared code, the configurations and their guides. Development
(tests, reports and memos, tools, OpticsGeometry, CLAUDE.md, DEVELOPMENT.md) stays here. ANTARES-srv copies the code
and the configurations from the public repository (its devtools/sync_upstream.py): publish before syncing it.

What it does, in a checkout of the public repository (default ../ANTARES-stage-alignment):
* copies every file of PUBLIC tracked by git here (same path);
* deletes the files tracked there that are not in PUBLIC here (a file removed here, or left private);
* nothing else: it does not commit or push (review `git status` there, then commit and push).

Before copying, it checks that no public Markdown file links to a path that is not published (a link to a memo,
a test...): tests/test_publish.py runs the same check.

Usage:  python devtools/publish_public.py [--public DIR] [--check]
        --check: only say what would change (exit code 1 if anything would).
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# published paths (files or folders), relative to the repository root
PUBLIC = (
    ".gitignore", "README.md", "requirements.txt", "pyproject.toml",
    "src", "configs", "QuickAlignment", "RealSampleCalibration", "Agent",
    "docs/correction_buttons_en.md", "docs/correction_buttons_zh.md", "docs/images",
)
# never published, even inside a public folder
PRIVATE_INSIDE = ("__pycache__",)

_LINK = re.compile(r"\]\(([^)#\s]+)")
# a path written as text (often in a code span, e.g. `python devtools/x.py`)
_CODE = re.compile(r"(?<![\w/.-])((?:\.\./)*(?:docs/|tests/|devtools/|OpticsGeometry\b|CLAUDE\.md|DEVELOPMENT\.md)"
                   r"[^`\s)\]'\"，。（）]*)")


def is_public(rel: str) -> bool:
    rel = rel.replace("\\", "/")
    if any(part in PRIVATE_INSIDE for part in rel.split("/")):
        return False
    return any(rel == p or rel.startswith(p + "/") for p in PUBLIC)


def tracked(root: Path) -> list[str]:
    out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def _published(target: Path, root: Path) -> bool | None:
    """Whether a path is published (None: outside the repository)."""
    try:
        rel = target.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None
    return rel == "." or is_public(rel) or any(p.startswith(rel + "/") for p in PUBLIC)


def private_links(root: Path = ROOT, files=None) -> list[str]:
    """Links and paths written as text in the public Markdown files that point to a path not published."""
    out = []
    for rel in files if files is not None else tracked(root):
        if not rel.endswith(".md") or not is_public(rel):
            continue
        path = root / rel
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            links = [m.span(1) for m in _LINK.finditer(line)]
            for m in _LINK.finditer(line):
                t = m.group(1)
                if "://" in t or t.startswith("mailto:"):
                    continue
                if _published(path.parent / t, root) is False:
                    out.append(f"{rel}:{i}: {t}")
            for m in _CODE.finditer(line):
                if any(a <= m.start(1) < b for a, b in links):  # the target of a link: checked above
                    continue
                t = m.group(1)
                # a path written as text: relative to the file's folder or to the repository root
                # (relative to the file only if it is there: e.g. docs/USER_GUIDE_*.md in QuickAlignment/)
                near = path.parent / t
                here = _published(near, root) if (near.exists() or any(near.parent.glob(near.name))) else False
                if here is False and _published(root / t, root) is False:
                    out.append(f"{rel}:{i}: `{t}`")
    return out


def plan(public: Path) -> tuple[list[str], list[str]]:
    """(files to copy because they are new or differ, files to delete) in the public checkout."""
    mine = [p for p in tracked(ROOT) if is_public(p)]
    copy = [p for p in mine if not (public / p).is_file() or (public / p).read_bytes() != (ROOT / p).read_bytes()]
    theirs = tracked(public)
    delete = sorted(set(theirs) - set(mine))
    return copy, delete


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--public", default=str(ROOT.parent / "ANTARES-stage-alignment"),
                    help="checkout of the public repository (default ../ANTARES-stage-alignment)")
    ap.add_argument("--check", action="store_true", help="only say what would change")
    a = ap.parse_args(argv)
    public = Path(a.public).resolve()
    if public == ROOT or not (public / ".git").exists():
        print(f"Not a checkout of the public repository: {public}")
        return 2
    bad = private_links()
    if bad:
        print("Public files link to paths that are not published (fix them first):")
        print("\n".join("  " + b for b in bad))
        return 2
    copy, delete = plan(public)
    for p in copy:
        print(("would copy  " if a.check else "copied      ") + p)
    for p in delete:
        print(("would delete" if a.check else "deleted     ") + " " + p)
    if a.check:
        return 1 if copy or delete else 0
    for p in copy:
        (public / p).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / p, public / p)
    for p in delete:
        (public / p).unlink(missing_ok=True)
        folder = (public / p).parent
        while folder != public and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
            folder = folder.parent
    print(f"{len(copy)} copied, {len(delete)} deleted in {public}: review there (git status), commit and push.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
