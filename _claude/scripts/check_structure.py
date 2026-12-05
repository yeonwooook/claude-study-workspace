#!/usr/bin/env python3
"""Structure-invariant checker for the workspace repo.

Asserts a handful of rule<->reality invariants that are cheap to check and that
past audits caught only by hand. Run from anywhere inside the repo:

    python _claude/scripts/check_structure.py
    python _claude/scripts/check_structure.py --root <dir>   # check another checkout

EXIT CODES ("nothing to check" must never be reported as "checked, all
clear"; a run that could not read its inputs is INCOMPLETE, not a pass):

    0  the check ran completely and no HARD invariant FAILed (WARNs never fail it)
    1  the check ran completely and at least one HARD invariant FAILed
    2  the check could NOT be completed -- one or more ERROR lines; the FAIL/WARN
       counts printed with them are partial and prove nothing on their own

Output lines are `WARN <msg>`, `FAIL <msg>` and `ERROR <msg>`. The `FAIL ` prefix is
a contract: check_memory_sync.py (PostToolUse hook) greps for exactly that prefix.

REQUIRED INPUTS -- missing or unreadable, the run ends INCOMPLETE (exit 2):
  * a git repository containing --root (or the cwd), reachable with a working `git`
  * every git command the invariants issue (`ls-files`, `check-ignore`) exiting cleanly
  * `CLAUDE.md` (INV3) and `_claude/TERM.md`, including its `Current semester` line
    (INV8, INV11, INV12 and INV13, all through `current_term()`)
  * every path `git ls-files` reports, when an invariant reads it
OPTIONAL INPUTS skip silently and never fail the run: a scope with no `topics/` dir
(INV5's forward direction), a current-term output dir that does not exist (INV12), a boot
file an index routes to that is not on disk (INV15 counts it as nothing; INV5 reports it), a
scope with no `topics/units/` dir and no unit file named at boot (INV16).

SHARED HELPERS (three checks used to disagree about the same fact):
  * `current_term()` is the ONE source of the current term: it reads `_claude/TERM.md`
    once per run, and INV8, INV11, INV12 and INV13 all take the term from it. A term
    transition is therefore a TERM.md rewrite, never a script edit.
  * `is_archived()` decides "archived" by PATH COMPONENT, so a root `archive/...` and a
    nested `.../archive/...` (e.g. `_claude/guides/archive/`) are treated alike by INV2,
    INV10 and INV11 -- which previously used three different expressions, one of
    which ("/archive/" in a root-relative path) never matched anything.
  * INV5 checks BOTH directions of the index<->topics relation: a `topics/` file that
    the index never names, and an index row that routes to a file that is not there.
  * `_unfenced_lines()` hides fenced code blocks from the INV2 and INV11 line scans:
    example code quotes a name, it does not claim anything.

Since 2026-07-05 it also runs automatically on every git commit via
check_memory_sync.py (PostToolUse hook), which surfaces only the FAIL lines --
WARNs are visible on manual runs only.

Rationale (CLAUDE.md's own diagnosis): rules that need per-turn human attention with
no enforcement mechanism decay (XP, Mode G, the Korean-leak rule all died that way).
This converts the recurring "a guide/index says X while reality is Y" audit into a
mechanical, repeatable check -- the same move that made the Korean-leak hook stick.
"""
import argparse
import glob
import os
import re
import subprocess
import sys


class CheckError(Exception):
    """A precondition of a check could not be met: the run is INCOMPLETE, not passing."""


ROOT = None                        # set by run(); no git call at import time
fails, warns, errors = [], [], []
_TRACKED = None
_TERM = None


def _run(argv, cwd, stdin=None):
    """Run a command and return its CompletedProcess; a missing binary is a CheckError.

    Input and output are UTF-8 rather than the console code page: git writes index
    path bytes verbatim under `-z`, and those are UTF-8 whatever the console is.
    """
    try:
        return subprocess.run(argv, cwd=cwd, input=stdin, capture_output=True,
                              encoding="utf-8", errors="replace")
    except OSError as exc:
        raise CheckError("could not execute `%s`: %s" % (" ".join(argv), exc))


