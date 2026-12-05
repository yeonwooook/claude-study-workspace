#!/usr/bin/env python3
"""Build a drill PDF from a .tex source -- the dvipdfmx-safe recipe as code.

Part of the /drill skill (.claude/skills/drill/, 2026-09-02). Replaces the manual recipe
that lived in build_guide.md section 3.1 (2026-05-30 -> 2026-09-02): `xelatex -no-pdf`
produces a stable .xdv, then `miktex-dvipdfmx` is retried until it exits 0 AND the PDF
ends with %%EOF -- the writer crashes intermittently (0xC0000005) while building
ToUnicode CMaps for CID-TrueType fonts (references/build.md section 2).

Usage:
    python .claude/skills/drill/scripts/build_pdf.py <file.tex> [--out-dir DIR]
           [--fonts-dir DIR] [--fig-dir DIR] [--texinputs DIR ...] [--timeout SEC]
           [--passes N] [--max-retries N] [--keep-build] [--ignore-errors] [--verbose]

Inputs are explicit (2026-09-07). The build runs in a temp dir holding only the
.tex; everything else reaches xelatex through kpathsea search paths set for the run:
  * fonts   -- OPENTYPEFONTS / TTFONTS = --fonts-dir (default: the nearest `_claude/fonts/`
               above the source, i.e. the repository's font folder), so a template
               names a font FILE (`SourceHanSerifKR-Regular.otf`) with no `[Path=...]`
  * figures -- TEXINPUTS = the source's own folder + --fig-dir (default: the subject's
               `fig/` when the source sits under `<X>/_claude/drills|passages/`) + every
               --texinputs dir, plus declared graphicspath directories resolved against
               the source folder, so `\\includegraphics{name}` and a relative `\\input`
               resolve without an absolute `\\graphicspath`
A drill that still carries absolute `[Path=...]` / `\\graphicspath{{C:/...}}` lines keeps
working; those locations are checked for existence too. Before anything runs, every font
file and figure the source names is looked up; a missing one is reported as `FAIL inputs:`
with the search dirs, and no build starts.

Output dir default: the source's subject root -- `<X>/_claude/drills/F.tex` builds to
`<X>/drills/F.pdf` (legacy `<X>/_claude/passages/` -> `<X>/passages/`). Any other source
location needs --out-dir.

Exit codes: 0 built and copied | 1 usage, missing tool or input, or xelatex failure (nonzero
exit, timeout, or `!` lines without --ignore-errors) | 2 dvipdfmx never produced a valid
PDF | 3 built but the target is locked (PDF left in the build dir, path printed) |
4 built but publishing failed for another I/O reason (PDF left in the build dir).
Every process has a finite --timeout; the .xdv used must come from the last
xelatex pass; the published file is written through a unique temp name in the target dir
and an atomic replace, so two builds of one target never mix and the last good PDF survives
a failed build. Quiet by default (token economy): one verdict line + any `!` error lines
from the xelatex log; full logs stay in the build dir, which is deleted on success unless
--keep-build and always kept on failure.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = ("xelatex", "miktex-dvipdfmx")
FONT_RE = re.compile(
    r"\\(?:setmainfont|setsansfont|setmonofont|newfontfamily\\?\w*)\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}(?:\s*\[([^\]]*)\])?"
)
GRAPHICSPATH_RE = re.compile(r"\\graphicspath\s*\{((?:\s*\{[^}]*\}\s*)+)\}")
INCLUDEGRAPHICS_RE = re.compile(r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}")
IMAGE_EXTS = (".pdf", ".png", ".jpg", ".jpeg", ".eps")


def default_out_dir(tex: Path) -> Path | None:
    """<X>/_claude/drills/F.tex -> <X>/drills ; <X>/_claude/passages/F.tex -> <X>/passages."""
    root = subject_root(tex)
    return root / tex.parent.name if root else None


def subject_root(tex: Path) -> Path | None:
    parent = tex.parent
    if parent.parent.name == "_claude" and parent.name in ("drills", "passages"):
        return parent.parent.parent
    return None


def default_fonts_dir(tex: Path) -> Path | None:
    """The nearest `_claude/fonts/` above the source -- the repository's font folder,
    present in every worktree."""
    for d in tex.resolve().parents:
        cand = d / "_claude" / "fonts"
        if cand.is_dir():
            return cand
    return None


def uncommented(text: str) -> str:
    """The source with every %-comment stripped (an escaped \\% is not a comment)."""
    out = []
    for ln in text.splitlines():
        cut = re.search(r"(?<!\\)%", ln)
        out.append(ln[:cut.start()] if cut else ln)
    return "\n".join(out)


def referenced_inputs(text: str):
    """(fonts, graphicspath dirs, figures) the source names, comments excluded.
    fonts = [(file name, explicit Path= dir or None)] for fonts given as a FILE (with an
    extension); a family given by name (`Latin Modern Roman`) is a system font, not checked."""
    src = uncommented(text)
    fonts = []
    for m in FONT_RE.finditer(src):
        name = m.group(1).strip()
        if not re.search(r"\.(otf|ttf|ttc)$", name, re.I):
            continue
        pm = re.search(r"Path\s*=\s*([^,\]]+)", m.group(2) or "")
        fonts.append((name, pm.group(1).strip() if pm else None))
    fig_dirs = []
    for m in GRAPHICSPATH_RE.finditer(src):
        fig_dirs += [d.strip() for d in re.findall(r"\{([^}]*)\}", m.group(1)) if d.strip()]
    figures = [m.group(1).strip() for m in INCLUDEGRAPHICS_RE.finditer(src)]
    return fonts, fig_dirs, figures


def find_figure(name: str, dirs: list[Path]) -> Path | None:
    cands = [name] if Path(name).suffix else [name + e for e in IMAGE_EXTS]
    for c in cands:
        if Path(c).is_absolute():
            if Path(c).is_file():
                return Path(c)
            continue
        for d in dirs:
            if (d / c).is_file():
                return d / c
    return None


def preflight(tex: Path, fonts_dir: Path | None, search_dirs: list[Path]) -> list[str]:
    """Problems that make the build pointless, as readable lines; [] when everything resolves."""
    text = tex.read_text(encoding="utf-8", errors="replace")
    fonts, fig_dirs, figures = referenced_inputs(text)
    problems = []
    for name, explicit in fonts:
        where = [Path(explicit)] if explicit else ([fonts_dir] if fonts_dir else [])
        if not any((d / name).is_file() for d in where):
            problems.append(
                f"font file {name!r} not found in "
                + (", ".join(str(d) for d in where) or "(no --fonts-dir and no _claude/fonts/ above the source)")
            )
    gdirs = []
    for d in fig_dirs:
        p = tex.parent / d  # an absolute entry replaces tex.parent: main() joins the same way
        if p.is_dir():
            gdirs.append(p)
        else:
            problems.append(f"\\graphicspath dir {d!r} does not exist")
    for name in figures:
        if find_figure(name, gdirs + search_dirs) is None:
            problems.append(f"figure {name!r} not found in " + ", ".join(str(d) for d in gdirs + search_dirs))
    return problems


def kpathsea_env(fonts_dir: Path | None, search_dirs: list[Path]) -> dict:
    """The run's environment: our dirs first, then a trailing separator = kpathsea's default
    search path, then whatever the caller already had in the variable."""
    env = dict(os.environ)
    sep = os.pathsep
    if fonts_dir:
        for var in ("OPENTYPEFONTS", "TTFONTS"):
            env[var] = str(fonts_dir) + sep + env.get(var, "")
    env["TEXINPUTS"] = sep.join(str(d) for d in search_dirs) + sep + env.get("TEXINPUTS", "")
    return env


def run(cmd: list[str], cwd: Path, log: Path, env: dict, timeout: float) -> int | None:
    """Exit code, or None when the process hit the timeout (it is killed; the log says so)."""
    with open(log, "ab") as fh:
        fh.write(("\n$ " + " ".join(cmd) + "\n").encode("utf-8"))
        fh.flush()
        try:
            proc = subprocess.run(cmd, cwd=str(cwd), stdout=fh, stderr=subprocess.STDOUT,
                                  env=env, timeout=timeout)
        except subprocess.TimeoutExpired:
            fh.write(f"\n[build_pdf] TIMEOUT after {timeout:.0f}s -- process killed\n".encode("utf-8"))
            return None
    return proc.returncode


def error_lines(log: Path) -> list[str]:
    try:
        text = log.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return [ln.rstrip() for ln in text.splitlines() if ln.startswith("!")]


def page_count(xelatex_log: Path, pdf: Path) -> int | None:
    try:
        text = xelatex_log.read_text(encoding="utf-8", errors="replace")
        m = re.findall(r"Output written on .*?\.xdv \((\d+) pages?", text)
        if m:
            return int(m[-1])
    except OSError:
        pass
    try:
        import pypdf  # optional

        return len(pypdf.PdfReader(str(pdf)).pages)
    except Exception:
        return None


def ends_with_eof(pdf: Path) -> bool:
    try:
        with open(pdf, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - 32))
            tail = fh.read().rstrip()
        return tail.endswith(b"%%EOF")
    except OSError:
        return False


def publish(pdf: Path, target: Path) -> int:
    """Copy the built PDF over the target through a unique temp name + atomic replace.
    0 ok | 3 target locked | 4 other I/O failure. The old PDF survives every failure."""
    tmp = None
    try:
        fd, name = tempfile.mkstemp(prefix=f".{target.stem}.", suffix=".building", dir=str(target.parent))
        os.close(fd)
        tmp = Path(name)
        shutil.copyfile(pdf, tmp)
        os.replace(tmp, target)
        return 0
    except PermissionError:
        code, why = 3, f"LOCKED target {target} is held open (reader?)"
    except OSError as exc:
        code, why = 4, f"FAIL publish: {exc}"
    if tmp is not None:
        try:
            tmp.unlink()
        except OSError:
            pass
    print(f"{why} -- built PDF left at {pdf}")
    return code


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tex", help="drill .tex source")
    ap.add_argument("--out-dir", help="where the PDF lands (default: subject root drills/ or passages/)")
    ap.add_argument("--fonts-dir", help="font FILES named by the source (default: nearest _claude/fonts/ above it)")
    ap.add_argument("--fig-dir", help="figure dir (default: the subject's fig/ when it exists)")
    ap.add_argument("--texinputs", action="append", default=[], metavar="DIR", help="extra search dir (repeatable)")
    ap.add_argument("--timeout", type=float, default=600.0, help="seconds per xelatex / dvipdfmx process")
    ap.add_argument("--passes", type=int, default=1, help="xelatex passes (2 when cross-refs must settle)")
    ap.add_argument("--max-retries", type=int, default=6, help="dvipdfmx attempts before giving up")
    ap.add_argument("--keep-build", action="store_true", help="keep the temp build dir on success")
    ap.add_argument("--ignore-errors", action="store_true", help="build from the .xdv even if xelatex exited nonzero / printed `!` lines")
    ap.add_argument("--verbose", action="store_true", help="also print the xelatex 'Output written' line")
    args = ap.parse_args()

    tex = Path(args.tex).resolve()
    if not tex.is_file() or tex.suffix.lower() != ".tex":
        print(f"FAIL usage: not a .tex file: {tex}")
        return 1
    out_dir = Path(args.out_dir).resolve() if args.out_dir else default_out_dir(tex)
    if out_dir is None:
        print("FAIL usage: source is not under <X>/_claude/drills|passages/ -- pass --out-dir")
        return 1

    missing_tools = [t for t in TOOLS if shutil.which(t) is None]
    if missing_tools:
        print(f"FAIL tool: {', '.join(missing_tools)} not on PATH (MiKTeX)")
        return 1

    fonts_dir = Path(args.fonts_dir).resolve() if args.fonts_dir else default_fonts_dir(tex)
    if args.fonts_dir and not fonts_dir.is_dir():
        print(f"FAIL usage: --fonts-dir {fonts_dir} is not a directory")
        return 1
    root = subject_root(tex)
    if args.fig_dir:
        fig_dir = Path(args.fig_dir).resolve()
        if not fig_dir.is_dir():
            print(f"FAIL usage: --fig-dir {fig_dir} is not a directory")
            return 1
    else:
        fig_dir = root / "fig" if root and (root / "fig").is_dir() else None
    extras = [Path(d).resolve() for d in args.texinputs]
    for d in extras:
        if not d.is_dir():
            print(f"FAIL usage: --texinputs {d} is not a directory")
            return 1
    search_dirs = [tex.parent] + ([fig_dir] if fig_dir else []) + extras

    problems = preflight(tex, fonts_dir, search_dirs)
    if problems:
        print("FAIL inputs:")
        for p in problems:
            print("  " + p)
        print(f"  search dirs: fonts={fonts_dir}  tex/fig={[str(d) for d in search_dirs]}")
        return 1
    # The compiler runs in a scratch directory, while preflight resolves relative
    # graphicspath entries from tex.parent. Give both stages the same actual inputs.
    _, declared_dirs, _ = referenced_inputs(tex.read_text(encoding="utf-8", errors="replace"))
    graphic_dirs = [(tex.parent / d).resolve() for d in declared_dirs]
    env = kpathsea_env(fonts_dir, list(dict.fromkeys(graphic_dirs + search_dirs)))

    out_dir.mkdir(parents=True, exist_ok=True)
    stem = tex.stem
    build = Path(tempfile.mkdtemp(prefix=f"drill_{stem}_"))
    shutil.copyfile(tex, build / tex.name)
    xlog = build / "_xelatex.log"
    dlog = build / "_dvipdfmx.log"
    xdv = build / f"{stem}.xdv"
    pdf = build / f"{stem}.pdf"

    # 1. xelatex -no-pdf -> .xdv (this step does not crash)
    rc: int | None = 0
    for _ in range(max(1, args.passes)):
        if xdv.exists():
            xdv.unlink()  # the .xdv must come from THIS pass, never a leftover
        rc = run(["xelatex", "-no-pdf", "-interaction=nonstopmode", tex.name], build, xlog, env, args.timeout)
    errs = error_lines(xlog)
    for ln in errs:
        print(ln)
    if rc is None:
        print(f"FAIL xelatex timed out after {args.timeout:.0f}s; log: {xlog}")
        return 1
    if not xdv.is_file():
        print(f"FAIL xelatex produced no .xdv (exit {rc}); log: {xlog}")
        return 1
    if rc != 0 and not args.ignore_errors:
        print(f"FAIL xelatex exited {rc}; log: {xlog} (--ignore-errors builds from the .xdv anyway)")
        return 1
    if errs and not args.ignore_errors:
        print(f"FAIL xelatex reported {len(errs)} error line(s); log: {xlog} (use --ignore-errors to build anyway)")
        return 1
    if args.verbose:
        text = xlog.read_text(encoding="utf-8", errors="replace")
        for ln in text.splitlines():
            if ln.startswith("Output written"):
                print(ln.rstrip())

    # 2. dvipdfmx, retried until exit 0 AND %%EOF; a timeout counts as a failed attempt
    attempts = 0
    ok = False
    for attempts in range(1, max(1, args.max_retries) + 1):
        if pdf.exists():
            pdf.unlink()
        rc = run(["miktex-dvipdfmx", "-q", "-E", "-o", pdf.name, xdv.name], build, dlog, env, args.timeout)
        if rc == 0 and pdf.is_file() and ends_with_eof(pdf):
            ok = True
            break
    if not ok:
        print(f"FAIL dvipdfmx never produced a valid PDF in {attempts} attempt(s); logs: {dlog}")
        return 2

    pages = page_count(xlog, pdf)

    # 3. publish: unique temp name in the target dir, then atomic replace
    target = out_dir / f"{stem}.pdf"
    code = publish(pdf, target)
    if code:
        return code

    if not args.keep_build:
        shutil.rmtree(build, ignore_errors=True)
    pg = f"{pages} pages" if pages is not None else "page count unknown"
    print(f"OK {target} ({pg}, dvipdfmx attempt {attempts}/{args.max_retries})")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError as exc:  # anything the pre-flight could not foresee still exits by contract
        print(f"FAIL io: {exc}")
        sys.exit(4)
