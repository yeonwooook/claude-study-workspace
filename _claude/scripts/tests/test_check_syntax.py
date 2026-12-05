"""check_syntax.py -- the syntax check parses every tracked .py outside archive/;
an allowlist of live folders used to leave the courseplan scripts and the subjects'
_claude/tools/ helpers unparsed. `archive` is a path component, as in check_structure.
Exercised on throwaway git repositories under tempfile; nothing is executed, no .js is
tracked (so node is not needed), and nothing outside the temporary directory is written."""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

from _helpers import ROOT, load

SCRIPT = ROOT / "_claude" / "scripts" / "check_syntax.py"
BROKEN = "def broken(:\n"
VALID = "x = 1\n"


class TrackedPython(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)   # git leaves read-only files on Windows
        self.dir = pathlib.Path(self.tmp.name)
        # Hermetic git: a developer's global core.excludesFile must not change what is tracked.
        self.env = dict(os.environ,
                        GIT_CONFIG_GLOBAL=str(self.dir / "no-global-gitconfig"),
                        GIT_CONFIG_SYSTEM=str(self.dir / "no-system-gitconfig"),
                        PYTHONIOENCODING="utf-8")

    def check(self, files):
        """Track `files` ({rel: text}) in a fresh repository and run the check there, the way
        run_checks.py does; returns (exit code, stdout)."""
        repo = self.dir / "repo"
        repo.mkdir()
        for rel, text in files.items():
            path = repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        for args in (["init", "-q"], ["add", "-A"]):  # the index is what ls-files lists
            subprocess.run(["git", *args], cwd=repo, capture_output=True, check=True,
                           env=self.env)
        r = subprocess.run([sys.executable, "-B", str(SCRIPT)], cwd=repo, capture_output=True,
                           encoding="utf-8", errors="replace", env=self.env)
        return r.returncode, r.stdout

    def test_python_outside_the_old_allowlist_is_parsed(self):
        code, out = self.check({"_claude/courseplan/scripts/plan.py": BROKEN,
                                "2-2/s/_claude/tools/helper.py": BROKEN,
                                "_claude/scripts/live.py": VALID})
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL _claude/courseplan/scripts/plan.py:", out)
        self.assertIn("FAIL 2-2/s/_claude/tools/helper.py:", out)
        self.assertIn("check_syntax: 3 .py parsed, 0 .js checked, 2 failure(s).", out)

    def test_archived_python_is_not_parsed(self):
        code, out = self.check({"archive/2-1/s/_claude/calculator/old.py": BROKEN,
                                "_claude/guides/archive/old.py": BROKEN,
                                "2-2/s/_claude/tools/helper.py": VALID})
        self.assertEqual(code, 0, out)
        self.assertNotIn("FAIL", out)
        self.assertIn("check_syntax: 1 .py parsed, 0 .js checked, 0 failure(s).", out)

    def test_archive_is_a_path_component_not_a_name_fragment(self):
        mod = load("_claude/scripts/check_syntax.py", "check_syntax_test")
        self.assertTrue(mod.is_archived("archive/2-1/a.py"))
        self.assertTrue(mod.is_archived("_claude/guides/archive/a.py"))
        self.assertTrue(mod.is_archived("x\\archive\\a.py"))
        self.assertFalse(mod.is_archived("archived/a.py"))
        self.assertFalse(mod.is_archived("x/my-archive.py"))
        self.assertFalse(mod.is_archived("x/archive.py"))


if __name__ == "__main__":
    unittest.main()
