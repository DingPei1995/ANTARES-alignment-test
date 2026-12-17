# Notes for Claude

## Two repositories: develop here, publish the user part (owner, 2026-12-17)

This repository (DingPei1995/ANTARES-quickalignment) is PRIVATE: all the development happens here (code, tests,
devtools, reports and memos, OpticsGeometry). The PUBLIC repository DingPei1995/ANTARES-stage-alignment holds only
what users and staff run and read (the `PUBLIC` list of `devtools/publish_public.py`; DEVELOPMENT.md). After a change
to a published path, publish it (`python devtools/publish_public.py` with the public checkout next to this one, then
commit and push there, merged into its `main`); ANTARES-srv copies from the public repository. Public files never
link to or name private paths (memos, tests, tools): `tests/test_publish.py` checks it; development details go to
DEVELOPMENT.md.

User documents (README files, the user and staff guides and their PDFs, docs/correction_buttons_en.md) are in English
only (owner, 2026-12-17: no Chinese or French versions). The rule below on Chinese and English versions concerns the
reports and memos of docs/reports/ only. The guide PDFs embed the screenshots that are mostly photos as JPEG
(devtools/build_guides.py): rebuild them after a change of a guide or a screenshot.

## Numbers: always the standard format, never the system locale

The program runs on Windows machines set to other languages (e.g. French, where
the decimal separator is ","). Numbers must always be shown and read in the
standard format (`1234.5`, no group separator), unless a task explicitly asks
for the system format.

Whenever code shows, reads, parses or writes numbers, check whether it follows
the standard format or the system settings, and default to the standard one:

- Qt: `src/quickalignment/ui/_qt.py` sets `QLocale.c()` as the default locale on
  import (`use_standard_numbers()`). New windows/entry points must import Qt via
  `._qt`, and never call `setLocale(QLocale.system())` or a language locale on
  spin boxes, validators or `QLocale().toString()`.
- Python: use `float()`, `int()`, f-strings / `format()`; never `locale.atof`,
  `locale.format_string`, `locale.setlocale` or the `"n"` format spec.
- matplotlib: keep `axes.formatter.use_locale` False (the default).
- Files (sessions, configs, CSV): write and read with "." only.

## Agent interface: ARPES viewer is the reference

The MCP server (`src/quickalignment/agent/mcp_server.py`) follows the conventions of ARPES viewer's
`arpes_viewer/agent/protocol.py` (protocol versions, `readOnlyHint`, tool errors, error texts). After changing a
tool, the agent API or the workflow text:

1. put a new tool that changes anything in `ACTING` (mcp_server.py);
2. run `python -m quickalignment.agent.catalog --write` (with `src/` on the path) to regenerate
   `src/quickalignment/agent/API.md`; `tests/test_catalog.py` fails while it is out of date.

## Reports and memos: all in `docs/reports/`, English for every Chinese one

- Every new report or memo (and any update) goes to `docs/reports/`, named `YYYY-MM-DD_<topic>[_memo]_<lang>.md`
  (plus its PDF next to it), `<lang>` = `en` or `zh`: the language is always in the file name. Never put one in
  `RealSampleCalibration/docs/`, `OpticsGeometry/` or elsewhere.
- Every Chinese document (`_zh`) has an English version (`_en`) with the same content; write or update both in the
  same commit, and link each to the other at the top. A PDF made from a Chinese memo gets an English PDF too
  (`python docs/reports/src/memo_to_pdf.py <memo_en.md>`).
- Its scripts, data and figures go to `docs/reports/src/<topic>_YYYY-MM-DD/`; scripts find the repository root with
  `Path(__file__).resolve().parents[4]` (file in that subfolder: `parents[3]` is `docs/`) and write the PDF to
  `docs/reports/`.
- Add the file to the table in `docs/reports/README.md`.
- Update the issue lists in the same commit, in both languages (`ISSUES_OPEN_en.md` / `_zh.md`,
  `ISSUES_RESOLVED_en.md` / `_zh.md`): new open points go to ISSUES_OPEN; points the new work solves move from there to
  ISSUES_RESOLVED, with the date and how they were solved.
