"""run_checks.py -- the repository checks run on this computer since the GitHub Actions job
`repository-checks` was retired on 2026-10-11."""
import glob
import io
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from _helpers import ROOT, load


def fake(results):
    """A stand-in for subprocess.run: `results` maps a step's marker word to (code, out) or an
    exception to raise; the merge-base probe answers `results['probe']` (default 0)."""
    calls = []

    def run(args, cwd=None, stdout=None, **kwargs):
        calls.append(list(args))
        joined = " ".join(args)
        if "merge-base" in args:
            code = results.get("probe", 0)
            return subprocess.CompletedProcess(args, code, "" if code else "b" * 40, "")
        for marker, result in results.items():
            if marker != "probe" and marker in joined:
                if isinstance(result, BaseException):
                    raise result
                code, out = result
                stdout.write(out.encode("utf-8"))  # the step's temporary output file
                return subprocess.CompletedProcess(args, code)
        return subprocess.CompletedProcess(args, 0)
    run.calls = calls
    return run


class RunChecks(unittest.TestCase):
    def setUp(self):
        self.h = load("_claude/scripts/run_checks.py", "run_checks_test")
        self.mods = self.h.mods(str(ROOT))
        names = [mod.rsplit("/", 1)[1] for mod in self.mods]
        self.mod_steps = [step.format(name) for name in names
                          for step in ("mod validate ({})", "mod tests ({})")]
        # the JavaScript step exists only when there is a tests/test_*.js to run
        self.has_js = bool(glob.glob(os.path.join(str(ROOT), "_claude", "scripts", "tests", "test_*.js")))
        self.runners = ["python tests"] + (["javascript tests"] if self.has_js else [])
        # structure, syntax, the test runners and whitespace, plus two steps per mod
        self.total = 3 + len(self.runners) + len(self.mod_steps)

    def report(self, results):
        run = fake(results)
        out = io.StringIO()
        with mock.patch.object(self.h.subprocess, "run", run), mock.patch.object(sys, "stdout", out):
            code = self.h.main(["--root", str(ROOT)])
        return code, out.getvalue(), run.calls

    def test_every_step_runs_and_passes(self):
        code, out, calls = self.report({})
        self.assertEqual(code, 0)
        for step in ["structure", "syntax"] + self.runners + self.mod_steps + ["whitespace"]:
            self.assertIn("[checks] {}: ok".format(step), out)
        self.assertIn("[checks] {} passed.".format(self.total), out)
        for mod in self.mods:
            self.assertIn(["claude", "plugin", "validate", mod], calls)
            self.assertIn(["claude", "plugin", "test", mod], calls)
        # the merge base against the working tree, so a commit made in the
        # same command line as the push is still checked
        self.assertIn(["git", "diff", "--check", "b" * 40], calls)

    def test_a_failing_step_fails_the_run_and_shows_its_tail(self):
        code, out, calls = self.report({"unittest": (1, "FAIL: test_x\nAssertionError: boom\n")})
        self.assertEqual(code, 1)
        self.assertIn("[checks] python tests: FAIL", out)
        self.assertIn("    AssertionError: boom", out)
        self.assertIn("[checks] {} passed, 1 failed.".format(self.total - 1), out)
        # the later steps still ran
        self.assertIn("[checks] whitespace: ok", out)

    def test_structure_warnings_are_shown_even_when_it_passes(self):
        code, out, _ = self.report({"check_structure": (0, "WARN [INV8] unexpected top-level entry: x\n"
                                                           "check_structure: 0 failure(s)\n")})
        self.assertEqual(code, 0)
        self.assertIn("    WARN [INV8] unexpected top-level entry: x", out)

    def test_a_missing_program_or_base_is_skipped(self):
        code, out, _ = self.report({"node": FileNotFoundError(), "probe": 1})
        self.assertEqual(code, 0)
        if self.has_js:
            self.assertIn("[checks] javascript tests: skipped: node not found", out)
        self.assertIn("[checks] whitespace: skipped: no origin/master", out)
        skipped = 1 + self.has_js
        self.assertIn("[checks] {} passed, {} skipped.".format(self.total - skipped, skipped), out)

    def test_the_mod_checks_are_skipped_without_claude(self):
        # A checkout of its own with one mod folder: no mod lives in this repository.
        # "plugin" is in the mod commands only ("claude" is in every _claude/ path)
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "_claude", "scripts"))
            open(os.path.join(tmp, "_claude", "scripts", "check_structure.py"), "w").close()
            manifest = os.path.join(tmp, ".claude", "skills", "demo", ".claude-plugin")
            os.makedirs(manifest)
            open(os.path.join(manifest, "plugin.json"), "w").close()
            run, out = fake({"plugin": FileNotFoundError()}), io.StringIO()
            with mock.patch.object(self.h.subprocess, "run", run), mock.patch.object(sys, "stdout", out):
                code = self.h.main(["--root", tmp])
        self.assertEqual(code, 0)
        for step in ("mod validate (demo)", "mod tests (demo)"):
            self.assertIn("[checks] {}: skipped: claude not found".format(step), out.getvalue())
        # structure, syntax, python tests and whitespace; no JavaScript tests there
        self.assertIn("[checks] 4 passed, 2 skipped.", out.getvalue())

    def test_the_mods_are_the_skill_folders_with_a_plugin_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, has_manifest in (("gamma", True), ("beta", False), ("alpha", True)):
                folder = os.path.join(tmp, ".claude", "skills", name, ".claude-plugin")
                os.makedirs(folder)
                if has_manifest:
                    open(os.path.join(folder, "plugin.json"), "w").close()
            self.assertEqual(self.h.mods(tmp), [".claude/skills/alpha", ".claude/skills/gamma"])
            self.assertEqual(self.h.mods(os.path.join(tmp, "missing")), [])

    def test_a_step_that_hangs_fails(self):
        code, out, _ = self.report({"syntax": subprocess.TimeoutExpired("x", 300)})
        self.assertEqual(code, 1)
        self.assertIn("[checks] syntax: FAIL", out)
        self.assertIn("timed out after 300 s", out)

    def test_outside_a_checkout(self):
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(sys, "stdout", out):
            self.assertEqual(self.h.main(["--root", tmp]), 2)
        self.assertIn("is not a checkout of this repository", out.getvalue())


if __name__ == "__main__":
    unittest.main()
