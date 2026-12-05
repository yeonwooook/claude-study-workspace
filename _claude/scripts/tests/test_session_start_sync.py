"""session_start_sync.py -- the cleanup a merged task leaves (its worktree, its branch, the
primary checkout's fast-forward) runs at every session start instead of from a rule a session
has to remember; nine merged task worktrees had piled up by 2026-10-11. A manual run reads no
stdin: on 2026-10-14 one waited for minutes on a stdin that stayed open."""
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from _helpers import ROOT, load, wiring

PRIMARY = "C:/Users/me/school"
ORIGIN = "o" * 40


class Repo:
    """A fake git + gh: answers the commands the script runs and records them."""

    def __init__(self, primary=PRIMARY):
        self.primary = primary
        self.main = {"worktree": primary, "HEAD": ORIGIN, "branch": "refs/heads/master"}
        self.linked, self.branches, self.status = [], {}, {}
        self.ancestors, self.prs, self.calls = set(), [], []
        self.gh_ok = self.fetch_ok = True
        self.main_dirty, self.fail_remove = "", set()
        self.files = set()  # paths that exist inside worktree git directories
        self.window = None  # rows the newest-200 list returns; None = every PR

    def park(self, name, head, marker=True, status="", also=()):
        """A detached worktree; `marker` = the desktop app's file in its git directory."""
        path = self.task(name, None, head, status)
        gitdir = self.primary + "/.git/worktrees/" + name
        self.files.update(gitdir + "/" + f for f in also)
        if marker:
            self.files.add(gitdir + "/claude-desktop-worktree")
        return path

    def task(self, name, branch, tip, status="", **flags):
        path = self.primary + "/.claude/worktrees/" + name
        item = {"worktree": path, "HEAD": tip}
        if branch:
            item["branch"] = "refs/heads/" + branch
            self.branches[branch] = tip
        item.update(flags)
        self.linked.append(item)
        self.status[path] = status
        return path

    def pr(self, number, state, branch, head):
        self.prs.append({"number": number, "state": state, "headRefName": branch,
                         "headRefOid": head})

    def porcelain(self):
        blocks = []
        for item in [self.main] + self.linked:
            lines = ["worktree " + item["worktree"], "HEAD " + item["HEAD"]]
            lines.append("branch " + item["branch"] if "branch" in item else "detached")
            if item.get("locked"):
                lines.append("locked")
            if item.get("prunable"):
                lines.append("prunable gitdir file points to non-existent location")
            blocks.append("\n".join(lines))
        return "\n\n".join(blocks) + "\n"

    def ran(self, *prefix):
        return [call for call in self.calls if call[0][:len(prefix)] == prefix]

    def __call__(self, args, cwd, timeout=30):
        a = tuple(args)
        self.calls.append((a, cwd))
        if a[:2] == ("git", "rev-parse") and "--git-common-dir" in a:
            return 0, self.primary + "/.git\n"
        if a[:3] == ("git", "rev-parse", "--absolute-git-dir"):
            return 0, self.primary + "/.git/worktrees/" + cwd.rstrip("/").rsplit("/", 1)[-1] + "\n"
        if a[:2] == ("git", "fetch"):
            return (0, "") if self.fetch_ok else (1, "")
        if a[:3] == ("git", "rev-parse", "--verify"):
            return 0, ORIGIN + "\n"
        if a[:3] == ("git", "remote", "get-url"):
            return 0, "https://github.com/me/school.git\n"
        if a[:3] == ("gh", "pr", "list"):
            if not self.gh_ok:
                return 1, ""
            if "--head" in a:
                branch = a[a.index("--head") + 1]
                return 0, json.dumps([r for r in self.prs if r["headRefName"] == branch])
            if "--search" in a:  # GitHub finds the pull requests that hold a commit
                oid = a[a.index("--search") + 1]
                return 0, json.dumps([r for r in self.prs
                                      if oid in (r["headRefOid"], r.get("holds"))])
            return 0, json.dumps(self.prs if self.window is None else self.window)
        if a[:4] == ("git", "worktree", "list", "--porcelain"):
            return 0, self.porcelain()
        if a[:2] == ("git", "status"):
            return 0, self.main_dirty if "--untracked-files=no" in a else self.status.get(cwd, "")
        if a[:3] == ("git", "worktree", "remove"):
            if a[3] in self.fail_remove:
                return 1, ""
            self.linked = [w for w in self.linked if w["worktree"] != a[3]]
            return 0, ""
        if a[:3] == ("git", "worktree", "prune"):
            self.linked = [w for w in self.linked if not w.get("prunable")]
            return 0, ""
        if a[:3] == ("git", "branch", "-D"):
            self.branches.pop(a[3], None)
            return 0, ""
        if a[:2] == ("git", "for-each-ref"):
            refs = ["refs/heads/master " + self.main["HEAD"]]
            refs += ["refs/heads/{} {}".format(b, oid) for b, oid in self.branches.items()]
            return 0, "\n".join(refs) + "\n"
        if a[:3] == ("git", "merge-base", "--is-ancestor"):
            return (0, "") if a[3] in self.ancestors else (1, "")
        if a[:3] == ("git", "rev-list", "--count"):
            return 0, "3\n"
        if a[:3] == ("git", "merge", "--ff-only"):
            self.main["HEAD"] = ORIGIN
            return 0, ""
        raise AssertionError("unexpected command: {}".format(a))


