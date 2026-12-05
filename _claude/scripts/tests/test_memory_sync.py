"""check_memory_sync.py -- per-scope write-back, the command's repository, Git Bash
drive paths, an addition followed by an edit in the same window, the message's two
outcomes and root-scope target, tests that are not artifacts, and the retired classes that
count in archived terms only. Primer sources are artifacts like the other
_claude/ source areas.
The hook is exercised on throwaway git repositories; check_structure is stubbed out."""
import pathlib
import subprocess
import tempfile
import unittest

from _helpers import IS_WINDOWS, call_hook, load


def git(repo, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=repo,
                   capture_output=True, text=True, check=True)


class Analyze(unittest.TestCase):
    def setUp(self):
        self.h = load("_claude/scripts/check_memory_sync.py", "hook_analyze_test")

    def check(self, files, expected):
        self.assertEqual(len(self.h.analyze(files)), expected, files)

    def test_35_other_scope_memory_does_not_cover(self):
        self.check([("A", "2-2/fluids1/_claude/drills/new.tex"), ("M", "2-2/cad/_claude/topics/progress.md")], 1)

    def test_35_same_scope_memory_covers(self):
        self.check([("A", "2-2/fluids1/_claude/drills/new.tex"), ("M", "2-2/fluids1/_claude/topics/progress.md")], 0)

    def test_35_deleted_stable_is_not_a_write_back(self):
        self.check([("A", "2-2/fluids1/_claude/drills/new.tex"), ("D", "2-2/fluids1/_claude/topics/progress.md")], 1)

    def test_35_two_scopes_two_warnings(self):
        self.check([("A", "2-2/fluids1/_claude/drills/a.tex"), ("A", "2-2/cad/_claude/drills/b.tex")], 2)

    def test_35_studymaps_are_artifacts(self):
        self.check([("A", "2-2/fluids1/_claude/studymaps/ch1.typ")], 1)

    def test_primers_are_artifacts(self):
        self.check([("A", "2-2/fluids1/_claude/primers/Ch1_Primer.tex")], 1)
        self.check([("A", "2-2/fluids1/_claude/primers/Ch1_Primer.tex"),
                    ("M", "2-2/fluids1/_claude/topics/progress.md")], 0)

    def test_35_root_script_needs_root_memory(self):
        self.check([("A", "_claude/scripts/new_hook.py"), ("M", "_claude/management/topics/role.md")], 0)
        self.check([("A", "_claude/scripts/new_hook.py"), ("M", "2-2/cad/_claude/MEMORY.md")], 1)

    def test_35_archived_exam_hub_covers_its_subject(self):
        self.check([("A", "archive/2-1/thermo1/_claude/drills/x.tex"), ("M", "archive/2-1/exam-prep/thermo1/exam.md")], 0)

    def test_171_message_names_both_outcomes(self):
        [msg] = self.h.analyze([("A", "2-2/fluids1/_claude/drills/new.tex")])
        self.assertIn("record it in the scope's stable topics in a follow-up commit", msg)
        self.assertIn("if it changed no state, confirm that and proceed", msg)
        self.assertNotIn("Root-scope state", msg)

    def test_171_root_message_points_to_the_owning_topic(self):
        [msg] = self.h.analyze([("A", "_claude/scripts/new_tool.py")])
        self.assertIn("scope 'root'", msg)
        self.assertIn("_claude/management/MEMORY.md", msg)
        self.assertIn("not to MEMORY.md key facts", msg)

    def test_171_regression_tests_are_not_artifacts(self):
        self.check([("A", "_claude/scripts/tests/test_new_tool.py")], 0)
        self.check([("A", "_claude/scripts/tests/fixtures/new/data.json")], 0)
        self.check([("A", "_claude/scripts/new_tool.py")], 1)

    def test_171_retired_classes_count_in_archived_terms_only(self):
        self.check([("A", "2-2/x/_claude/drills/a.tex"), ("M", "2-2/x/_claude/candidates.md")], 1)
        self.check([("A", "archive/2-1/x/_claude/drills/a.tex"),
                    ("M", "archive/2-1/x/_claude/candidates.md")], 0)
        self.check([("A", "2-2/x/_claude/drills/a.tex"), ("M", "2-2/exam-prep/x/exam.md")], 1)