def _msg(out):
    """One-line diagnostic from a failed command."""
    return " ".join((out.stderr or out.stdout or "").split()) or "no output"


def _git(args):
    """Run git in ROOT and return stdout; a nonzero exit is a CheckError, never ''."""
    out = _run(["git"] + args, ROOT)
    if out.returncode != 0:
        raise CheckError("`git %s` failed (exit %d): %s"
                         % (" ".join(args), out.returncode, _msg(out)))
    return out.stdout


def repo_root(start=None):
    """Absolute toplevel of the repository holding `start` (default: the cwd).

    Never falls back to the cwd: run outside a repository, the old fallback made every
    tracked-file invariant vacuous and printed "0 failure(s)".
    """
    start = os.path.abspath(start) if start else os.getcwd()
    if not os.path.isdir(start):
        raise CheckError("repository not identified: %s is not a directory" % start)
    out = _run(["git", "rev-parse", "--show-toplevel"], start)
    if out.returncode != 0:
        raise CheckError("repository not identified at %s: %s" % (start, _msg(out)))
    top = out.stdout.strip()
    if not top:
        raise CheckError("repository not identified at %s: `git rev-parse "
                         "--show-toplevel` printed nothing" % start)
    return os.path.abspath(top)


def tracked_files():
    """Repo-relative path of every tracked file.

    NUL-separated: in line mode git octal-escapes and quotes non-ASCII, space- and
    quote-bearing paths ("2-2/\\355\\225\\234..."), so those paths never matched the
    directory they actually live in.
    """
    global _TRACKED
    if _TRACKED is None:  # 5 invariants call this; one subprocess is enough
        _TRACKED = [p for p in _git(["ls-files", "-z"]).split("\0") if p]
    return _TRACKED


def ignored_paths(relpaths):
    """The subset of `relpaths` git would ignore (the paths need not exist).

    One `git check-ignore --stdin -z` answers every path; a process per path was most of
    this checker's run time. check-ignore exits 0 = some ignored, 1 = none ignored,
    128 = the command itself failed; reading that 128 as "not ignored" turned a broken
    probe into a silent pass.
    """
    paths = list(relpaths)
    if not paths:
        return set()
    out = _run(["git", "check-ignore", "--stdin", "-z"], ROOT, stdin="\0".join(paths) + "\0")
    if out.returncode not in (0, 1):
        raise CheckError("`git check-ignore --stdin -z` failed (exit %d): %s"
                         % (out.returncode, _msg(out)))
    return {p for p in out.stdout.split("\0") if p}


