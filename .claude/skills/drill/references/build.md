# Drill Build Reference — `/drill` skill, `references/build.md`

> **Mark 4** (2026-09-02): moved from `_claude/guides/build_guide.md` into the `/drill` skill (user ruling: drill production is a skill used inside a subject's study session, not a mode). The §3.1 retry recipe is now **code** — `scripts/build_pdf.py` — and this file keeps the *why* (crash mechanism, font rules), the delegated-build brief rule, the locked-target rule and the layout rule. The passage template + H2MJSM sections (Mode A legacy) moved to an archive guide (not included in this public copy).
> Mark 3 (2026-06-12): quiet-build rule added — compiler output goes to a log file; only error lines + the acceptance verdict enter the chat transcript (token economy; 1,383 xelatex transcript lines logged in the month to 6/12). The script implements it.
> Mark 2 (2026-05-26): passage-template rule expanded (now archived).

---

## 1. Build = the script

```bash
python .claude/skills/drill/scripts/build_pdf.py <file.tex> [--out-dir DIR] [--fonts-dir DIR] [--fig-dir DIR] [--texinputs DIR ...] [--timeout SEC] [--passes 2] [--max-retries 6] [--keep-build] [--ignore-errors] [--verbose]
# inputs are explicit: fonts = the _claude/fonts/ folder (you supply the font) via OPENTYPEFONTS, figures = the subject's fig/ via TEXINPUTS; a missing font file / figure is reported as `FAIL inputs:` before anything runs. Every process has a timeout, the .xdv must come from the last pass, and the PDF is published through a unique temp name + atomic replace. Exit codes: the script's docstring.
```

Relative `\graphicspath` entries resolve from the `.tex` source directory. Their absolute
locations are passed to the compiler through TEXINPUTS, so a source can use a subject
subfolder such as `../../lms/...` while the build itself runs in scratch (2026-09-12).

What it does, in order:

1. Copies the `.tex` into a fresh temp build dir (the source dir never receives `.aux`/`.log`/`.xdv` clutter).
2. `xelatex -no-pdf -interaction=nonstopmode` → a stable `.xdv` (this step does not crash). `--passes 2` only when cross-references / page-refs must settle. Any `!` line in the log fails the build (printed verbatim) unless `--ignore-errors`.
3. `miktex-dvipdfmx -q -E -o <name>.pdf <name>.xdv`, retried up to `--max-retries` times; a PDF is accepted **only** when the command exits 0 **and** the file ends with `%%EOF`.
4. Lock-safe copy into the output dir — written under a temp name and swapped in with `os.replace`; a reader holding the target (Adobe Reader) yields `LOCKED` (exit 3) with the built PDF left in the build dir, never a failed build.
5. Deletes the build dir on success (`--keep-build` keeps it; failures always keep it and print the log path).

Output dir default: a source at `<X>/_claude/drills/F.tex` → `<X>/drills/F.pdf` (legacy `_claude/passages/` → `passages/`); anything else needs `--out-dir`. In a task worktree that default resolves inside the worktree, which is where the verified PDF is committed together with its source; never point `--out-dir` at the primary checkout (`_claude/guides/git_guide.md`). Verdict line: `OK <pdf> (N pages, dvipdfmx attempt k/6)`. Exit codes: 0 ok · 1 usage / xelatex · 2 dvipdfmx · 3 locked.

**Quiet builds (token economy)**: never stream compiler output into the transcript — the script prints the verdict plus `!` lines only; the full logs stay on disk for diagnosis. The same rule binds any manual fallback run.

**Manual fallback** (only if the script itself cannot run): in a temp dir, `xelatex -no-pdf -interaction=nonstopmode <file>` (log to a file), then loop `miktex-dvipdfmx -q -E -o <file>.pdf <file>.xdv` until exit 0 + `%%EOF` (≤ ~6×; no need to re-run xelatex), copy the verified PDF to `…/drills/` **before** reading it back, delete the temp files. **Never trust the xelatex exit code alone** — verify `%%EOF` + the expected page count. Compiler: `xelatex` (MiKTeX). Font path: `<repo root>/_claude/fonts/` (the reader installs Source Han Serif KR there; the font is not included in this public copy). Do not just "run xelatex twice" — plain double-xelatex hits the crash below.

Revision cycle: edit the source `.tex` in `<term>/<subject>/_claude/drills/` (source of truth, git-tracked) → rerun the script → commit the rebuilt PDF with the source (output-folder PDFs are tracked build outputs).

---

## 2. Why: the `miktex-dvipdfmx` crash

**Known issue (verified 2026-05-30, evidence-based — replaces the earlier "MiKTeX update-nag" theory):** `xelatex` finishes typesetting all pages and prints `Output written … (N pages)`, then exits **1** with *"Sorry, but xelatex.exe did not succeed … to get MiKTeX going again."* — intermittently (~⅓ of builds). The MiKTeX log (`%LOCALAPPDATA%\MiKTeX\miktex\log\xelatex.log`) shows every such failure is `FATAL xelatex.core … miktex-dvipdfmx.exe exitCode=3221225477` = `0xC0000005` (**access violation**): the `miktex-dvipdfmx` child (the `.xdv`→PDF writer) **crashes** while building the **ToUnicode CMap for embedded CJK TrueType fonts** (H2MJSM / Malgun Gothic). Non-deterministic on identical input (a dvipdfmx memory bug, MiKTeX 26.5), so a re-run usually works. The `"…have not checked for MiKTeX updates"` log line is a **red herring** — it prints on successful runs too; do **not** chase it (updating / `initexmf` does nothing).

Splitting the build into `xelatex -no-pdf` + `dvipdfmx` lets the cheap writer step be retried instead of the whole compile. (If `xelatex` is ever run without `-no-pdf`, the same retry-until-`%%EOF` logic applies.)

---

## 3. Font rule — Latin main font; CJK only via `\kw{}` / `\ko{}`

**Drills use a Latin main font; CJK only for the allowlisted Korean terms and verbatim Korean originals.** Set `\setmainfont{Latin Modern Roman}` (real bold/italic, no CID-TrueType embedding) and wrap each Korean span in `\kw{...}` (exam terms) or a body-level `\ko{...}` (verbatim originals) → a static CFF Korean OTF. The dvipdfmx crash chance scales with the number of embedded **CID-TrueType subsets** (each triggers its own ToUnicode-CMap build = one more roll of the dice), so minimising them ≈ eliminates it. An H2MJSM main font embeds many — especially with `AutoFakeBold`/`AutoFakeSlant`, which synthesise extra bold/slant subsets; a Latin main font embeds none, leaving only the few Korean subsets — and a **static CFF** CJK font embeds those as CIDFontType0, dodging the crash entirely.

*Evidence: 2026-05-30 per-configuration crash-rate trials on an archived drill (Latin main + static-CFF `\kw` = 0/15, deterministic — the current guaranteed-zero setup; the trial record is not included in this public copy).*

*CJK font for `\kw` / `\ko` — static CFF OTF, kept in `_claude/fonts/` (set 2026-05-30; not included in this public copy — install Source Han Serif KR and put the `.otf` there):* `\newfontfamily\kfont{SourceHanSerifKR-Regular.otf}[Path=…/_claude/fonts/]`, then `\kw` → `\kfont` (Source Han Serif KR = Noto Serif CJK KR; OFL; **static, CFF**). dvipdfmx embeds it as **CIDFontType0** (log: `Creating GID-to-CID mapping`, *not* the crashing `ToUnicode CMap` for a CJK TrueType), so a full drill rebuild verified **0/15 crashes, CIDFontType2=0** — the retry loop is now only a safety net. **Do NOT use `NotoSansKR-VF` / `NotoSerifKR-VF`**: both are installed in `C:\Windows\Fonts` but are **variable fonts**, which this `miktex-dvipdfmx` cannot embed (`warning: Invalid TTC index`) → **100% crash (15/15)**. **Malgun Gothic** (static TrueType) is an acceptable *fallback* only (CIDFontType2 → very low crash rate but needs the retry net; not guaranteed-zero). The template (`assets/sample_drill.tex`) already carries this setup — the rule matters when a body-level macro or a figure package adds a font.

---

## 4. Delegated-build briefs — required recompute section (2026-08-03, audit)

Every build draft/brief handed to a worker pairs its **do-not-change list** with a **derived-fields-to-recompute list** (item counts, rosters, page targets, dates — anything computed FROM the content being edited). A brief missing the recompute section is incomplete: restraint without a recompute list preserves stale metadata (the "7 problems" incident, 2026-07-27).

---

## 5. Locked-target guard (2026-08-03, audit)

A reader app must never fail a build: the script builds under a temp name and swaps on success, and reports `LOCKED` instead of overwriting a held file — ask the user to close the viewer, then rerun. Never ship a PDF whose `.tex`/`.typ` source is not saved and tracked (`check_structure.py` INV12 warns on orphans).

---

## 6. Drill PDF layout

**Page-separated**: each problem occupies its own page (problem body + `\workspace{mm}` hand-solve box); the next `\prob` issues the `\clearpage`. Never omit `\workspace`. Lean format (user ruling 2026-07-26): the rendered PDF holds problem + workspace pages only — solutions and evidence live as `%` comments in the `.tex`. `\sol` (a `\clearpage` + "Solution to Problem N" header reading `\probnum`) and `\ans` remain defined for legacy drills only.
