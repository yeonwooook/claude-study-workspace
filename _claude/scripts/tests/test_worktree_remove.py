"""check_worktree_remove.py -- three task cleanups (2026-09-21/22) left emptied worktree
folders: a removal started inside the worktree cannot delete the folder on Windows."""
import json
import subprocess
import sys
import unittest

from _helpers import ROOT, call_hook, load, wiring

PRIMARY = "C:\\Users\\me\\school"
WT = PRIMARY + "\\.claude\\worktrees\\task"


class Blocking(unittest.TestCase):
    def setUp(self):
        self.h = load("_claude/scripts/check_worktree_remove.py", "worktree_remove_test")

    def run_hook(self, command, cwd=WT, tool="Bash"):
        code, _out, err = call_hook(self.h.main, {"tool_name": tool, "cwd": cwd,
                                                  "tool_input": {"command": command}})
        return code, err

    def test_removal_started_inside_the_worktree_is_blocked(self):
        for command in (
            "git worktree remove .claude/worktrees/task",
            "git worktree remove --force .claude/worktrees/task",
            # one of those cleanups: -C moves git, not the process that starts the command
            'P=/c/Users/me/school && git -C "$P" worktree remove .claude/worktrees/task 2>&1 | tail -2',
            # a same-command cd moves only the inner bash
            'cd "C:/Users/me/school" && git worktree remove .claude/worktrees/task',
            '"C:\\Program Files\\Git\\cmd\\git.exe" worktree remove task',
            'for w in task; do git worktree remove "$w"; done',
        ):
            with self.subTest(command=command):
                code, err = self.run_hook(command)
                self.assertEqual(code, 2)
                self.assertIn('cd "C:/Users/me/school"', err)

    def test_the_message_covers_a_session_that_started_inside_a_worktree(self):
        # 2026-10-01: a desktop-app session ran the advised `cd` and its shell was moved back
        code, err = self.run_hook("git worktree remove .claude/worktrees/task")
        self.assertEqual(code, 2)
        self.assertIn("started inside a worktree", err)
        self.assertIn("desktop app made to the app", err)

    def test_powershell_set_location_does_not_help(self):
        code, _ = self.run_hook(
            "Set-Location C:\\Users\\me\\school; & git worktree remove .claude\\worktrees\\task",
            tool="PowerShell")
        self.assertEqual(code, 2)

    def test_a_subfolder_of_the_worktree_counts(self):
        self.assertEqual(self.run_hook("git worktree remove task", cwd=WT + "\\2-2\\solidmech1")[0], 2)

    def test_git_C_into_the_worktree_is_blocked_from_anywhere(self):
        for command in ("git -C .claude/worktrees/task worktree remove .",
                        'git -C "C:/Users/me/school/.claude/worktrees/task" worktree remove task'):
            with self.subTest(command=command):
                code, err = self.run_hook(command, cwd=PRIMARY)
                self.assertEqual(code, 2)
                self.assertIn("Drop that -C", err)

    def test_removal_from_the_primary_checkout_passes(self):
        for command in ("git worktree remove .claude/worktrees/task",
                        'git -C "C:/Users/me/school" worktree remove .claude/worktrees/task',
                        'git -C "$WT" worktree remove "$WT"'):  # shell expansion: not resolved
            with self.subTest(command=command):
                self.assertEqual(self.run_hook(command, cwd=PRIMARY), (0, ""))
        self.assertEqual(self.run_hook("git worktree remove x", cwd="/home/me/school"), (0, ""))

    def test_other_commands_and_mentions_pass_inside_the_worktree(self):
        for command in (
            "git worktree list",
            "git worktree add --no-track -b chore/x .claude/worktrees/x origin/master",
            'grep -n "git worktree remove" CLAUDE.md',
            'git commit -m "Explain git worktree remove"',
            "echo git worktree remove",
            "# git worktree remove task",
            "git status # then git worktree remove task",
            "cat > body.md << 'EOF'\ngit worktree remove .claude/worktrees/task\nEOF\n"
            "gh pr create --body-file body.md",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.run_hook(command), (0, ""))

    def test_a_removal_after_a_comment_line_is_still_seen(self):
        self.assertEqual(self.run_hook("git status # tidy up\ngit worktree remove task")[0], 2)

    def test_untokenizable_text_is_scanned(self):
        code, err = self.run_hook('git worktree remove "unterminated')
        self.assertEqual(code, 2)
        self.assertIn("text scan", err)
        self.assertEqual(self.run_hook('echo "unterminated'), (0, ""))

    def test_fail_open(self):
        self.assertEqual(call_hook(self.h.main, "not json")[0], 0)
        self.assertEqual(self.run_hook("git worktree remove task", cwd=None), (0, ""))

    def test_blocks_through_the_real_entry_point(self):
        payload = json.dumps({"tool_name": "Bash", "cwd": WT,
                              "tool_input": {"command": "git worktree remove task"}})
        script = ROOT / "_claude/scripts/check_worktree_remove.py"
        result = subprocess.run([sys.executable, "-B", str(script)], input=payload, text=True,
                                capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("[worktree-remove]", result.stderr)


class HookWiring(unittest.TestCase):
    def test_wired_before_bash_and_powershell_commands(self):
        self.assertIn(("PreToolUse", "Bash|PowerShell"),
                      [(event, matcher) for event, matcher, _ in wiring("check_worktree_remove.py")])


if __name__ == "__main__":
    unittest.main()
