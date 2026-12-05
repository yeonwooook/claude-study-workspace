"""SessionStart hook: bring the primary checkout up to date and remove finished task worktrees.

Wired in .claude/settings.json (SessionStart, matcher "startup|resume", with --hook).
Backs _claude/guides/git_guide.md > After the merge: the cleanup a merged task leaves is
done here at every session start, not from a session's memory of a rule.

Each run works from the primary checkout, the main working tree of the repository
the session's cwd belongs to:

1. `git fetch --prune origin`.
2. Task worktrees on a branch under .claude/worktrees/: a worktree whose branch has a
   MERGED pull request whose last head commit is the branch tip is removed with its
   branch, when it holds nothing else -- no change, no untracked file and no ignored
   file other than Python bytecode caches and a copied .claude/settings.local.json
   (machine-local permission grants) -- and is not the folder the session runs in. Every other task worktree is listed as open, with its pull request when one
   exists; another session may still be working in it. A fresh worktree with no
   commit of its own is never removed: it may belong to a session that has just
   started its task. The newest 200 pull requests are read at once; a branch not among
   them is looked up by name.
3. Worktrees the desktop app parked for reuse (detached HEAD, the app's empty
   `claude-desktop-worktree` marker in the worktree's git directory): removed when
   HEAD is merged work -- already on origin/master, or the last head commit of a MERGED
   pull request (merges here are squash merges, which leave the pull request's own
   commits off origin/master) -- no rebase, merge, cherry-pick, revert or bisect is in
   progress and the worktree holds nothing. A parked HEAD has no branch name, so one
   that is not among the newest 200 pull requests is looked up by its commit id. The
   app's worktree option is not used (_claude/guides/git_guide.md), so nothing reuses
   that pool.
4. Local branches checked out nowhere: deleted when they pass the same pull-request
   test or their tip is already on origin/master. master is never touched.
5. Registrations whose folder is gone are pruned, and an empty, unregistered folder
   under .claude/worktrees/ (left when a removal could not delete a folder in use) is
   deleted.
6. The primary checkout, when it is on master with no change to a tracked file, is
   fast-forwarded to origin/master.

Any other detached worktree and every locked one are left alone. Removals run with
the primary checkout as the working directory: on Windows a folder that a process
uses as its working directory cannot be deleted (check_worktree_remove.py).

Output: plain lines on stdout, which Claude Code adds to the session's context, only
when something changed or needs a look; ASCII only. Manual run, from anywhere inside
the repository: `python _claude/scripts/session_start_sync.py [--dry-run]`;
--dry-run fetches and reports, and changes nothing else. Only --hook, which the wiring
passes, reads stdin: the hook's JSON payload, for the session's cwd. A manual run takes
its working directory and never reads stdin, so a stdin that stays open cannot hold it up
(the Claude Code Bash tool passes its own open stdin to every command in a call whose
text contains `<<`).

Time: the run keeps a 75 s budget inside the hook's 90 s timeout. Once the budget is spent,
every further command fails at once, no removal starts with under 20 s left, and the
output says the rest waits for the next session start.

Fail-open: an error ends the run with exit 0 and a one-line notice.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

TAG = "[repo-sync]"
MASTER = "refs/heads/master"
ORIGIN_MASTER = "refs/remotes/origin/master"
# What a worktree may hold and still be removed: the bytecode caches that running the tests
# leaves, and a copied machine-local permission file. Anything else is task work.
DISPOSABLE = re.compile(r"(?:^|/)__pycache__(?:/|$)|\.pyc$|^\.claude/settings\.local\.json$")
# The whole run must end inside the hook's own timeout (90 s in .claude/settings.json), or the
# hook is killed before it prints anything.
BUDGET = 75
clock = {"deadline": None, "late": False}
GITHUB = re.compile(r"github\.com[:/]+([^/\s]+/[^/\s]+?)(?:\.git)?/?$")
MAX_LISTED = 10
# The desktop app writes this empty file into the git directory of every worktree it makes.
APP_MARKER = "claude-desktop-worktree"
IN_PROGRESS = ("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD",
               "REVERT_HEAD", "BISECT_LOG")
exists = os.path.exists


def time_left():
    if clock["deadline"] is None:
        return float("inf")
    return clock["deadline"] - time.monotonic()


def run(args, cwd, timeout=30):
    """Run a command; return (exit code, stdout). A missing program or a timeout is a failure,
    and once the run's time budget is spent every further command fails at once. Output goes
    to a temporary file, not a pipe: on Windows a timed-out run waits for its pipes to close,
    and a helper the command started (git fetch's remote helper) keeps them open."""
    limit = min(timeout, time_left())
    if limit <= 0:
        clock["late"] = True
        return 1, ""
    try:
        with tempfile.TemporaryFile() as out:
            done = subprocess.run(args, cwd=cwd, stdout=out, stderr=subprocess.DEVNULL,
                                  stdin=subprocess.DEVNULL, timeout=limit)
            out.seek(0)
            return done.returncode, out.read().decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        if time_left() <= 0:
            clock["late"] = True
        return 1, ""
    except (OSError, subprocess.SubprocessError, ValueError):
        return 1, ""


def key(path):
    """Comparison form of a path: forward slashes, no trailing slash, lower case."""
    return path.replace("\\", "/").rstrip("/").lower()


def inside(child, parent):
    c, p = key(child), key(parent)
    return c == p or c.startswith(p + "/")


def ascii_only(text):
    return text.encode("ascii", "backslashreplace").decode("ascii")


def short(oid):
    return oid[:8]


def read_payload():
    stream = sys.stdin
    if stream is None or stream.isatty():
        return {}
    try:
        data = json.loads(stream.read() or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def primary_checkout(cwd):
    code, out = run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd)
    common = out.strip().replace("\\", "/").rstrip("/")
    if code or not common.endswith("/.git"):
        return None
    return common[:-len("/.git")]


def worktree_list(primary):
    """`git worktree list --porcelain` as dicts; the first is the primary checkout."""
    code, out = run(["git", "worktree", "list", "--porcelain"], primary)
    if code:
        return None
    items, current = [], {}
    for line in out.splitlines() + [""]:
        if not line.strip():
            if current:
                items.append(current)
            current = {}
            continue
        name, _, value = line.partition(" ")
        current[name] = value.strip()
    return items


class PullRequests:
    """Merged heads and open pull requests by branch: the newest 200 are read at once, and a
    branch not among them is looked up by name when it is first asked about. A detached
    HEAD has no name: merged_head() looks its commit up instead."""

    def __init__(self, slug, rows):
        self.slug, self.merged, self.opened, self.names = slug, set(), {}, set()
        self.heads, self.commits = set(), set()  # merged head commits; commits looked up
        self.add(rows)

    def add(self, rows):
        for row in rows if isinstance(rows, list) else []:
            name, oid = row.get("headRefName"), row.get("headRefOid")
            if name:
                self.names.add(name)
            if row.get("state") == "MERGED" and name and oid:
                self.merged.add((name, oid))
                self.heads.add(oid)
            elif row.get("state") == "OPEN" and name:
                self.opened[name] = row.get("number")

    def merged_head(self, oid, primary):
        """Whether `oid` is the last head commit of a merged pull request. GitHub's search
        finds the pull requests that hold a commit; only an exact head match counts, so
        commits made after the merge keep their worktree."""
        if oid and oid not in self.heads and oid not in self.commits:
            self.commits.add(oid)
            code, out = run(["gh", "pr", "list", "--repo", self.slug, "--search", oid,
                             "--state", "merged", "--json",
                             "number,state,headRefName,headRefOid"], primary, timeout=15)
            if code == 0:
                try:
                    self.add(json.loads(out))
                except ValueError:
                    pass
        return oid in self.heads

    def know(self, branch, primary):
        if branch in self.names:
            return
        self.names.add(branch)
        code, out = run(["gh", "pr", "list", "--repo", self.slug, "--head", branch, "--state",
                         "all", "--json", "number,state,headRefName,headRefOid"], primary,
                        timeout=15)
        if code == 0:
            try:
                self.add(json.loads(out))
            except ValueError:
                pass


def pull_requests(primary):
    """A PullRequests for the origin repository, or None when GitHub can't be asked."""
    code, url = run(["git", "remote", "get-url", "origin"], primary)
    match = GITHUB.search(url.strip())
    if code or not match:
        return None
    code, out = run(["gh", "pr", "list", "--repo", match.group(1), "--state", "all",
                     "--limit", "200", "--json", "number,state,headRefName,headRefOid"],
                    primary, timeout=25)
    if code:
        return None
    try:
        rows = json.loads(out)
    except ValueError:
        return None
    return PullRequests(match.group(1), rows)


def leftovers(path):
    """What a worktree holds besides its commits (bytecode caches excluded); None = unknown."""
    code, out = run(["git", "status", "--porcelain", "--untracked-files=all", "--ignored"], path)
    if code:
        return None
    entries = [line[3:].strip().strip('"') for line in out.splitlines() if line.strip()]
    return [e for e in entries if not DISPOSABLE.search(e.replace("\\", "/"))]


def is_ancestor(oid, ref, primary):
    return run(["git", "merge-base", "--is-ancestor", oid, ref], primary)[0] == 0


def parked_by_app(path, head, primary, prs):
    """A detached worktree the desktop app parked, with nothing of its own left in it: no
    file, and a HEAD that is merged work. A squash merge leaves the pull request's commits
    off origin/master, so a HEAD that is a merged pull request's last head commit counts
    (on 2026-11-14 a worktree parked on such a head had stayed for three days)."""
    code, out = run(["git", "rev-parse", "--absolute-git-dir"], path)
    gitdir = out.strip().replace("\\", "/")
    if code or not gitdir or not exists(gitdir + "/" + APP_MARKER):
        return False
    if any(exists(gitdir + "/" + name) for name in IN_PROGRESS):
        return False
    if leftovers(path) != []:
        return False
    return (is_ancestor(head, ORIGIN_MASTER, primary)
            or (prs is not None and prs.merged_head(head, primary)))


def sync(cwd, dry):
    primary = primary_checkout(cwd)
    if not primary:
        return []
    lines, removed, deleted = [], [], []
    if run(["git", "fetch", "--prune", "--quiet", "origin"], primary, timeout=25)[0]:
        lines.append("{} could not reach GitHub; worked from the last fetched state.".format(TAG))
    code, out = run(["git", "rev-parse", "--verify", "--quiet", ORIGIN_MASTER], primary)
    origin = out.strip() if code == 0 else ""
    prs = pull_requests(primary)
    merged = prs.merged if prs else set()  # know() below adds to these in place
    opened = prs.opened if prs else {}
    if prs is None:
        lines.append("{} could not list pull requests; merged task worktrees were not "
                     "removed this time.".format(TAG))

    items = worktree_list(primary)
    if not items:
        return lines
    main, linked = items[0], items[1:]
    area = primary + "/.claude/worktrees"
    open_tasks, parked, stuck, prune = [], [], [], False

    for item in linked:
        path = item.get("worktree", "")
        if "prunable" in item:
            prune = True
            continue
        if not inside(path, area) or "locked" in item or inside(cwd, path):
            continue
        if not dry and time_left() < 20:  # never start a removal the budget could cut short
            clock["late"] = True
            break
        if "branch" not in item:
            if origin and parked_by_app(path, item.get("HEAD", ""), primary, prs):
                name = path.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]
                if dry or run(["git", "worktree", "remove", path], primary)[0] == 0:
                    parked.append(name)
                else:
                    stuck.append(name)
            continue
        branch = item["branch"][len("refs/heads/"):]
        tip = item.get("HEAD", "")
        if prs:
            prs.know(branch, primary)
        held = leftovers(path)
        if (branch, tip) in merged and held == []:
            if dry:
                removed.append(branch)
                continue
            code, _ = run(["git", "worktree", "remove", path], primary)
            if code and any(key(w.get("worktree", "")) == key(path)
                            for w in worktree_list(primary) or []):
                open_tasks.append((path, branch, "merged; removal failed"))
                continue
            run(["git", "branch", "-D", branch], primary)
            removed.append(branch)
            continue
        state = ("PR state unknown" if prs is None
                 else "PR #{} open".format(opened[branch]) if branch in opened
                 else "merged" if (branch, tip) in merged else "no open PR")
        if held is None:
            state += "; state unknown"
        elif held:
            state += "; uncommitted or untracked files"
        open_tasks.append((path, branch, state))

    if prune and not dry:
        run(["git", "worktree", "prune"], primary)

    # Local branches that no worktree has checked out.
    current = worktree_list(primary) or []
    checked_out = {w["branch"] for w in current if "branch" in w}
    code, out = run(["git", "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads"],
                    primary)
    for line in out.splitlines() if code == 0 else []:
        ref, _, oid = line.partition(" ")
        if not ref.startswith("refs/heads/") or ref == MASTER or ref in checked_out:
            continue
        branch = ref[len("refs/heads/"):]
        contained = bool(origin) and is_ancestor(oid, ORIGIN_MASTER, primary)
        if prs and not contained:
            prs.know(branch, primary)
        if contained or (branch, oid) in merged:
            if dry or run(["git", "branch", "-D", branch], primary)[0] == 0:
                deleted.append(branch)

    # Folders under .claude/worktrees/ that git no longer knows.
    registered = {key(w.get("worktree", "")) for w in current}
    strays = []
    if os.path.isdir(area):
        for name in sorted(os.listdir(area)):
            folder = area + "/" + name
            if not os.path.isdir(folder) or key(folder) in registered:
                continue
            if os.listdir(folder):
                strays.append(name)
            elif not dry:
                try:
                    os.rmdir(folder)
                except OSError:
                    strays.append(name)

    verb = "would remove" if dry else "removed"
    if removed:
        lines.append("{} {} {} merged task worktree(s) and their branches: {}".format(
            TAG, verb, len(removed), ", ".join(removed)))
    if parked:
        lines.append("{} {} {} parked app worktree(s): {}".format(
            TAG, verb, len(parked), ", ".join(parked)))
    if stuck:
        lines.append("{} parked app worktree(s) that could not be removed: {}".format(
            TAG, ", ".join(stuck)))
    if deleted:
        lines.append("{} {} {} merged branch(es) checked out nowhere: {}".format(
            TAG, "would delete" if dry else "deleted", len(deleted), ", ".join(deleted)))
    if strays:
        lines.append("{} unregistered folder(s) under .claude/worktrees left as they are: {}"
                     .format(TAG, ", ".join(strays)))

    # The primary checkout itself.
    head, on = main.get("HEAD", ""), main.get("branch", "")
    if on != MASTER:
        lines.append("{} the primary checkout is on {}, not master; not updated.".format(
            TAG, on[len("refs/heads/"):] if on.startswith("refs/heads/") else "a detached HEAD"))
    elif origin and head != origin:
        code, out = run(["git", "status", "--porcelain", "--untracked-files=no"], primary)
        if code or out.strip():
            lines.append("{} the primary checkout has changes to tracked files; not updated."
                         .format(TAG))
        elif not is_ancestor(head, ORIGIN_MASTER, primary):
            lines.append("{} the primary checkout has commits that are not on GitHub; not "
                         "updated.".format(TAG))
        else:
            code, out = run(["git", "rev-list", "--count", "{}..{}".format(head, origin)], primary)
            count = out.strip() if code == 0 else "?"
            if dry:
                lines.append("{} would update the primary checkout {} -> {} ({} commit(s))."
                             .format(TAG, short(head), short(origin), count))
            elif time_left() < 10:
                clock["late"] = True
            elif run(["git", "merge", "--ff-only", "--quiet", ORIGIN_MASTER], primary)[0] == 0:
                lines.append("{} primary checkout updated {} -> {} ({} commit(s)).".format(
                    TAG, short(head), short(origin), count))
            else:
                lines.append("{} the primary checkout could not be fast-forwarded; not updated."
                             .format(TAG))

    if open_tasks:
        lines.append("{} open task worktrees (one may belong to a running session; ask before "
                     "working in it):".format(TAG))
        for path, branch, state in open_tasks[:MAX_LISTED]:
            rel = path.replace("\\", "/")
            if inside(rel, primary):
                rel = rel[len(primary.rstrip("/")) + 1:]
            lines.append("  {}  [{}]  {}".format(rel, branch, state))
        if len(open_tasks) > MAX_LISTED:
            lines.append("  ... and {} more".format(len(open_tasks) - MAX_LISTED))
    return lines


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    clock["deadline"], clock["late"] = time.monotonic() + BUDGET, False
    try:
        # Only the hook passes --hook; a manual run may inherit a stdin that never closes.
        payload = read_payload() if "--hook" in argv else {}
        cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else os.getcwd()
        lines = sync(cwd, "--dry-run" in argv)
        if clock["late"]:
            lines.append("{} stopped early: its {} s budget ran out; the rest waits for the next "
                         "session start.".format(TAG, BUDGET))
        if lines:
            print(ascii_only("\n".join(lines)))
    except Exception as exc:  # fail-open: never hold up a session start
        print(ascii_only("{} skipped after an internal error ({}).".format(
            TAG, exc.__class__.__name__)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
