#!/usr/bin/env python3
"""Claude Code PostToolUse hook: memory write-back checkpoint after git commits.

Reads the hook payload (JSON) from stdin. If the Bash/PowerShell command that just
ran contains a `git commit`, inspects the commit(s) it landed and flags the one
pattern that still indicates skipped state write-back (_claude/STRUCTURE.md > Memory Model,
state -> stable topics):

  the commit ADDS files under `_claude/` artifact areas (drills/, passages/,
  studymaps/, notes/, primers/, calculator/, scripts/ -- not scripts/tests/, since a
  new regression test records no new state) in some SCOPE -- a subject folder, or the
  repository root for `_claude/...` -- but touches no stable memory file of that
  same scope (MEMORY.md or topics/*.md; in archived terms also the frozen
  candidates.md and exam-prep hub .md docs, both retired classes). A deleted memory
  file is not a write-back. Every scope is judged on its own, so a commit that adds a
  fluids1 drill and edits cad memory is still flagged (2026-09-07).

Which repository and which commits (2026-09-07): the repository is the
one the command itself selects -- a leading `cd <dir> &&` and/or `git -C <dir>`,
resolved against the payload's cwd -- never the payload cwd blindly, because task
worktrees mean the shell's checkout and the session's cwd differ. Other git global
options may stand before `commit` (`-c <name>=<value>`, `--no-pager`); they do not
move the repository. On Windows a Git Bash drive path (`/c/Users/...`) names that
drive (`C:/Users/...`); joined as-is it became `C:\\c\\Users\\...` and produced a
false NOT CHECKED. Every commit the command landed (committer time
within the last RECENT_SECONDS in that repository) is inspected, so a command that
commits twice is not judged on its last commit alone; a file added in one of those
commits stays an addition when a later one only modifies it. If the
repository cannot be determined (an unexpanded shell
variable in the path, several `cd`s, `--git-dir` or `--work-tree` in either form, a
directory that does not exist) the hook says so and checks nothing rather than
checking the wrong checkout.

On a hit it writes the checkpoint to stderr and exits 2 so Claude Code feeds it
back to the model, naming both outcomes: confirm no state changed (proceed) or
follow up with a commit updating the scope's stable topics. For the root scope it
points to the management topic that owns the state, not MEMORY.md key
facts, and says a rule already in its rule home needs no second copy.
Silent (exit 0) otherwise.

The companion "story without state" check was dropped when the per-scope story
files were removed from the repo. A work unit's story is now written in the
commit message itself, which this hook cannot and should not adjudicate; only the
state half remains mechanically checkable.

Why a commit-time hook: per-attention rules fail under generation volume (the same
lesson as the XP / Mode-G deprecations).
The commit is the work-unit boundary where every intended change is visible.

Backs _claude/STRUCTURE.md > Memory Model. Origin: the 2026-06-11
"Ch.10 already extracted" transfer failure -- four 2026-06-08/09 work units
committed the story only while progress.md / MEMORY.md / exam.md stayed frozen.

Since 2026-07-05 the same commit trigger also runs check_structure.py (sibling
script) and reports its HARD invariant FAILs -- every commit is a structure
audit (~0.5 s). WARNs stay manual-run only (standing warns would nag every
commit); a crash/timeout of the checker is swallowed (fail-open).
"""
import json
import os
import re
import subprocess
import sys
import time

# Stable memory: a scope index and its topics files. Two retired classes count only
# in archived terms, where their frozen files remain: candidates.md, and the exam-prep
# hub's root-level user-facing docs and per-subject exam files.
STABLE = re.compile(
    r"(^|/)MEMORY\.md$"
    r"|(^|/)topics/[^/]+\.md$"
    r"|^archive/.+/candidates\.md$"
    r"|^archive/[0-9]-[^/]+/exam-prep/(?!_claude/)[^/]+/[^/]+\.md$"
    r"|^archive/[0-9]-[^/]+/exam-prep/[^/]+\.md$"
)

