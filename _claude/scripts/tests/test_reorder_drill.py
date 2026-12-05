"""reorder_drill.py -- duplicate source labels are refused before the file is touched."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

from _helpers import ROOT

SCRIPT = ROOT / "_claude/scripts/reorder_drill.py"
PRE = "\\documentclass{article}\n\\begin{document}\n"
POST = "\n\\end{document}\n"
EXAMHDR_DUP = PRE + "\\examhdr{1.1}{first}\nFIRST_UNIQUE\n\\examhdr{1.1}{second}\nSECOND_UNIQUE\n" + POST
EXAMHDR_OK = PRE + "\\examhdr{1.1}{a}\nA_BODY\n\\examhdr{1.2}{b}\nB_BODY\n\\examhdr{2.1}{c}\nC_BODY\n" + POST


def fenced(n, topic, body):
    return ("% ==========================================================\n"
            f"%  P{n}: {topic}\n"
            "% ==========================================================\n"
            f"\\prob{{{n}}}{{\n{body}\n}}\n")


FENCED_DUP = PRE + fenced(1, "one", "P1_BODY") + fenced(1, "again", "P1_AGAIN") + fenced(3, "three", "P3_BODY") + POST
FENCED_OK = PRE + fenced(1, "one", "P1_BODY") + fenced(2, "two", "P2_BODY") + fenced(3, "three", "P3_BODY") + POST


def run(tex, mapping):
    r = subprocess.run([sys.executable, str(SCRIPT), str(tex), mapping], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


class Reorder(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self.tmpdir.name)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_examhdr_duplicate_refused_untouched(self):
        t = self.tmp / "dup.tex"
        t.write_text(EXAMHDR_DUP, encoding="utf-8")
        rc, out = run(t, "1.1")
        self.assertNotEqual(rc, 0)
        self.assertEqual(t.read_text(encoding="utf-8"), EXAMHDR_DUP)
        self.assertNotIn("Traceback", out)

    def test_examhdr_reorder_works(self):
        t = self.tmp / "ok.tex"
        t.write_text(EXAMHDR_OK, encoding="utf-8")
        rc, _ = run(t, "2.1,1.1,1.2")
        after = t.read_text(encoding="utf-8")
        self.assertEqual(rc, 0)
        order = [after.find(x) for x in ("C_BODY", "A_BODY", "B_BODY")]
        self.assertEqual(order, sorted(order))
        self.assertTrue(all(after.count(x) == 1 for x in ("A_BODY", "B_BODY", "C_BODY")))

    def test_fenced_duplicate_refused_untouched(self):
        t = self.tmp / "fdup.tex"
        t.write_text(FENCED_DUP, encoding="utf-8")
        rc, out = run(t, "3,1,2")
        self.assertNotEqual(rc, 0)
        self.assertEqual(t.read_text(encoding="utf-8"), FENCED_DUP)
        self.assertNotIn("Traceback", out)

    def test_fenced_reorder_works(self):
        t = self.tmp / "fok.tex"
        t.write_text(FENCED_OK, encoding="utf-8")
        rc, _ = run(t, "3,1,2")
        after = t.read_text(encoding="utf-8")
        self.assertEqual(rc, 0)
        self.assertIn("(was P3)", after)
        self.assertTrue(all(after.count(x) == 1 for x in ("P1_BODY", "P2_BODY", "P3_BODY")))


if __name__ == "__main__":
    unittest.main()