def read(relpath):
    """Text of a REQUIRED input; unreadable (missing, permissions) is a CheckError.

    Every caller reads either a rule file or a path git itself listed as tracked, so
    returning "" on failure asserted the file says nothing -- which is how a missing
    CLAUDE.md passed INV3.
    """
    try:
        with open(os.path.join(ROOT, relpath), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError as exc:
        raise CheckError("required input %s could not be read: %s"
                         % (relpath, exc.strerror or exc))


TERM_SRC = "_claude/TERM.md"
TERM_PAT = re.compile(r"Current semester\**:\s*\**([0-9]-[A-Z0-9])\**")
TERM_SHAPED = re.compile(r"^[0-9]-[A-Za-z0-9]+$")   # _claude/STRUCTURE.md > Top-Level: 2-1, 2-S, 2-2


def current_term():
    """The current term folder, from `_claude/TERM.md` -- the single authority.

    INV8 (which folder is whitelisted), INV11 (which term a live index may call current),
    INV12 (which term's output dirs are scanned) and INV13 (current LMS records) read it
    here, so they cannot disagree at a transition; before, INV11 read TERM.md while INV8
    and INV12 carried the term hardcoded. TERM.md is a REQUIRED input: without it or its marker line,
    those checks have no authority to compare against and the run is INCOMPLETE.
    """
    global _TERM
    if _TERM is None:                  # shared by several invariants; one read is enough
        m = TERM_PAT.search(read(TERM_SRC))
        if not m:
            raise CheckError("required input %s has no `Current semester: <term>` line -- "
                             "the authority for this check is unreadable" % TERM_SRC)
        _TERM = m.group(1)
    return _TERM


def is_archived(relpath):
    """True if `archive` is a PATH COMPONENT of `relpath`.

    The one archive rule for INV2, INV10 and INV11. It covers the root archive
    (`archive/2-1/...`) and a nested one (`_claude/guides/archive/...`) alike, and it does
    NOT match a mere name fragment (`archived/`, `learner-archive.md`) the way a substring
    test would. INV2's old `"/archive/" in f` matched no root-relative path at all, so
    every archived file it was meant to skip was reported.
    """
    return "archive" in relpath.replace("\\", "/").split("/")


def is_memory_index(relpath):
    """True for a scope's `MEMORY.md` index: the one test INV4, INV5, INV10 and INV11 use."""
    return os.path.basename(relpath) == "MEMORY.md"


def _unfenced_lines(text):
    """Yield the lines of `text` that lie OUTSIDE fenced code blocks (``` ... ```).

    A name inside a snippet is an example, not a claim: the INV2 and INV11 scans read
    prose only. Fence lines themselves are not yielded; an unterminated fence
    hides the rest of the file, exactly as a markdown renderer would.
    """
    fenced = False
    for ln in text.splitlines():
        if ln.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            yield ln


# --- INV1 (FAIL): every _claude/ source dir must be able to TRACK a new .tex --------
# Catches the silent-source-loss class: a `.tex` authored where `.gitignore` has no
# `!` exception is dropped by `git add` with no error (the engmath1-class loss).
# Broadened 2026-06-11: probe EVERY dir that already holds a tracked .tex (catches
# hub subject roots / bizmodel hwN, not just drills/passages — the hw7 incident).
def inv1_tex_trackable():
    dirs = set()
    for f in tracked_files():
        m = re.match(r"((?:archive/)?[0-9]-[^/]+/[^/]+/_claude/(?:drills|passages))/", f)
        if m:
            dirs.add(m.group(1))
        if f.endswith(".tex"):
            dirs.add(os.path.dirname(f))
    probes = {d: d + "/__structurecheck__.tex" for d in dirs}
    ignored = ignored_paths(probes.values())
    for d in sorted(dirs):
        if probes[d] in ignored:
            fails.append("[INV1] a new .tex under %s/ would be GITIGNORED (silent source "
                         "loss). Add a `!%s/**/*.tex` exception to .gitignore." % (d, d))


# --- INV3 (FAIL): guides referenced in CLAUDE.md must exist -------------------------
def inv3_guides_exist():
    txt = read("CLAUDE.md")
    for g in sorted(set(re.findall(r"_claude/guides/([A-Za-z0-9_/\-]+\.md)", txt))):
        if not os.path.isfile(os.path.join(ROOT, "_claude/guides", g)):
            fails.append("[INV3] CLAUDE.md references _claude/guides/%s which does not exist." % g)


# --- INV2 (WARN): lowercase `memory.md` refs (renamed to MEMORY.md on 2026-05-29) ---
# Skipped under any archive/ (is_archived), where old names are legitimately quoted, and
# inside fenced code blocks, where the name belongs to an example command.
def inv2_memory_case():
    for f in tracked_files():
        if not f.endswith(".md"):
            continue
        if is_archived(f):
            continue
        for ln in _unfenced_lines(read(f)):
            # Skip lines that DOCUMENT the rename (they legitimately name the old file).
            if "MEMORY.md" in ln or "renamed" in ln.lower():
                continue
            if re.search(r"(?<![A-Za-z0-9_])memory\.md", ln):
                warns.append("[INV2] %s: stale lowercase 'memory.md' ref (now MEMORY.md)." % f)
                break


# --- INV4 (WARN): derived counts hardcoded in always-loaded MEMORY indexes ----------
def inv4_no_counts_in_index():
    pat = re.compile(r"\(\s*\d+\s+(?:entries|files|guides|drills|passages|subjects)\b")
    for f in tracked_files():
        if not is_memory_index(f):
            continue
        m = pat.search(read(f))
        if m:
            warns.append("[INV4] %s: hardcoded count '%s...)' in an index (drifts; "
                         "state 'on demand' with no number)." % (f, m.group(0)))


# --- INV5 (WARN): the MEMORY.md index and its topics/ dir must match, BOTH ways -----
# FORWARD -- a topic file the index never names. No topics/ file is exempt: the index's
# load column IS the boot manifest, so an unlisted file never gets read.
# REVERSE -- an index row routing to a file that is not on disk. Rule 0 step 3
# EXECUTES that column, so a dangling route is a boot that silently loads nothing; only
# `topics/` cells are resolved, since other cells legitimately name gitignored or external
# files. A struck-through cell (`~~...~~`) is a deliberate retirement, not a dangling route.
ROUTE_PAT = re.compile(r"`(topics/[^`]+\.md)`$")


def inv5_memory_index_sync():
    for mem in tracked_files():
        if not is_memory_index(mem):
            continue
        base = os.path.dirname(mem)                       # the _claude/ dir
        memtxt = read(mem)
        topics_abs = os.path.join(ROOT, base, "topics")
        if os.path.isdir(topics_abs):     # no topics/ dir = optional input, nothing to compare
            for p in sorted(glob.glob(os.path.join(topics_abs, "*.md"))):
                name = os.path.basename(p)
                if name not in memtxt and name[:-3] not in memtxt:
                    warns.append("[INV5] %s: topics/%s exists but is not referenced in the index." % (mem, name))
        if is_archived(mem):              # an archived index routes into a frozen tree
            continue
        for ln in memtxt.splitlines():
            row = ln.strip()
            if not row.startswith("|"):
                continue
            cells = [c.strip() for c in row.strip("|").split("|")]
            if len(cells) < 2 or "~~" in cells[0]:
                continue
            m = ROUTE_PAT.match(cells[0])
            if m and not os.path.isfile(os.path.join(ROOT, base, m.group(1))):
                warns.append("[INV5] %s: routes to %s which does not exist (Rule 0 step 3 "
                             "cannot load it)." % (mem, m.group(1)))


# --- INV6 (FAIL): no tracked-but-ignored files ---------------------------------------
# A file that is tracked while an ignore rule matches it is fragile: edits stay
# tracked, but new sibling files are silently dropped (the bizmodel hw7 incident,
# 2026-06-11). Fix by adding a `!` exception, not by force-adding.
def inv6_no_tracked_ignored():
    out = _git(["ls-files", "-z", "-i", "-c", "--exclude-standard"])
    for f in [p for p in out.split("\0") if p]:
        fails.append("[INV6] %s is TRACKED but matches a .gitignore rule — add a `!` "
                     "exception for its class so new siblings aren't silently ignored." % f)


# --- INV7: RETIRED; number reserved, not to be reused. -------------------------------


# --- INV8 (WARN): top-level layout matches STRUCTURE.md ------------------------------
# STRUCTURE.md whitelists the repo root; strays (root build dirs, temp files)
# accumulate silently otherwise (the _build_rs/_build_tmp2 incident, 2026-06-11).
# The TERM folder is NOT listed here: current_term() supplies it, so a term
# transition is a TERM.md rewrite and the whitelist needs no edit. A term-shaped folder
# TERM.md does not name gets the Term Lifecycle message instead of the generic stray one.
# .gitattributes (2026-09-24): marks the tracked build-output PDFs binary so the
# whitespace check and line-ending conversion leave them alone.
TOP_ALLOWED = {"AGENTS.md", "CLAUDE.md", "README.md", "LICENSE", "_claude", "archive",
               ".gitignore", ".gitattributes", ".claude", ".github", ".git"}


def inv8_toplevel_whitelist():
    term = current_term()
    try:
        entries = sorted(os.listdir(ROOT))
    except OSError as exc:
        raise CheckError("repository root %s could not be listed: %s"
                         % (ROOT, exc.strerror or exc))
    for entry in entries:
        if entry in TOP_ALLOWED or entry == term:
            continue
        if TERM_SHAPED.match(entry) and os.path.isdir(os.path.join(ROOT, entry)):
            warns.append("[INV8] top-level term folder %s is not the current term (%s says "
                         "%s): archive it under archive/ (STRUCTURE.md > Term Lifecycle, "
                         "term-end step 2), or rewrite %s first if the term has changed "
                         "(term-start step 3)." % (entry, TERM_SRC, term, TERM_SRC))
            continue
        warns.append("[INV8] unexpected top-level entry: %s (STRUCTURE.md Top-Level "
                     "whitelist — move, delete, or add to the map + TOP_ALLOWED)." % entry)


# --- INV10 (WARN): MEMORY.md load column uses the controlled vocabulary ----------------
# Rule 0 step 3 defers to the load column (2026-07-10), making it the per-mode boot
# manifest; free-text values were unparseable. Vocabulary (STRUCTURE.md > Memory Model):
# `always` | `mode:<X[,Y]>` | `on demand`, each + one optional (condition) parenthetical.
# X = a Mode Detection mode letter or `study` (the subject's study session — token added
# 2026-09-02, when every 2-2 index had invented its own "always in study sessions" phrasing).
LOAD_PAT = re.compile(
    r"^\**\s*(always|on[ -]demand|mode:[A-Za-z0-9,\-/ ]+?)\s*\**\s*(\(.*\))?\s*$",
    re.IGNORECASE)


def inv10_load_vocab():
    for mem in tracked_files():
        if not is_memory_index(mem) or is_archived(mem):
            continue
        for ln in read(mem).splitlines():
            if not ln.lstrip().startswith("| `"):
                continue
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) < 2:
                continue
            load = cells[-1]
            if not LOAD_PAT.match(load):
                warns.append("[INV10] %s: load column %r is not in the controlled "
                             "vocabulary (always | mode:<X[,Y]> with X a mode letter or study | on demand, + optional "
                             "one (condition) — STRUCTURE.md > Memory Model)." % (mem, load))


