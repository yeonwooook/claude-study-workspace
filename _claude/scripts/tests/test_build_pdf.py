"""build_pdf.py -- explicit inputs, and timeouts, pass checks and a safe publish.
No xelatex/dvipdfmx: `run` and `shutil.which` are stubbed; a fake run produces the .xdv / .pdf."""
import os
import pathlib
import shutil
import sys
import tempfile
import types
import unittest

from _helpers import load, quiet

TEX = r"""\documentclass{article}
\usepackage{fontspec}
\usepackage{graphicx}
%\graphicspath{{C:/not/real/}}   a commented line must be ignored
\setmainfont{Latin Modern Roman}
\newfontfamily\kfont{TestFont.otf}
\begin{document}
Hello \includegraphics[width=1cm]{fig1.png} and \includegraphics{fig2}
\end{document}
"""


class Inputs(unittest.TestCase):
    def setUp(self):
        self.m = load(".claude/skills/drill/scripts/build_pdf.py", "build_pdf_inputs_test")

    def test_44_referenced_inputs_skip_comments_and_system_fonts(self):
        fonts, fig_dirs, figures = self.m.referenced_inputs(TEX)
        self.assertEqual(fonts, [("TestFont.otf", None)])
        self.assertEqual(fig_dirs, [])
        self.assertEqual(figures, ["fig1.png", "fig2"])

    def test_44_explicit_path_option_is_read(self):
        fonts, _, _ = self.m.referenced_inputs(r"\newfontfamily\kfont{A.otf}[Path=C:/fonts/]")
        self.assertEqual(fonts, [("A.otf", "C:/fonts/")])

    def test_44_preflight_reports_missing_then_passes(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = pathlib.Path(d)
            tex = tmp / "x.tex"
            tex.write_text(TEX, encoding="utf-8")
            fonts, fig = tmp / "fonts", tmp / "fig"
            fonts.mkdir()
            fig.mkdir()
            problems = self.m.preflight(tex, fonts, [tmp, fig])
            self.assertEqual(len(problems), 3)           # font, fig1.png, fig2
            (fonts / "TestFont.otf").write_bytes(b"")
            (fig / "fig1.png").write_bytes(b"")
            (fig / "fig2.pdf").write_bytes(b"")           # extension-less name resolves
            self.assertEqual(self.m.preflight(tex, fonts, [tmp, fig]), [])

    def test_44_kpathsea_env_lists_dirs_then_default(self):
        env = self.m.kpathsea_env(pathlib.Path("/f"), [pathlib.Path("/s"), pathlib.Path("/g")])
        sep = os.pathsep
        self.assertTrue(env["OPENTYPEFONTS"].startswith(str(pathlib.Path("/f")) + sep))
        self.assertTrue(env["TEXINPUTS"].startswith(str(pathlib.Path("/s")) + sep + str(pathlib.Path("/g")) + sep))


class Flow(unittest.TestCase):
    """main() end to end with a fake `run`: a subject layout <X>/_claude/drills/x.tex."""

    def setUp(self):
        self.m = load(".claude/skills/drill/scripts/build_pdf.py", "build_pdf_flow_test")
        self.tmpdir = tempfile.TemporaryDirectory()
        tmp = pathlib.Path(self.tmpdir.name)
        self.subject = tmp / "2-2" / "subj"
        (self.subject / "_claude" / "drills").mkdir(parents=True)
        (tmp / "_claude" / "fonts").mkdir(parents=True)
        (tmp / "_claude" / "fonts" / "TestFont.otf").write_bytes(b"")
        (self.subject / "fig").mkdir()
        (self.subject / "fig" / "fig1.png").write_bytes(b"")
        (self.subject / "fig" / "fig2.pdf").write_bytes(b"")
        self.tex = self.subject / "_claude" / "drills" / "x.tex"
        self.tex.write_text(TEX, encoding="utf-8")
        # a private shutil for the module under test: the real one is never mutated
        self.m.shutil = types.SimpleNamespace(which=lambda t: "tool-stub", copyfile=shutil.copyfile, rmtree=shutil.rmtree)
        self.calls = []

    def tearDown(self):
        self.tmpdir.cleanup()

    def fake_run(self, xelatex_rc=0, dvipdfmx_rc=0, make_xdv=True, make_pdf=True, log_line=""):
        def run(cmd, cwd, log, env, timeout):
            self.calls.append(cmd[0])
            log.write_text(log_line, encoding="utf-8")
            if cmd[0] == "xelatex":
                if make_xdv:
                    (cwd / "x.xdv").write_bytes(b"xdv")
                return xelatex_rc
            if make_pdf:
                (cwd / "x.pdf").write_bytes(b"%PDF-1.5\n...\n%%EOF\n")
            return dvipdfmx_rc
        return run

    def build(self, *extra):
        sys.argv = ["build_pdf.py", str(self.tex), *extra]
        return quiet(self.m.main)

    def test_45_happy_path_publishes_atomically(self):
        self.m.run = self.fake_run()
        code, out = self.build()
        self.assertEqual(code, 0, out)
        target = self.subject / "drills" / "x.pdf"
        self.assertTrue(target.exists())
        self.assertEqual(list((self.subject / "drills").glob("*.building")), [])
        self.assertIn("OK", out)

    def test_relative_graphicspath_reaches_compiler_from_scratch_directory(self):
        images = self.subject / "lms" / "figures"
        images.mkdir(parents=True)
        (images / "new.png").write_bytes(b"image")
        text = TEX.replace(r"\begin{document}",
                           "\\graphicspath{{../../lms/figures/}}\n\\begin{document}")
        text = text.replace("{fig1.png}", "{new.png}")
        self.tex.write_text(text, encoding="utf-8")
        fake = self.fake_run()

        def compiler(cmd, cwd, log, env, timeout):
            self.assertNotEqual(cwd, self.tex.parent)
            self.assertIn(str(images.resolve()), env["TEXINPUTS"].split(os.pathsep))
            return fake(cmd, cwd, log, env, timeout)

        self.m.run = compiler
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.calls, ["xelatex", "miktex-dvipdfmx"])

    def test_45_timeout_fails_with_exit_1(self):
        self.m.run = lambda cmd, cwd, log, env, timeout: None
        code, out = self.build("--timeout", "5")
        self.assertEqual(code, 1)
        self.assertIn("timed out", out)

    def test_45_nonzero_xelatex_with_leftover_xdv_fails(self):
        self.m.run = self.fake_run(xelatex_rc=1)
        code, out = self.build()
        self.assertEqual(code, 1)
        self.assertIn("exited 1", out)

    def test_45_ignore_errors_builds_from_xdv(self):
        self.m.run = self.fake_run(xelatex_rc=1)
        code, _ = self.build("--ignore-errors")
        self.assertEqual(code, 0)

    def test_45_locked_target_exits_3_and_keeps_old_pdf(self):
        self.m.run = self.fake_run()
        target = self.subject / "drills"
        target.mkdir()
        (target / "x.pdf").write_bytes(b"OLD")
        real_replace = self.m.os.replace

        def locked(src, dst):
            raise PermissionError("held open")

        self.m.os.replace = locked
        try:
            code, out = self.build()
        finally:
            self.m.os.replace = real_replace
        self.assertEqual(code, 3)
        self.assertEqual((target / "x.pdf").read_bytes(), b"OLD")
        self.assertEqual(list(target.glob("*.building")), [])

    def test_44_missing_figure_reported_before_any_run(self):
        (self.subject / "fig" / "fig1.png").unlink()
        self.m.run = self.fake_run()
        code, out = self.build()
        self.assertEqual(code, 1)
        self.assertIn("FAIL inputs", out)
        self.assertIn("fig1.png", out)
        self.assertEqual(self.calls, [])

    def test_44_missing_tool_reported(self):
        self.m.shutil.which = lambda t: None
        code, out = self.build()
        self.assertEqual(code, 1)
        self.assertIn("FAIL tool", out)


if __name__ == "__main__":
    unittest.main()
