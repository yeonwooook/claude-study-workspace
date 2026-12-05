"""push_hooks.py -- the repository checks before a push, run on this computer since the GitHub
Actions jobs were retired on 2026-10-11."""
import os
import tempfile
import unittest
from unittest import mock

from _helpers import call_hook, load, wiring


class Target(unittest.TestCase):
    def setUp(self):
        self.h = load("_claude/scripts/push_hooks.py", "push_hooks_test")

    def target(self, command, cwd="/home/me/school"):
        return self.h.target(command, cwd)

    def test_pushes_and_their_checkout(self):
        n = os.path.normpath
        self.assertEqual(self.target("git push -u origin chore/x"), ("push", n("/home/me/school")))
        self.assertEqual(self.target('cd "/home/me/school/.claude/worktrees/t" && git push'),
                         ("push", n("/home/me/school/.claude/worktrees/t")))
        self.assertEqual(self.target("git -C .claude/worktrees/t push -q"),
                         ("push", n("/home/me/school/.claude/worktrees/t")))
        self.assertEqual(self.target("git status && git push origin HEAD"),
                         ("push", n("/home/me/school")))

    def test_prose_and_other_commands_do_not_count(self):
        for command in (
            'git commit -m "then git push it"',
            "echo git push",
            "# git push",
            "git push origin --delete old-branch",
            "git push --dry-run origin chore/x",
            "git push -n",
            "git log --grep push",
            "gh pr view 289",
            "gh pr create --base master --title x --body-file b.md",
            "cat > body.md << 'EOF'\ngit push\nEOF\n",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.target(command)[0], None)

    def test_a_checkout_that_needs_the_shell_is_unknown(self):
        self.assertEqual(self.target('cd "$WT" && git push'), ("push", None))
        self.assertEqual(self.target('git -C "$WT" push'), ("push", None))


class Hooks(unittest.TestCase):
    def setUp(self):
        self.h = load("_claude/scripts/push_hooks.py", "push_hooks_test")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.checkout = self.tmp.name

    def hook(self, event, command):
        code, _out, err = call_hook(self.h.main, {"hook_event_name": event, "cwd": self.checkout,
                                                  "tool_input": {"command": command}})
        return code, err

    def runner(self, code, report):
        """A run_checks.py in the temporary checkout that exits `code` after printing `report`."""
        scripts = os.path.join(self.checkout, "_claude", "scripts")
        os.makedirs(scripts, exist_ok=True)
        with open(os.path.join(scripts, "run_checks.py"), "w", encoding="utf-8") as f:
            f.write("import sys\nprint({!r})\nsys.exit({})\n".format(report, code))

    def test_a_failing_check_blocks_the_push(self):
        self.runner(1, "[checks] python tests: FAIL\n    AssertionError: boom")
        code, err = self.hook("PreToolUse", "git push -u origin chore/x")
        self.assertEqual(code, 2)
        self.assertIn("[pre-push] Blocked", err)
        self.assertIn("AssertionError: boom", err)

    def test_passing_checks_let_the_push_through(self):
        self.runner(0, "[checks] 6 passed.")
        self.assertEqual(self.hook("PreToolUse", "git push"), (0, ""))

    def test_a_runner_that_never_reports_lets_the_push_through(self):
        # a timeout or a failed start came back as exit 1 with no report
        self.runner(1, "unused")
        with mock.patch.object(self.h, "run", lambda args, cwd, timeout=60: (1, "")):
            self.assertEqual(self.hook("PreToolUse", "git push"), (0, ""))

    def test_no_runner_or_no_push_means_no_check(self):
        self.assertEqual(self.hook("PreToolUse", "git push"), (0, ""))  # older checkout
        self.runner(1, "would fail")
        self.assertEqual(self.hook("PreToolUse", "gh pr create --title x"), (0, ""))
        self.assertEqual(self.hook("PreToolUse", "git commit -m x"), (0, ""))

    def test_nothing_runs_after_a_push(self):
        # a session that loaded the settings before the after-push wiring left still calls it
        self.runner(1, "would fail")
        for command in ("git push", "gh pr create --title x"):
            with self.subTest(command=command):
                self.assertEqual(self.hook("PostToolUse", command), (0, ""))

    def test_fail_open(self):
        self.assertEqual(call_hook(self.h.main, "not json")[0], 0)


class HookWiring(unittest.TestCase):
    def test_wired_before_bash_only(self):
        self.assertEqual([(event, matcher) for event, matcher, _ in wiring("push_hooks.py")],
                         [("PreToolUse", "Bash")])


if __name__ == "__main__":
    unittest.main()