# --- INV11 (WARN): live MEMORY files must not claim an archived term is current --------
# The management MEMORY.md carried a stale "current term" claim across two term
# transitions in a file read at every boot (2026-08-03 audit, direction 41). Authority =
# current_term(), i.e. _claude/TERM.md "Current semester" (term state moved out of
# CLAUDE.md 2026-09-02) -- the same authority INV8 and INV12 use. A claim inside a fenced
# code block is an example, not a claim about this repository.
def inv11_stale_term_claims():
    cur = current_term()
    pat = re.compile(r"current\s+(?:term|semester)[^.\n]*?\b([0-9]-[A-Z0-9])\b",
                     re.IGNORECASE)
    for f in tracked_files():
        if not is_memory_index(f) or is_archived(f):
            continue
        for ln in _unfenced_lines(read(f)):
            for hit in pat.finditer(ln):
                if hit.group(1) != cur:
                    warns.append("[INV11] %s claims current term %s but %s says %s "
                                 "(stale-term drift in an always-loaded file)."
                                 % (f, hit.group(1), TERM_SRC, cur))


# --- INV12 (WARN): user-facing PDFs need a saved source --------------------------------
# A shipped drill PDF with no saved .tex source turned a layout tweak into a full
# recovery (2026-08-03 audit, a34). Scope: the current term's build-output dirs
# (STRUCTURE.md > File Storage), each read against the _claude/ dir its sources live in.
# Every output dir mirrors its source dir's name except examsets/: an exam-format set
# keeps its .tex in _claude/drills/ with the other drill sources (STRUCTURE.md >
# Canonical Subject Folder). An output dir that does not exist is an optional input:
# the glob is simply empty and nothing is checked.
INV12_SOURCE_DIRS = {"drills": "drills", "passages": "passages", "notes": "notes",
                     "primers": "primers", "studymaps": "studymaps", "examsets": "drills"}