class Sync(unittest.TestCase):
    def setUp(self):
        self.h = load("_claude/scripts/session_start_sync.py", "session_start_sync_test")

    def sync(self, repo, cwd=None, dry=False):
        with mock.patch.object(self.h, "run", repo), \
                mock.patch.object(self.h, "exists", lambda p: p.replace("\\", "/") in repo.files):
            return "\n".join(self.h.sync(cwd or repo.primary, dry))

    def test_a_merged_clean_worktree_goes_with_its_branch(self):
        repo = Repo()
        path = repo.task("mt6", "drill/mt6", "a" * 40)
        repo.pr(288, "MERGED", "drill/mt6", "a" * 40)
        out = self.sync(repo)
        self.assertEqual(repo.linked, [])
        self.assertNotIn("drill/mt6", repo.branches)
        self.assertIn("removed 1 merged task worktree(s) and their branches: drill/mt6", out)
        # the removal starts in the primary checkout, never inside the worktree it deletes
        self.assertEqual(repo.ran("git", "worktree", "remove"),
                         [(("git", "worktree", "remove", path), PRIMARY)])

    def test_a_branch_older_than_the_newest_200_prs_is_looked_up_by_name(self):
        # the list holds only the newest 200 pull requests
        repo = Repo()
        repo.task("old", "chore/old", "t" * 40)
        repo.branches["stale"] = "u" * 40
        repo.pr(12, "MERGED", "chore/old", "t" * 40)
        repo.pr(13, "MERGED", "stale", "u" * 40)
        repo.window = []
        out = self.sync(repo)
        self.assertEqual(repo.linked, [])
        self.assertNotIn("stale", repo.branches)
        self.assertIn("removed 1 merged task worktree(s) and their branches: chore/old", out)
        self.assertIn("deleted 1 merged branch(es) checked out nowhere: stale", out)

    def test_a_merged_worktree_that_still_holds_files_stays(self):
        for status in ("?? notes.md\n", " M 2-2/cad/_claude/topics/progress.md\n",
                       "!! 2-2/cad/lms/handout.jpg\n"):
            with self.subTest(status=status):
                repo = Repo()
                repo.task("sweep", "lms/sweep", "b" * 40, status)
                repo.pr(277, "MERGED", "lms/sweep", "b" * 40)
                out = self.sync(repo)
                self.assertEqual(len(repo.linked), 1)
                self.assertEqual(repo.ran("git", "worktree", "remove"), [])
                self.assertIn(".claude/worktrees/sweep  [lms/sweep]  merged; uncommitted or "
                              "untracked files", out)

    def test_bytecode_caches_and_a_copied_permission_file_do_not_count(self):
        repo = Repo()
        repo.task("t", "chore/t", "c" * 40,
                  "!! _claude/scripts/__pycache__/\n!! _claude/scripts/tests/__pycache__/x.pyc\n"
                  "!! .claude/settings.local.json\n")
        repo.pr(1, "MERGED", "chore/t", "c" * 40)
        self.sync(repo)
        self.assertEqual(repo.linked, [])

    def test_unfinished_tasks_are_listed_and_kept(self):
        repo = Repo()
        repo.task("open", "notes/open", "d" * 40)
        repo.pr(7, "OPEN", "notes/open", "d" * 40)
        # a fresh worktree has no commit of its own: its tip is already on origin/master
        repo.task("fresh", "chore/fresh", ORIGIN)
        repo.ancestors.add(ORIGIN)
        # commits made after the merged PR's head are not merged
        repo.task("later", "chore/later", "e" * 40)
        repo.pr(8, "MERGED", "chore/later", "f" * 40)
        out = self.sync(repo)
        self.assertEqual(len(repo.linked), 3)
        self.assertEqual(repo.ran("git", "branch", "-D"), [])
        self.assertIn("[notes/open]  PR #7 open", out)
        self.assertIn("[chore/fresh]  no open PR", out)
        self.assertIn("[chore/later]  no open PR", out)
        self.assertIn("one may belong to a running session", out)

    def test_detached_locked_and_own_worktrees_are_left_alone(self):
        repo = Repo()
        repo.task("ecstatic-swanson-a3db8f", None, "g" * 40)  # parked by the desktop app
        repo.task("locked", "chore/locked", "h" * 40, locked=True)
        own = repo.task("own", "chore/own", "i" * 40)
        for branch, oid in (("chore/locked", "h" * 40), ("chore/own", "i" * 40)):
            repo.pr(9, "MERGED", branch, oid)
        out = self.sync(repo, cwd=own + "/2-2/solidmech1")
        self.assertEqual(len(repo.linked), 3)
        self.assertEqual(repo.ran("git", "worktree", "remove"), [])
        self.assertEqual(out, "")

    def test_worktrees_the_app_parked_are_removed(self):
        repo = Repo()
        path = repo.park("ecstatic-swanson-a3db8f", "g" * 40)
        repo.ancestors.add("g" * 40)
        out = self.sync(repo)
        self.assertEqual(repo.linked, [])
        self.assertEqual(repo.ran("git", "worktree", "remove"),
                         [(("git", "worktree", "remove", path), PRIMARY)])
        self.assertIn("removed 1 parked app worktree(s): ecstatic-swanson-a3db8f", out)

    def test_a_parked_worktree_on_a_squash_merged_head_is_removed(self):
        # 2026-11-14: merges are squash merges, so a merged pull request's head is not on
        # origin/master; a worktree the app parked on one had stayed for three days
        for label, listed in (("among the newest 200", True), ("older: looked up by commit",
                                                                 False)):
            with self.subTest(label):
                repo = Repo()
                path = repo.park("eloquent-bohr-a5434f", "g" * 40)
                repo.pr(446, "MERGED", "claude/happy-heyrovsky-36712b", "g" * 40)
                if not listed:
                    repo.window = []
                out = self.sync(repo)
                self.assertEqual(repo.linked, [])
                self.assertEqual(repo.ran("git", "worktree", "remove"),
                                 [(("git", "worktree", "remove", path), PRIMARY)])
                self.assertIn("removed 1 parked app worktree(s): eloquent-bohr-a5434f", out)
                self.assertEqual(len(repo.ran("gh", "pr", "list", "--repo", "me/school",
                                              "--search")), 0 if listed else 1)

    def test_a_parked_worktree_past_its_merged_head_stays(self):
        # the pull request holds the commit GitHub's search matched, but its head is another:
        # work committed after the merge is not merged
        cases = {"an open pull request": ("OPEN", "g" * 40, None),
                 "a later commit than the merged head": ("MERGED", "f" * 40, "g" * 40)}
        for label, (state, head, holds) in cases.items():
            with self.subTest(label):
                repo = Repo()
                repo.park("p", "g" * 40)
                repo.pr(9, state, "claude/p", head)
                repo.prs[-1]["holds"] = holds
                repo.window = []
                self.sync(repo)
                self.assertEqual(len(repo.linked), 1)
                self.assertEqual(repo.ran("git", "worktree", "remove"), [])

    def test_other_detached_worktrees_stay(self):
        cases = {
            "no app marker": dict(marker=False),
            "commits not on origin/master": dict(on_origin=False),
            "rebase in progress": dict(also=("rebase-merge",)),
            "holds a file": dict(status="!! 2-2/cad/lms/x.jpg\n"),
        }
        for label, case in cases.items():
            with self.subTest(label):
                repo = Repo()
                repo.park("p", "g" * 40, marker=case.get("marker", True),
                          status=case.get("status", ""), also=case.get("also", ()))
                if case.get("on_origin", True):
                    repo.ancestors.add("g" * 40)
                out = self.sync(repo)
                self.assertEqual(len(repo.linked), 1)
                self.assertEqual(repo.ran("git", "worktree", "remove"), [])
                self.assertNotIn("parked app worktree", out)
        repo = Repo()
        own = repo.park("nice-wescoff-f0ef77", "g" * 40)  # the session's own folder
        repo.ancestors.add("g" * 40)
        self.sync(repo, cwd=own)
        self.assertEqual(len(repo.linked), 1)

    def test_branches_checked_out_nowhere(self):
        repo = Repo()
        repo.branches.update({"merged": "j" * 40, "claude/annyeong": "k" * 40,
                              "moved-on": "l" * 40, "unmerged": "m" * 40})
        repo.pr(10, "MERGED", "merged", "j" * 40)
        repo.pr(11, "MERGED", "moved-on", "n" * 40)
        repo.ancestors.add("k" * 40)
        out = self.sync(repo)
        self.assertEqual(sorted(repo.branches), ["moved-on", "unmerged"])
        self.assertIn("deleted 2 merged branch(es) checked out nowhere: merged, claude/annyeong",
                      out)
        self.assertNotIn(("git", "branch", "-D", "master"), [c[0] for c in repo.calls])

    def test_the_primary_checkout_is_fast_forwarded(self):
        repo = Repo()
        repo.main["HEAD"] = "p" * 40
        repo.ancestors.add("p" * 40)
        out = self.sync(repo)
        self.assertEqual(repo.main["HEAD"], ORIGIN)
        self.assertEqual(repo.ran("git", "merge", "--ff-only")[0][1], PRIMARY)
        self.assertIn("primary checkout updated pppppppp -> oooooooo (3 commit(s))", out)

    def test_the_primary_checkout_is_not_forced(self):
        cases = (
            ({"main_dirty": " M CLAUDE.md\n"}, "has changes to tracked files"),
            ({}, "has commits that are not on GitHub"),  # HEAD not an ancestor
            ({"branch": "refs/heads/feature"}, "is on feature, not master"),
            ({"branch": None}, "is on a detached HEAD, not master"),
        )
        for change, expected in cases:
            with self.subTest(expected=expected):
                repo = Repo()
                repo.main["HEAD"] = "q" * 40
                if "main_dirty" in change:
                    repo.main_dirty = change["main_dirty"]
                    repo.ancestors.add("q" * 40)
                if "branch" in change:
                    if change["branch"]:
                        repo.main["branch"] = change["branch"]
                    else:
                        del repo.main["branch"]
                out = self.sync(repo)
                self.assertIn(expected, out)
                self.assertEqual(repo.ran("git", "merge"), [])
                self.assertEqual(repo.main["HEAD"], "q" * 40)

    def test_dry_run_changes_nothing(self):
        repo = Repo()
        repo.task("mt6", "drill/mt6", "a" * 40)
        repo.pr(288, "MERGED", "drill/mt6", "a" * 40)
        repo.branches["claude/annyeong"] = "k" * 40
        repo.ancestors.update({"k" * 40, "p" * 40})
        repo.main["HEAD"] = "p" * 40
        repo.task("gone", "chore/gone", "r" * 40, prunable=True)
        repo.park("pensive-dhawan-92fb03", "k" * 40)
        out = self.sync(repo, dry=True)
        for prefix in (("git", "worktree", "remove"), ("git", "worktree", "prune"),
                       ("git", "branch", "-D"), ("git", "merge")):
            self.assertEqual(repo.ran(*prefix), [], prefix)
        self.assertIn("would remove 1 merged task worktree(s)", out)
        self.assertIn("would remove 1 parked app worktree(s): pensive-dhawan-92fb03", out)
        self.assertIn("would delete 1 merged branch(es)", out)
        self.assertIn("would update the primary checkout", out)

    def test_without_github_nothing_is_removed(self):
        repo = Repo()
        repo.fetch_ok = repo.gh_ok = False
        repo.task("mt6", "drill/mt6", "a" * 40)
        repo.pr(288, "MERGED", "drill/mt6", "a" * 40)
        out = self.sync(repo)
        self.assertEqual(len(repo.linked), 1)
        self.assertIn("could not reach GitHub", out)
        self.assertIn("could not list pull requests", out)
        self.assertIn("[drill/mt6]  PR state unknown", out)

    def test_a_failed_removal_keeps_the_branch(self):
        repo = Repo()
        path = repo.task("mt6", "drill/mt6", "a" * 40)
        repo.pr(288, "MERGED", "drill/mt6", "a" * 40)
        repo.fail_remove.add(path)
        out = self.sync(repo)
        self.assertIn("drill/mt6", repo.branches)
        self.assertIn("[drill/mt6]  merged; removal failed", out)

    def test_stale_registrations_are_pruned(self):
        repo = Repo()
        repo.task("gone", "chore/gone", "r" * 40, prunable=True)
        self.sync(repo)
        self.assertEqual(len(repo.ran("git", "worktree", "prune")), 1)

    def test_empty_unregistered_folders_are_deleted(self):
        with tempfile.TemporaryDirectory() as tmp:
            primary = tmp.replace("\\", "/")
            area = os.path.join(tmp, ".claude", "worktrees")
            for name in ("empty", "full", "live"):
                os.makedirs(os.path.join(area, name))
            with open(os.path.join(area, "full", "kept.txt"), "w", encoding="utf-8") as f:
                f.write("x")
            repo = Repo(primary)
            repo.task("live", "chore/live", "s" * 40)
            out = self.sync(repo)
            self.assertEqual(sorted(os.listdir(area)), ["full", "live"])
            self.assertIn("unregistered folder(s) under .claude/worktrees left as they are: full",
                          out)

    def test_a_spent_budget_stops_every_command(self):
        # fetch, gh and the status calls could outlast the hook's 90 s timeout
        self.h.clock["deadline"] = time.monotonic() - 1
        self.assertEqual(self.h.run([sys.executable, "-c", "print(1)"], "."), (1, ""))
        self.assertTrue(self.h.clock["late"])

    def test_no_removal_starts_near_the_end_of_the_budget(self):
        repo = Repo()
        repo.task("mt6", "drill/mt6", "a" * 40)
        repo.pr(288, "MERGED", "drill/mt6", "a" * 40)
        repo.main["HEAD"] = "p" * 40
        repo.ancestors.add("p" * 40)
        self.h.clock["deadline"] = time.monotonic() + 5
        self.sync(repo)
        self.assertEqual(repo.ran("git", "worktree", "remove"), [])
        self.assertEqual(repo.ran("git", "merge"), [])
        self.assertTrue(self.h.clock["late"])

    def test_main_says_when_the_budget_ran_out(self):
        def spent(cwd, dry):
            self.h.clock["late"] = True
            return []
        out = io.StringIO()
        with mock.patch.object(self.h, "sync", spent), \
                mock.patch.object(sys, "stdin", io.StringIO("{}")), \
                mock.patch.object(sys, "stdout", out):
            self.assertEqual(self.h.main([]), 0)
        self.assertIn("stopped early: its 75 s budget ran out", out.getvalue())

    def test_outside_a_repository_it_is_silent(self):
        with mock.patch.object(self.h, "run", lambda args, cwd, timeout=30: (128, "")):
            self.assertEqual(self.h.sync("C:/elsewhere", False), [])

    def test_fail_open(self):
        out = io.StringIO()
        with mock.patch.object(self.h, "sync", side_effect=RuntimeError("boom")), \
                mock.patch.object(sys, "stdin", io.StringIO("{}")), \
                mock.patch.object(sys, "stdout", out):
            self.assertEqual(self.h.main([]), 0)
        self.assertIn("skipped after an internal error (RuntimeError)", out.getvalue())

    def test_only_the_hook_reads_stdin(self):
        class Unread(io.StringIO):
            def read(self, *args):
                raise AssertionError("stdin was read")
        with mock.patch.object(self.h, "sync", return_value=[]) as sync, \
                mock.patch.object(sys, "stdout", io.StringIO()):
            with mock.patch.object(sys, "stdin", Unread()):
                self.h.main(["--dry-run"])
            with mock.patch.object(sys, "stdin", io.StringIO(json.dumps({"cwd": "C:/x"}))):
                self.h.main(["--hook"])
        self.assertEqual([c.args[0] for c in sync.call_args_list], [os.getcwd(), "C:/x"])

    def test_the_real_entry_point_outside_a_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-B", str(ROOT / "_claude/scripts/session_start_sync.py"),
                 "--hook"],
                input=json.dumps({"cwd": tmp, "source": "startup"}), text=True,
                capture_output=True, timeout=60, cwd=tmp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_a_manual_run_does_not_wait_on_an_open_stdin(self):
        # 2026-10-14: run by hand in a Bash tool call whose text held a heredoc, the script got
        # the tool's own stdin pipe, which stays open, and waited on it for minutes
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile() as out:
            proc = subprocess.Popen(
                [sys.executable, "-B", str(ROOT / "_claude/scripts/session_start_sync.py")],
                stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, cwd=tmp)
            try:
                code = proc.wait(timeout=60)  # nothing is written to stdin, and it stays open
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                code = "still waiting after 60 s"
            finally:
                proc.stdin.close()
            out.seek(0)
            self.assertEqual((code, out.read()), (0, b""))


class HookWiring(unittest.TestCase):
    def test_wired_at_session_start(self):
        # --hook: without it the script reads no payload from stdin
        self.assertTrue(any(
            event == "SessionStart" and "startup" in (matcher or "") and "--hook" in command.split()
            for event, matcher, command in wiring("session_start_sync.py")))


if __name__ == "__main__":
    unittest.main()