# Artifact areas whose ADDITIONS should be reflected in stable topics: the tracked
# source areas under a scope's _claude/ (STRUCTURE.md > Top-Level). Regression tests
# under _claude/scripts/tests/ are not artifacts: a new test records no new state.
ARTIFACT = re.compile(r"(^|/)_claude/(?:drills|passages|studymaps|notes|primers|calculator|scripts(?!/tests/))/")

# Scope of a path: an archived exam-prep hub file belongs to its subject; a subject file
# to <term>/<subject> (optionally under archive/); a repository-root _claude/ file to "root".
EXAM_HUB = re.compile(r"^(archive/[0-9]-[^/]+)/exam-prep/([^/]+)/")
SUBJECT_SCOPE = re.compile(r"^((?:archive/)?[0-9]-[^/]+/[^/]+)/")
RECENT_SECONDS = 120

# One shell word: bare characters and quoted runs, as in "C:/a b" or user.name="A B";
# an unquoted shell operator character ends it.
WORD = r"(?:\"[^\"]*\"|'[^']*'|[^\s\"';&|()<>])+"
QUOTED_OR_BARE = "(" + WORD + ")"
# git's global options before the subcommand (`git --help`): these take the next word as
# their value; any other word that starts with "-" is a flag or an --option=value.
GIT_OPTION = (r"\s+(?:(-C|-c|--git-dir|--work-tree|--namespace|--config-env)\s+(" + WORD
              + r")|(-" + WORD + r"))")
COMMIT_RE = re.compile(r"\bgit\b((?:" + GIT_OPTION + r")*)\s+commit\b")


def scope_of(path):
    m = EXAM_HUB.match(path)
    if m:
        return f"{m.group(1)}/{m.group(2)}"
    m = SUBJECT_SCOPE.match(path)
    if m:
        return m.group(1)
    if path.startswith("_claude/"):
        return "root"
    return None


def analyze(files):
    """files: list of (status_letter, posix_path). Returns one warning per scope that
    gained artifacts without a (non-deleted) stable-memory change of its own."""
    stable_scopes = {scope_of(p) for s, p in files if s != "D" and STABLE.search(p)}
    added = {}
    for s, p in files:
        if s == "A" and ARTIFACT.search(p):
            added.setdefault(scope_of(p), []).append(p)
    msgs = []
    for scope in sorted(added, key=str):
        if scope in stable_scopes:
            continue
        msg = (
            "[memory-sync] This commit adds artifacts in scope '{}' ({}) but touches no "
            "stable memory file of that scope (progress.md / MEMORY.md / exam files; a "
            "deleted file does not count). _claude/STRUCTURE.md > Memory Model: if the addition "
            "changed state, record it in the scope's stable topics in a follow-up commit; "
            "if it changed no state, confirm that and proceed.".format(
                scope, ", ".join(added[scope][:4]))
        )
        if scope == "root":
            msg += (
                " Root-scope state goes to the management topic that owns "
                "it (the `_claude/management/MEMORY.md` index routes each topic), not to "
                "MEMORY.md key facts; a rule already written in "
                "its rule home needs no second copy."
            )
        msgs.append(msg)
    return msgs


def _unquote(tok):
    if len(tok) >= 2 and tok[0] == tok[-1] and tok[0] in "\"'":
        return tok[1:-1]
    return tok


def _needs_shell(path):
    return "$" in path or "%" in path


GIT_BASH_DRIVE = re.compile(r"^/([A-Za-z])(?:/|$)")


def _native_path(path, windows=None):
    """`path` with a leading Git Bash drive (`/c/...`, `/C`) written as `C:/...`.

    Only on Windows (`windows` defaults to os.name == "nt"): there Git Bash, the shell
    that runs `git commit` here, names drives this way, while elsewhere `/c/...` is an
    ordinary absolute path and stays as it is."""
    if windows is None:
        windows = os.name == "nt"
    if not windows:
        return path
    return GIT_BASH_DRIVE.sub(lambda m: m.group(1).upper() + ":/", path, count=1)