def inv12_orphan_pdfs():
    term = current_term()
    for pdf in glob.glob(os.path.join(ROOT, term, "*", "*", "*.pdf")):
        rel = os.path.relpath(pdf, ROOT).replace("\\", "/")
        parts = rel.split("/")
        if len(parts) != 4:
            continue
        subj, outdir, name = parts[1], parts[2], os.path.splitext(parts[3])[0]
        srcname = INV12_SOURCE_DIRS.get(outdir)
        if srcname is None:
            continue
        srcdir = os.path.join(ROOT, term, subj, "_claude", srcname)
        if not any(os.path.isfile(os.path.join(srcdir, name + e))
                   for e in (".tex", ".typ", ".md")):
            warns.append("[INV12] %s/%s/%s/%s.pdf has no source in _claude/%s/ (orphan "
                         "artifact — a layout tweak becomes a rebuild-from-zero)."
                         % (term, subj, outdir, name, srcname))


# --- INV13 (FAIL): current-course LMS destinations must stay outside ref/ ---------
# STRUCTURE.md > Material filing (user ruling 2026-09-12).
# Read destination cells only: a note may legitimately compare a current deck with a
# historical copy in ref/. Originals are gitignored, so existence/content/hash checks
# remain a local filing duty, not a claim this check can make.
LOCAL_PATH_HEADERS = {"local path", "local file", "local", "filed as", "saved as"}
REF_PATH = re.compile(r"(?:^|[/\s`(])ref/", re.IGNORECASE)