class RepositorySelection(unittest.TestCase):
    def setUp(self):
        self.h = load("_claude/scripts/check_memory_sync.py", "hook_repo_test")
        self.h.structure_fails = lambda cwd: []
        self.tmpdir = tempfile.TemporaryDirectory()
        tmp = pathlib.Path(self.tmpdir.name)
        self.ra, self.rb = tmp / "repoA", tmp / "repo B"
        for r in (self.ra, self.rb):
            r.mkdir()
            git(r, "init", "-q")
        (self.rb / "_claude" / "drills").mkdir(parents=True)
        (self.rb / "_claude" / "drills" / "x.tex").write_text("x", encoding="utf-8")
        git(self.rb, "add", "-A")
        git(self.rb, "commit", "-q", "-m", "add drill")
        (self.ra / "README.md").write_text("a", encoding="utf-8")
        git(self.ra, "add", "-A")
        git(self.ra, "commit", "-q", "-m", "readme")

    def tearDown(self):
        self.tmpdir.cleanup()

    def run_hook(self, cmd, cwd):
        code, _out, err = call_hook(self.h.main, {"cwd": str(cwd), "tool_input": {"command": cmd}})
        return code, err

    def test_36_git_C_other_repo_checked_there(self):
        code, err = self.run_hook(f'git -C "{self.rb}" commit -q -m x', self.ra)
        self.assertEqual(code, 2)
        self.assertIn("x.tex", err)

    def test_36_cd_other_repo_checked_there(self):
        code, err = self.run_hook(f'cd "{self.rb}" && git commit -q -m x', self.ra)
        self.assertEqual(code, 2)
        self.assertIn("x.tex", err)

    def test_36_plain_commit_in_cwd_silent(self):
        code, err = self.run_hook("git commit -q -m x", self.ra)
        self.assertEqual((code, err), (0, ""))

    def test_36_unexpandable_path_not_checked(self):
        code, err = self.run_hook("cd $WT && git commit -q -m x", self.ra)
        self.assertEqual(code, 2)
        self.assertIn("NOT CHECKED", err)

    def test_36_git_log_grep_commit_is_not_a_commit(self):
        self.assertEqual(self.run_hook("git log --grep commit", self.ra)[0], 0)

    def test_global_options_before_commit_still_make_it_a_commit(self):
        # COMMIT_RE once allowed only -C, --git-dir and --work-tree between git and commit,
        # so a commit run as `git -c <name>=<value> commit` was never checked.
        for options in ("-c user.name=t", '-c user.name="A B"', "-c user.name='A B'",
                        "--no-pager", "-p -c core.editor=true", "--namespace=n"):
            with self.subTest(options=options):
                code, err = self.run_hook(f"git {options} commit -q -m x", self.rb)
                self.assertEqual(code, 2)
                self.assertIn("x.tex", err)
        code, err = self.run_hook(f'git -c user.name=t -C "{self.rb}" commit -q -m x', self.ra)
        self.assertEqual(code, 2)
        self.assertIn("x.tex", err)

    def test_git_dir_and_work_tree_in_either_form_are_not_checked(self):
        for options in ("--git-dir .git", "--git-dir=.git", "--work-tree=.",
                        "-c x.y=z --work-tree ."):
            with self.subTest(options=options):
                code, err = self.run_hook(f"git {options} commit -q -m x", self.ra)
                self.assertEqual(code, 2)
                self.assertIn("NOT CHECKED", err)

    def test_global_options_before_another_subcommand_are_not_a_commit(self):
        for cmd in ("git --no-pager log --grep commit", "git -c x.y=z log commit",
                    "git -C . log --oneline commit"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.run_hook(cmd, self.rb), (0, ""))

    def test_36_two_commits_of_one_command_analysed_together(self):
        (self.rb / "_claude" / "management" / "topics").mkdir(parents=True)
        (self.rb / "_claude" / "management" / "topics" / "x.md").write_text("m", encoding="utf-8")
        git(self.rb, "add", "-A")
        git(self.rb, "commit", "-q", "-m", "memory")
        code, _ = self.run_hook(f'git -C "{self.rb}" commit -m a && git -C "{self.rb}" commit -m b', self.ra)
        self.assertEqual(code, 0)

    @staticmethod
    def git_bash_form(path):
        """`C:\\Users\\...\\repo B` as Git Bash writes it: `/c/Users/.../repo B`."""
        native = str(path.resolve())
        return "/" + native[0].lower() + native[2:].replace("\\", "/")

    @unittest.skipUnless(IS_WINDOWS, "Git Bash drive paths exist only on Windows")
    def test_171_git_bash_cd_path_checked_there(self):
        code, err = self.run_hook(f'cd "{self.git_bash_form(self.rb)}" && git commit -q -m x', self.ra)
        self.assertNotIn("NOT CHECKED", err)
        self.assertEqual(code, 2)
        self.assertIn("x.tex", err)

    @unittest.skipUnless(IS_WINDOWS, "Git Bash drive paths exist only on Windows")
    def test_171_git_bash_dash_C_path_checked_there(self):
        code, err = self.run_hook(f'git -C "{self.git_bash_form(self.rb)}" commit -q -m x', self.ra)
        self.assertNotIn("NOT CHECKED", err)
        self.assertEqual(code, 2)
        self.assertIn("x.tex", err)

    def test_171_added_then_modified_is_still_an_addition(self):
        (self.rb / "_claude" / "drills" / "x.tex").write_text("x2", encoding="utf-8")
        git(self.rb, "commit", "-q", "-am", "edit drill")
        self.assertIn(("A", "_claude/drills/x.tex"), self.h.recent_commit_files(str(self.rb)))
        code, err = self.run_hook("git commit -q -m x", self.rb)
        self.assertEqual(code, 2)
        self.assertIn("x.tex", err)

    def test_171_added_then_deleted_is_not_an_addition(self):
        git(self.rb, "rm", "-q", "_claude/drills/x.tex")
        git(self.rb, "commit", "-q", "-m", "drop drill")
        self.assertIn(("D", "_claude/drills/x.tex"), self.h.recent_commit_files(str(self.rb)))
        self.assertEqual(self.run_hook("git commit -q -m x", self.rb), (0, ""))


class GitBashPaths(unittest.TestCase):
    """`/c/...` names drive C: only on Windows; every other path is untouched."""

    def setUp(self):
        self.h = load("_claude/scripts/check_memory_sync.py", "hook_paths_test")

    def test_171_drive_paths_become_native_on_windows(self):
        for bash, native in (("/c/Users/x", "C:/Users/x"), ("/C/Users", "C:/Users"), ("/d", "D:/")):
            self.assertEqual(self.h._native_path(bash, windows=True), native)

    def test_171_other_paths_and_other_systems_are_unchanged(self):
        for path in ("/cd/x", "relative/x", "C:/x", "/mnt/c/x"):
            self.assertEqual(self.h._native_path(path, windows=True), path)
        self.assertEqual(self.h._native_path("/c/Users/x", windows=False), "/c/Users/x")


if __name__ == "__main__":
    unittest.main()