def target_repo(cmd, cwd):
    """Directory the command's `git commit` ran in: (dir, None) or (None, reason).

    Understood: a single leading/chained `cd <dir>`, `git -C <dir> commit`, and both
    combined (-C resolves against the cd target, as git itself does). Anything else that
    moves the working directory is a reason not to check, never a reason to guess."""
    base = os.path.expanduser(cwd)
    cds = re.findall(r"(?:^|&&|;|\|\|)\s*cd\s+" + QUOTED_OR_BARE, cmd)
    if len(cds) > 1:
        return None, "more than one `cd` in the command"
    if cds:
        d = _native_path(os.path.expanduser(_unquote(cds[0])))
        if _needs_shell(d):
            return None, f"cd target {d!r} needs shell expansion"
        base = os.path.normpath(os.path.join(base, d))
    m = COMMIT_RE.search(cmd)
    if m:
        for opt, val, flag in re.findall(GIT_OPTION, m.group(1)):
            name = opt or flag.split("=", 1)[0]
            if name in ("--git-dir", "--work-tree"):
                return None, f"{name} is not supported by this hook"
            if name != "-C":
                continue
            val = _native_path(os.path.expanduser(_unquote(val)))
            if _needs_shell(val):
                return None, f"-C target {val!r} needs shell expansion"
            base = os.path.normpath(os.path.join(base, val))
    if not os.path.isdir(base):
        return None, f"directory {base!r} does not exist"
    return base, None


def recent_commit_files(repo):
    """(status, path) pairs over every commit landed in `repo` within RECENT_SECONDS,
    or None if git fails / none is recent.

    Union across commits: the later status wins, except that a file added in any of
    them stays "A" unless a later one deletes it -- an artifact committed and then
    edited in the same window is still new state that needs its write-back."""
    def git(*args):
        r = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else None

    if git("rev-parse", "--show-toplevel") is None:
        return None
    log = git("log", "-10", "--format=%H %ct")
    if log is None:
        return None
    now = time.time()
    shas = []
    for line in log.strip().splitlines():
        try:
            sha, ts = line.split()
            if now - int(ts) <= RECENT_SECONDS:
                shas.append(sha)
        except ValueError:
            continue
    if not shas:
        return None                       # the command's commit did not land
    files, added = {}, set()
    for sha in reversed(shas):            # oldest first
        out = git("show", "--name-status", "--format=", sha)
        if out is None:
            return None
        for line in out.strip().splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                # Renames/copies have 3 fields (R100, old, new): the last is current.
                path, status = parts[-1].replace("\\", "/"), parts[0][:1]
                files[path] = status
                if status == "A":
                    added.add(path)
    return [("A" if p in added and s != "D" else s, p) for p, s in files.items()]


def structure_fails(cwd):
    """FAIL lines from check_structure.py run against `cwd`'s repo, else []."""
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "check_structure.py")
    try:
        r = subprocess.run([sys.executable, script], cwd=cwd,
                           capture_output=True, text=True, timeout=60)
    except Exception:
        return []  # fail-open: never block commits on the checker itself
    if r.returncode == 0:
        return []
    return [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL ")]


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    cmd = (payload.get("tool_input") or {}).get("command", "")
    # anchor on the SUBCOMMAND: `git log --grep commit` and `git commit` must not both match
    if not COMMIT_RE.search(cmd):
        return 0
    cwd = payload.get("cwd") or "."
    repo, why = target_repo(cmd, cwd)
    if repo is None:
        sys.stderr.write(
            "[memory-sync] NOT CHECKED: could not determine the repository this commit ran in "
            f"({why}). Run `python _claude/scripts/check_structure.py` in that checkout and "
            "confirm the memory write-back by hand."
        )
        return 2
    files = recent_commit_files(repo)
    if not files:
        return 0
    msgs = analyze(files)
    struct = structure_fails(repo)
    if struct:
        msgs.append(
            "[structure] check_structure.py reports HARD invariant failure(s) "
            "on this commit:\n" + "\n".join("  " + ln for ln in struct)
        )
    if msgs:
        sys.stderr.write("\n".join(msgs))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