def _local_path_cells(text):
    """Yield (line number, destination cell) from Markdown file-mapping tables.

    The prescribed header is 'local path'; recognize the previous 'filed as'/'saved as'
    labels too so an older record is checked before its header has been normalized.
    """
    column = None
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        row = line.strip()
        if row.startswith("```"):
            fenced = not fenced
            column = None
            continue
        if fenced:
            continue
        if not row.startswith("|"):
            column = None
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", row.strip("|"))]
        headers = [c.strip("*` ").lower() for c in cells]
        found = next((i for i, c in enumerate(headers) if c in LOCAL_PATH_HEADERS), None)
        if found is not None:
            column = found
        elif column is not None and column < len(cells):
            yield number, cells[column]


def inv13_current_lms_paths():
    term = current_term()
    for path in tracked_files():
        parts = path.replace("\\", "/").split("/")
        if not (len(parts) == 5 and parts[0] == term
                and parts[2:4] == ["_claude", "sources"]
                and parts[4].startswith("lms_") and parts[4].endswith(".md")):
            continue
        for number, cell in _local_path_cells(read(path)):
            if REF_PATH.search(cell.replace("\\", "/")):
                fails.append("[INV13] %s:%d: current-course local path points into ref/: %s. "
                             "Use STRUCTURE.md > Material filing."
                             % (path, number, cell))


# --- INV14 (FAIL): harness frontmatter must not break YAML parsing ------------------
# A skill, agent or output-style file whose frontmatter fails to parse still loads, with
# no fields set: the listing shows the first body line instead of the description, and
# named arguments are not substituted. The checks use no YAML library, so this checks
# the shape that caused it: an unquoted value that opens a flow collection (`[` or `{`)
# and continues after that collection closes, e.g. `argument-hint: [subject] [target]`.
# It is not a YAML validator; other syntax errors stay out of its reach.
HARNESS_FRONTMATTER = re.compile(
    r"^\.claude/(?:skills/[^/]+/SKILL|agents/[^/]+|output-styles/[^/]+)\.md$")
FRONTMATTER_ITEM = re.compile(r"^([A-Za-z0-9_-]+):[ \t]+(\S.*)$")


def _frontmatter_lines(text):
    """Yield (line number, line) inside a leading `---` block; nothing if it is unclosed."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return
    for end in range(1, len(lines)):
        if lines[end].strip() == "---":
            for number in range(1, end):
                yield number + 1, lines[number]
            return


def _flow_tail(value):
    """Text after a flow collection that opens `value`, or None.

    None when the value does not open a collection, the collection is not closed on this
    line (a multi-line flow collection is valid YAML) or only a comment follows it.
    Inside a double-quoted scalar a backslash escapes the next character (`\"` does not
    close it); a single-quoted scalar escapes its quote by doubling it, which the
    close-then-reopen toggle below already handles.
    """
    if value[:1] not in "[{":
        return None
    depth, quote, escaped = 0, None, False
    for index, char in enumerate(value):
        if escaped:
            escaped = False
        elif quote == '"' and char == "\\":
            escaped = True
        elif quote:
            if char == quote:
                quote = None
        elif char in "\"'":
            quote = char
        elif char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
            if depth == 0:
                tail = value[index + 1:].strip()
                return tail if tail and not tail.startswith("#") else None
    return None


def inv14_harness_frontmatter():
    for path in tracked_files():
        if not HARNESS_FRONTMATTER.match(path.replace("\\", "/")):
            continue
        for number, line in _frontmatter_lines(read(path)):
            item = FRONTMATTER_ITEM.match(line)
            if not item:
                continue
            tail = _flow_tail(item.group(2).rstrip())
            if tail is not None:
                fails.append("[INV14] %s:%d: `%s:` opens a flow collection and continues "
                             "after it (%r), so the frontmatter does not parse and the file "
                             "loads with no fields. Quote the whole value."
                             % (path, number, item.group(1), tail))


# --- INV15 (FAIL): a scope's boot set stays under the ceiling -----------------------
# STRUCTURE.md > Memory Model > Boot set. Rule 0 step 3 reads, in full and before any work,
# the index and every file an `always` or `mode:` row routes to: the scope's boot set, one
# per mode. Nothing bounded it, and solidmech1's reached 160,000 characters (about 75,000
# tokens before the first reply, measured 2026-12-05) through dated records appended to two
# boot-loaded files. Characters are counted because that is what `Read` returns. An `always`
# row belongs to every mode's set; an index with no `mode:` row has the one set of its
# `always` rows. A routed file that is not on disk is INV5's finding and counts as nothing.
BOOT_CEILING = 130000
ROW_FILES = re.compile(r"`([^`]+\.md)`")


def boot_sets(mem):
    """{mode: {repo-relative path: characters}} for one live index, the index included.

    The key is the token of a `mode:` row (`study`, `M`), or `always` when the index has no
    `mode:` row at all.
    """
    base = os.path.dirname(mem)
    always, by_mode = {}, {}
    for ln in read(mem).splitlines():
        if not ln.lstrip().startswith("| `"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        m = LOAD_PAT.match(cells[-1])
        if not m:
            continue                           # INV10 reports a load cell it cannot parse
        load = m.group(1)
        if load.lower().startswith("on"):
            continue
        files = {}
        for cell in ROW_FILES.findall(cells[0]):
            rel = os.path.normpath(os.path.join(base, cell)).replace("\\", "/")
            if not rel.startswith("..") and os.path.isfile(os.path.join(ROOT, rel)):
                files[rel] = len(read(rel))
        if load.lower() == "always":
            always.update(files)
            continue
        for token in re.split(r"[,/\s]+", load[len("mode:"):]):
            if token:
                by_mode.setdefault(token, {}).update(files)
    index = {mem: len(read(mem))}
    if not by_mode:
        return {"always": dict(index, **always)}
    return {mode: dict(index, **always, **files) for mode, files in by_mode.items()}


def inv15_boot_ceiling():
    for mem in tracked_files():
        if not is_memory_index(mem) or is_archived(mem):
            continue
        for mode, files in sorted(boot_sets(mem).items()):
            total = sum(files.values())
            if total <= BOOT_CEILING:
                continue
            top = ", ".join("%s %d" % (os.path.basename(rel), size) for rel, size
                            in sorted(files.items(), key=lambda item: -item[1])[:3])
            fails.append("[INV15] %s: the boot set of %s is %d characters, over the ceiling "
                         "of %d (largest: %s). Move dated records and closed-work entries to "
                         "the on-demand files the index routes; delete nothing to fit "
                         "(STRUCTURE.md > Memory Model > Boot set)."
                         % (mem, "its always rows" if mode == "always" else "mode:" + mode,
                            total, BOOT_CEILING, top))


# --- INV16 (FAIL): unit files and the boot set name each other -----------------------
# STRUCTURE.md > Memory Model > State shape -- knowledge that accumulates. The knowledge of
# one unit of a course lives in `topics/units/<unit>.md`, which no boot loads: a session
# opens it because a boot-loaded file (the unit table) names it. A unit file that nothing
# boot-loaded names is never read again, and a named one that is missing is a unit whose
# entries no session can load. The index routes the folder in one row, so INV5 sees neither
# end. A name is read only in its scope-relative forms (`topics/units/x.md`, `units/x.md`):
# a longer path belongs to another scope, and `<unit>.md` in a rule sentence is no file.
UNIT_FILE = re.compile(r"(?<![\w/.<-])(?:topics/)?units/([A-Za-z0-9][A-Za-z0-9_.-]*\.md)")


def inv16_unit_files_routed():
    for mem in tracked_files():
        if not is_memory_index(mem) or is_archived(mem):
            continue
        base = os.path.dirname(mem)
        on_disk = {os.path.basename(p) for p in
                   glob.glob(os.path.join(ROOT, base, "topics", "units", "*.md"))}
        named = set()
        for files in boot_sets(mem).values():
            for rel in files:
                named.update(UNIT_FILE.findall(read(rel)))
        for name in sorted(on_disk - named):
            fails.append("[INV16] %s: topics/units/%s is named in no boot-loaded file of its "
                         "scope, so no session will open it. Add it to the unit table "
                         "(STRUCTURE.md > Memory Model > State shape -- knowledge that "
                         "accumulates)." % (mem, name))
        for name in sorted(named - on_disk):
            fails.append("[INV16] %s: a boot-loaded file names topics/units/%s, which does not "
                         "exist. Create the unit file or correct the unit table (STRUCTURE.md "
                         "> Memory Model > State shape -- knowledge that accumulates)."
                         % (mem, name))


INVARIANTS = (inv1_tex_trackable, inv3_guides_exist, inv2_memory_case,
              inv4_no_counts_in_index, inv5_memory_index_sync, inv6_no_tracked_ignored,
              inv8_toplevel_whitelist, inv10_load_vocab,
              inv11_stale_term_claims, inv12_orphan_pdfs, inv13_current_lms_paths,
              inv14_harness_frontmatter, inv15_boot_ceiling, inv16_unit_files_routed)


def _label(fn):
    """`[INV3] ` from `inv3_guides_exist` -- an ERROR line names the check that stopped."""
    m = re.match(r"inv(\d+)_", fn.__name__)
    return "[INV%s] " % m.group(1) if m else ""


def run(root=None):
    """Run every invariant against `root` (default: the repository holding the cwd).

    Returns (fails, warns, errors). Each invariant runs under its own guard so one
    unreadable input cannot hide the other ten results; a precondition the whole run
    shares (the repository, the tracked-file list) aborts with a single ERROR instead.
    """
    global ROOT, _TRACKED, _TERM
    fails.clear()
    warns.clear()
    errors.clear()
    ROOT, _TRACKED, _TERM = None, None, None
    try:
        ROOT = repo_root(root)
        tracked_files()          # shared input of 5 invariants: fetch once, fail loudly
    except CheckError as exc:
        errors.append("[precondition] %s" % exc)
        return fails, warns, errors
    for inv in INVARIANTS:
        try:
            inv()
        except CheckError as exc:
            errors.append("%s%s" % (_label(inv), exc))
    return fails, warns, errors


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Check the workspace repo's structure invariants.",
        epilog="Exit: 0 = ran completely, no FAIL; 1 = ran completely, FAILs; "
               "2 = INCOMPLETE (ERRORs -- the counts are partial).")
    ap.add_argument("--root", metavar="DIR", default=None,
                    help="a directory inside the repository to check (default: the cwd)")
    args = ap.parse_args(argv)
    try:  # a legacy console code page must not crash the report on a non-ASCII path
        sys.stdout.reconfigure(errors="backslashreplace")
    except (AttributeError, OSError, ValueError):
        pass
    f, w, e = run(args.root)
    for line in w:
        print("WARN " + line)
    for line in f:
        print("FAIL " + line)
    for line in e:
        print("ERROR " + line)
    if e:
        print("\ncheck_structure: INCOMPLETE -- %d error(s), %d failure(s), %d warning(s)."
              % (len(e), len(f), len(w)))
        return 2
    print("\ncheck_structure: %d failure(s), %d warning(s)." % (len(f), len(w)))
    return 1 if f else 0


if __name__ == "__main__":
    sys.exit(main())
