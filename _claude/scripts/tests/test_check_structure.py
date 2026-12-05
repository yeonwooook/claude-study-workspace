"""check_structure.py -- a run that could not read its inputs must never be
reported as a clean pass, and a non-ASCII path must reach the invariants unescaped.
The checks that share a fact must share its source -- the current term comes
from `_claude/TERM.md` alone (INV8/INV11/INV12), `archive` is one path-component rule
(INV2/INV10/INV11), INV5 checks the index<->topics relation in both directions, and
a fenced code block is an example rather than a reference (INV2/INV11).
INV12 covers every build-output dir, examsets/ included, each against its own source dir.
Exercised on throwaway git repositories under tempfile; no remote, no network, and
nothing outside the temporary directory is written."""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

from _helpers import IS_WINDOWS, ROOT, load

SCRIPT = ROOT / "_claude" / "scripts" / "check_structure.py"

# The fixture path is deliberately non-ASCII with a space and a quote: `git ls-files`
# in line mode octal-escapes and quotes exactly these ("2-2/\355\225\234..."), which is
# the defect under test. Windows filenames cannot contain `"`, so it is added elsewhere.
SUBJECT_DIR = "2-2/한글과목/_claude/drills"
TEX_NAME = "a b's.tex" if IS_WINDOWS else 'a b"s.tex'
TEX_PATH = SUBJECT_DIR + "/" + TEX_NAME

IGNORE_ALL_TEX = "*.pdf\n*.tex\n"
IGNORE_WITH_EXCEPTION = (IGNORE_ALL_TEX
                         + "!2-2/**/*.tex\n")


class RepoCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)   # git leaves read-only pack files on Windows
        self.dir = pathlib.Path(self.tmp.name)
        # Hermetic git: a developer's global core.excludesFile must not change what
        # INV1's probe sees. UTF-8 pipes so the non-ASCII path survives a console
        # code page that cannot encode it.
        self.env = dict(os.environ,
                        GIT_CONFIG_GLOBAL=str(self.dir / "no-global-gitconfig"),
                        GIT_CONFIG_SYSTEM=str(self.dir / "no-system-gitconfig"),
                        PYTHONIOENCODING="utf-8")
        self.mod = load("_claude/scripts/check_structure.py", "check_structure_test")

    def git(self, repo, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
                       cwd=repo, capture_output=True, encoding="utf-8", errors="replace",
                       check=True, env=self.env)

    def write(self, repo, rel, text):
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def make_repo(self, gitignore="*.pdf\n", extra=()):
        """A repository satisfying every required input, plus `extra` (rel, text) files."""
        repo = self.dir / "repo"
        repo.mkdir()
        self.git(repo, "init", "-q")
        self.write(repo, "CLAUDE.md", "# rules\n")
        self.write(repo, "_claude/TERM.md", "**Current semester**: 2-2\n")
        self.write(repo, ".gitignore", gitignore)
        for rel, text in extra:
            self.write(repo, rel, text)
        self.git(repo, "add", "-A")     # a throwaway fixture, not the workspace repo
        self.git(repo, "commit", "-q", "-m", "fixture")
        return repo

    def make_tex_repo(self, gitignore):
        """Track the .tex first, then land the ignore rule on top of it -- the
        tracked-but-ignored shape INV1/INV6 exist to catch."""
        repo = self.make_repo(extra=[(TEX_PATH, "% fixture\n")])
        self.write(repo, ".gitignore", gitignore)
        self.git(repo, "add", "--", ".gitignore")
        self.git(repo, "commit", "-q", "-m", "ignore rules")
        return repo

    def script(self, root):
        """Run it the way the user and run_checks.py do: a fresh process, exit code and stdout."""
        return subprocess.run([sys.executable, "-B", str(SCRIPT), "--root", str(root)],
                              capture_output=True, encoding="utf-8", errors="replace",
                              env=self.env)

    def tagged(self, repo, tag, kind="warns"):
        """Run the checks on `repo`, which must complete; returns the `kind` ("warns" or
        "fails") lines that start with `tag`, and all of them for the failure message."""
        fails, warns, errors = self.mod.run(str(repo))
        self.assertEqual(errors, [])
        lines = fails if kind == "fails" else warns
        return [line for line in lines if line.startswith(tag)], lines


class Preconditions(RepoCase):
    def test_37_no_repository_is_an_error_not_a_pass(self):
        empty = self.dir / "empty"
        empty.mkdir()
        fails, warns, errors = self.mod.run(str(empty))
        self.assertEqual((fails, warns), ([], []))
        self.assertTrue(any("repository not identified" in e for e in errors), errors)
        r = self.script(empty)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("ERROR ", r.stdout)
        self.assertIn("INCOMPLETE", r.stdout)
        self.assertNotIn("check_structure: 0 failure(s)", r.stdout)

    def test_37_broken_gitdir_is_an_error(self):
        broken = self.dir / "broken"
        broken.mkdir()
        (broken / ".git").write_text("gitdir: /nonexistent\n", encoding="utf-8")
        r = self.script(broken)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("ERROR ", r.stdout)
        self.assertIn("INCOMPLETE", r.stdout)

    def test_37_root_that_is_not_a_directory_is_an_error(self):
        r = self.script(self.dir / "does-not-exist")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("not a directory", r.stdout)

    def test_37_missing_binary_is_an_error_not_a_silent_skip(self):
        with self.assertRaises(self.mod.CheckError):
            self.mod._run(["no-such-binary-check-structure-37"], str(self.dir))

    def test_37_failed_git_command_is_an_error_not_an_empty_list(self):
        self.mod.ROOT = str(self.dir)          # not a repository: git exits 128
        with self.assertRaises(self.mod.CheckError):
            self.mod._git(["ls-files", "-z"])


class RequiredInputs(RepoCase):
    def test_37_minimal_repository_runs_completely(self):
        r = self.script(self.make_repo())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("check_structure: 0 failure(s)", r.stdout)
        self.assertNotIn("INCOMPLETE", r.stdout)
        self.assertNotIn("ERROR ", r.stdout)

    def test_37_missing_claude_md_is_an_error(self):
        repo = self.make_repo()
        (repo / "CLAUDE.md").unlink()          # still tracked, no longer readable
        r = self.script(repo)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertTrue(any(ln.startswith("ERROR ") and "CLAUDE.md" in ln
                            for ln in r.stdout.splitlines()), r.stdout)

    def test_37_missing_term_md_is_an_error(self):
        repo = self.make_repo()
        (repo / "_claude" / "TERM.md").unlink()
        r = self.script(repo)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertTrue(any(ln.startswith("ERROR ") and "TERM.md" in ln
                            for ln in r.stdout.splitlines()), r.stdout)

    def test_37_term_md_without_its_marker_line_is_an_error(self):
        repo = self.make_repo()
        self.write(repo, "_claude/TERM.md", "# Term State\nno marker line here\n")
        r = self.script(repo)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("Current semester", r.stdout)

    def test_37_one_erroring_invariant_does_not_hide_the_others(self):
        repo = self.make_repo()
        (repo / "_claude" / "TERM.md").unlink()
        fails, warns, errors = self.mod.run(str(repo))
        self.assertEqual(fails, [])            # INV1/INV3/INV6 still ran and passed
        self.assertTrue(any(e.startswith("[INV11]") for e in errors), errors)

    def test_37_optional_topics_dir_is_not_an_error(self):
        repo = self.make_repo(extra=[("_claude/MEMORY.md", "| `x` | y | always |\n")])
        r = self.script(repo)          # no _claude/topics/ -- INV5 skips it silently
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_37_read_of_a_missing_required_input_raises(self):
        self.mod.run(str(self.make_repo()))
        with self.assertRaises(self.mod.CheckError):
            self.mod.read("_claude/absent.md")


class PathEncoding(RepoCase):
    def test_37_tracked_files_returns_the_unescaped_path(self):
        self.mod.run(str(self.make_tex_repo(IGNORE_WITH_EXCEPTION)))
        self.assertIn(TEX_PATH, self.mod.tracked_files())

    def test_37_ignored_tex_fails_naming_the_real_directory(self):
        r = self.script(self.make_tex_repo(IGNORE_ALL_TEX))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertNotIn("INCOMPLETE", r.stdout)
        lines = r.stdout.splitlines()
        self.assertTrue(any(ln.startswith("FAIL [INV1]") and SUBJECT_DIR in ln
                            for ln in lines), r.stdout)
        self.assertTrue(any(ln.startswith("FAIL [INV6]") and TEX_PATH in ln
                            for ln in lines), r.stdout)

    def test_37_tex_exception_makes_the_repository_pass(self):
        r = self.script(self.make_tex_repo(IGNORE_WITH_EXCEPTION))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("check_structure: 0 failure(s)", r.stdout)


class IgnoreProbe(RepoCase):
    def test_37_check_ignore_answers_zero_and_one(self):
        self.mod.run(str(self.make_repo()))
        tex = "2-2/x/_claude/drills/a.tex"
        self.assertEqual(self.mod.ignored_paths(["build/out.pdf", tex]), {"build/out.pdf"})
        self.assertEqual(self.mod.ignored_paths([tex]), set())

    def test_37_check_ignore_failure_is_not_a_no(self):
        self.mod.run(str(self.make_repo()))
        self.mod._run = lambda argv, cwd, stdin=None: subprocess.CompletedProcess(
            argv, 128, "", "fatal: not a git repository")
        with self.assertRaises(self.mod.CheckError):
            self.mod.ignored_paths(["2-2/x/_claude/drills/a.tex"])


class TermSource(RepoCase):
    """INV8 and INV12 read the term from TERM.md, not from a constant in the script."""

    TERM_31 = ("_claude/TERM.md", "**Current semester**: 3-1\n")

    def test_48_inv8_whitelists_the_term_term_md_names(self):
        repo = self.make_repo(extra=[self.TERM_31,
                                     ("3-1/subj/_claude/MEMORY.md", "# live\n"),
                                     ("2-2/subj/_claude/MEMORY.md", "# last term\n")])
        inv8, warns = self.tagged(repo, "[INV8]")
        self.assertEqual(len(inv8), 1, warns)          # 3-1 is current: not a stray
        self.assertIn("term folder 2-2", inv8[0])
        self.assertIn("Term Lifecycle", inv8[0])

    def test_48_inv12_scans_the_current_term_only(self):
        repo = self.make_repo(extra=[self.TERM_31,
                                     ("3-1/s/drills/x.pdf", "%PDF fixture\n"),
                                     ("2-2/s/drills/x.pdf", "%PDF fixture\n")])
        inv12, warns = self.tagged(repo, "[INV12]")
        self.assertEqual(len(inv12), 1, warns)         # 2-2 is out of scope now
        self.assertIn("3-1/s/drills/x.pdf", inv12[0])

    def test_48_inv12_is_quiet_when_the_source_is_saved(self):
        repo = self.make_repo(extra=[self.TERM_31,
                                     ("3-1/s/drills/x.pdf", "%PDF fixture\n"),
                                     ("3-1/s/_claude/drills/x.tex", "% fixture\n")])
        inv12, warns = self.tagged(repo, "[INV12]")
        self.assertEqual(inv12, [], warns)


class OrphanPdfSources(RepoCase):
    """INV12 reads every build-output dir of STRUCTURE.md > File Storage against the dir its
    sources live in: each mirrors its own name, except examsets/, whose sources are drills."""

    PDF = "%PDF fixture\n"

    def inv12_of(self, extra):
        return self.tagged(self.make_repo(extra=extra), "[INV12]")

    def test_every_output_dir_is_scanned_and_other_dirs_are_not(self):
        outdirs = ("drills", "passages", "notes", "primers", "studymaps", "examsets")
        inv12, warns = self.inv12_of([("2-2/s/%s/x.pdf" % d, self.PDF) for d in outdirs]
                                     + [("2-2/s/slides/x.pdf", self.PDF),
                                        ("2-2/s/hw/x.pdf", self.PDF)])
        self.assertEqual(len(inv12), len(outdirs), warns)
        for d in outdirs:
            self.assertTrue(any("2-2/s/%s/x.pdf" % d in w for w in inv12), inv12)

    def test_an_examset_is_quiet_when_its_source_is_a_drill(self):
        inv12, warns = self.inv12_of([("2-2/s/examsets/M1_Mock.pdf", self.PDF),
                                      ("2-2/s/_claude/drills/M1_Mock.tex", "% fixture\n")])
        self.assertEqual(inv12, [], warns)

    def test_an_orphan_examset_names_the_drill_source_dir(self):
        inv12, warns = self.inv12_of([("2-2/s/examsets/M1_Mock.pdf", self.PDF)])
        self.assertEqual(len(inv12), 1, warns)
        self.assertIn("2-2/s/examsets/M1_Mock.pdf has no source in _claude/drills/", inv12[0])

    def test_an_examset_source_outside_the_drill_sources_does_not_count(self):
        inv12, warns = self.inv12_of([("2-2/s/examsets/M1_Mock.pdf", self.PDF),
                                      ("2-2/s/_claude/examsets/M1_Mock.tex", "% fixture\n")])
        self.assertEqual(len(inv12), 1, warns)
        self.assertIn("_claude/drills/", inv12[0])


class ArchiveRule(RepoCase):
    """`archive` is a path COMPONENT -- root and nested archives, nothing else."""

    STALE = "the index file used to be called memory.md\n"

    def test_48_is_archived_matches_a_component_not_a_substring(self):
        self.assertTrue(self.mod.is_archived("archive/a.md"))
        self.assertTrue(self.mod.is_archived("x/archive/a.md"))
        self.assertFalse(self.mod.is_archived("archived/a.md"))
        self.assertFalse(self.mod.is_archived("x/my-archive.md"))

    def test_48_inv2_skips_root_and_nested_archives_only(self):
        repo = self.make_repo(extra=[("archive/2-1/x/_claude/topics/h.md", self.STALE),
                                     ("_claude/guides/archive/g.md", self.STALE),
                                     ("2-2/s/_claude/topics/t.md", self.STALE)])
        inv2, warns = self.tagged(repo, "[INV2]")
        self.assertEqual(len(inv2), 1, warns)
        self.assertIn("2-2/s/_claude/topics/t.md", inv2[0])


class FencedCode(RepoCase):
    """A name inside a ``` fence is example code, not a claim about this repo."""

    def warns_of(self, rel, text, tag):
        return self.tagged(self.make_repo(extra=[(rel, text)]), tag)

    def test_48_inv2_ignores_a_fenced_code_block(self):
        inv2, warns = self.warns_of("2-2/s/_claude/topics/t.md",
                                    "prose\n\n```bash\ncat memory.md\n```\n", "[INV2]")
        self.assertEqual(inv2, [], warns)

    def test_48_inv2_still_reports_the_same_line_unfenced(self):
        inv2, warns = self.warns_of("2-2/s/_claude/topics/t.md",
                                    "prose\n\ncat memory.md\n", "[INV2]")
        self.assertEqual(len(inv2), 1, warns)

    def test_48_inv11_ignores_a_fenced_code_block(self):
        inv11, warns = self.warns_of("2-2/s/_claude/MEMORY.md",
                                     "# index\n\n```\ncurrent term 2-1\n```\n", "[INV11]")
        self.assertEqual(inv11, [], warns)

    def test_48_inv11_still_reports_the_same_line_unfenced(self):
        inv11, warns = self.warns_of("2-2/s/_claude/MEMORY.md",
                                     "# index\n\ncurrent term 2-1\n", "[INV11]")
        self.assertEqual(len(inv11), 1, warns)
        self.assertIn("2-1", inv11[0])


class MemoryIndexRoutes(RepoCase):
    """INV5's reverse direction -- an index row must route to a file that is there."""

    TABLE = "| file | contents | load |\n|---|---|---|\n%s"

    def inv5_of(self, extra):
        return self.tagged(self.make_repo(extra=extra), "[INV5]")

    def test_48_inv5_reports_a_row_routing_to_a_missing_topic(self):
        inv5, warns = self.inv5_of([("_claude/MEMORY.md",
                                     self.TABLE % "| `topics/missing.md` | x | always |\n")])
        self.assertEqual(len(inv5), 1, warns)
        self.assertIn("topics/missing.md", inv5[0])
        self.assertIn("Rule 0 step 3", inv5[0])

    def test_48_inv5_is_quiet_when_the_routed_topic_exists(self):
        inv5, warns = self.inv5_of([("_claude/MEMORY.md",
                                     self.TABLE % "| `topics/there.md` | x | always |\n"),
                                    ("_claude/topics/there.md", "# there\n")])
        self.assertEqual(inv5, [], warns)

    def test_48_inv5_skips_a_struck_through_retirement_row(self):
        inv5, warns = self.inv5_of([("_claude/MEMORY.md",
                                     self.TABLE % "| ~~`topics/old.md`~~ | retired | on demand |\n")])
        self.assertEqual(inv5, [], warns)

    def test_48_inv5_still_reports_an_unindexed_topic_file(self):
        inv5, warns = self.inv5_of([("_claude/MEMORY.md", "# index\n"),
                                    ("_claude/topics/orphan.md", "# orphan\n")])
        self.assertEqual(len(inv5), 1, warns)
        self.assertIn("topics/orphan.md exists", inv5[0])


class CurrentLmsDestinations(RepoCase):
    """Current LMS mappings cannot send downloads to the historical reference tree."""

    LMS = "2-2/s/_claude/sources/lms_COURSE.md"

    def table(self, destination, note="reissued for this course", header="local path"):
        return ("| original name | %s | note |\n|---|---|---|\n"
                "| old_2023.pdf | %s | %s |\n" % (header, destination, note))

    def test_current_assignment_under_ref_fails_without_local_originals(self):
        repo = self.make_repo(extra=[(self.LMS, self.table("`ref/lms/assignment.pdf`"))])
        result = self.script(repo)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("FAIL [INV13]", result.stdout)
        self.assertIn(self.LMS + ":3", result.stdout)

    def test_current_paths_allow_historical_comparisons_in_other_cells(self):
        text = self.table("`hw/hw0_ABC/exercise.pdf`", "compare `ref/hw/past.pdf`")
        text += "\n" + self.table("`lms/data.xlsx`", "source `ref/lms/old.png`")
        text += "\n" + self.table("`slides/old_2023.pdf`", "PDF date predates this term")
        repo = self.make_repo(extra=[(self.LMS, text)])
        fails, warns, errors = self.mod.run(str(repo))
        self.assertEqual((fails, errors), ([], []))

    def test_legacy_column_labels_and_absolute_windows_paths_are_checked(self):
        text = self.table("`2-2/s/ref/hw/x.pdf`", header="filed as")
        text += "\n" + self.table(r"`C:\school\2-2\s\ref\lms\x.pdf`", header="saved as")
        inv13, fails = self.tagged(self.make_repo(extra=[(self.LMS, text)]), "[INV13]", "fails")
        self.assertEqual(len(inv13), 2, fails)

    def test_only_the_term_named_in_term_md_is_checked(self):
        bad = self.table("`ref/exams/x.pdf`")
        repo = self.make_repo(extra=[("_claude/TERM.md", "**Current semester**: 3-1\n"),
                                     (self.LMS, bad),
                                     ("archive/2-1/s/_claude/sources/lms_C.md", bad),
                                     ("3-1/s/_claude/sources/lms_C.md", bad)])
        inv13, fails = self.tagged(repo, "[INV13]", "fails")
        self.assertEqual(len(inv13), 1, fails)
        self.assertIn("3-1/s/", inv13[0])

    def test_fenced_examples_and_other_tables_are_not_destinations(self):
        text = "```md\n" + self.table("`ref/lms/example.pdf`") + "```\n\n"
        text += self.table("`lms/real.pdf`")
        text += "\n| source | note |\n|---|---|\n| `ref/hw/old.pdf` | context |\n"
        repo = self.make_repo(extra=[(self.LMS, text)])
        fails, warns, errors = self.mod.run(str(repo))
        self.assertEqual((fails, errors), ([], []))


class HarnessFrontmatter(RepoCase):
    """An unparseable skill/agent/output-style frontmatter loads with no fields."""

    SKILL = ".claude/skills/demo/SKILL.md"

    def page(self, *items, body="# /demo - heading\n"):
        return "---\nname: demo\n" + "".join(i + "\n" for i in items) + "---\n\n" + body

    def inv14_of(self, extra):
        return self.tagged(self.make_repo(extra=extra), "[INV14]", "fails")

    def test_165_two_unquoted_groups_fail_naming_file_line_and_key(self):
        repo = self.make_repo(extra=[(self.SKILL, self.page(
            "description: Demo skill.", "argument-hint: [subject] [target]"))])
        inv14, fails = self.tagged(repo, "[INV14]", "fails")
        self.assertEqual(len(inv14), 1, fails)
        self.assertIn(self.SKILL + ":4", inv14[0])
        self.assertIn("`argument-hint:`", inv14[0])
        r = self.script(repo)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("FAIL [INV14]", r.stdout)

    def test_165_valid_values_pass(self):
        inv14, fails = self.inv14_of([(self.SKILL, self.page(
            'argument-hint: "[subject] [target]"',
            "arguments: subject target",
            "tools: [Read, Grep]",
            "limits: {depth: 1}  # trailing comment",
            "description: Use [x] then [y] in prose.",
            "pattern: ['a]b', c]",
            "names: ['it''s]', b]",
            'hooks: [{command: "say \\"]\\" now"}]',
            "multi: [a,",
            "  b]",
            body="# /demo\n\nargument-hint: [not] [frontmatter]\n"))])
        self.assertEqual(inv14, [], fails)

    def test_165_agents_and_output_styles_are_checked_other_files_are_not(self):
        bad = self.page("argument-hint: [a] [b]")
        inv14, fails = self.inv14_of([(".claude/agents/demo.md", bad),
                                      (".claude/output-styles/demo.md", bad),
                                      (".claude/skills/demo/references/notes.md", bad),
                                      ("_claude/guides/demo.md", bad)])
        self.assertEqual(len(inv14), 2, fails)
        self.assertTrue(any(".claude/agents/demo.md:3" in f for f in inv14), inv14)
        self.assertTrue(any(".claude/output-styles/demo.md:3" in f for f in inv14), inv14)

    def test_165_escaped_quotes_do_not_hide_a_trailing_group(self):
        inv14, fails = self.inv14_of([(self.SKILL, self.page(
            'argument-hint: ["a\\"]b"] [c]'))])
        self.assertEqual(len(inv14), 1, fails)
        self.assertIn("'[c]'", inv14[0])

    def test_165_unclosed_frontmatter_is_not_scanned(self):
        inv14, fails = self.inv14_of([(self.SKILL, "---\nargument-hint: [a] [b]\n# no end\n")])
        self.assertEqual(inv14, [], fails)


class BootSetCeiling(RepoCase):
    """INV15: the files an index loads at boot, per mode, stay under one ceiling."""

    TABLE = "| file | contents | load |\n|---|---|---|\n%s"
    SCOPE = "2-2/subj/_claude/"

    def inv15_of(self, rows, files):
        extra = [(self.SCOPE + "MEMORY.md", self.TABLE % rows)]
        extra += [(self.SCOPE + rel, "x" * size) for rel, size in files]
        return self.tagged(self.make_repo(extra=extra), "[INV15]", kind="fails")

    def test_a_mode_set_over_the_ceiling_fails_naming_mode_and_largest_file(self):
        inv15, fails = self.inv15_of("| `topics/big.md` | x | mode:study |\n",
                                     [("topics/big.md", self.mod.BOOT_CEILING + 1)])
        self.assertEqual(len(inv15), 1, fails)
        self.assertIn("mode:study", inv15[0])
        self.assertIn("big.md", inv15[0])

    def test_on_demand_rows_are_not_part_of_a_boot_set(self):
        inv15, fails = self.inv15_of("| `topics/big.md` | x | on demand (lookup) |\n",
                                     [("topics/big.md", self.mod.BOOT_CEILING + 1)])
        self.assertEqual(inv15, [], fails)

    def test_always_rows_count_in_every_mode_and_modes_are_separate(self):
        half = self.mod.BOOT_CEILING // 2 + 1
        rows = ("| `MAP.md` | x | **always** (boot) |\n"
                "| `topics/a.md` | x | mode:study |\n"
                "| `topics/b.md` | x | mode:M |\n")
        inv15, fails = self.inv15_of(rows, [("MAP.md", half), ("topics/a.md", half),
                                            ("topics/b.md", 10)])
        self.assertEqual(len(inv15), 1, fails)
        self.assertIn("mode:study", inv15[0])

    def test_an_index_without_mode_rows_is_measured_by_its_always_rows(self):
        inv15, fails = self.inv15_of("| `topics/big.md` | x | always |\n",
                                     [("topics/big.md", self.mod.BOOT_CEILING + 1)])
        self.assertEqual(len(inv15), 1, fails)
        self.assertIn("always rows", inv15[0])

    def test_an_archived_index_and_a_missing_route_are_left_alone(self):
        big = "x" * (self.mod.BOOT_CEILING + 1)
        repo = self.make_repo(extra=[
            ("archive/2-1/subj/_claude/MEMORY.md",
             self.TABLE % "| `topics/big.md` | x | always |\n"),
            ("archive/2-1/subj/_claude/topics/big.md", big),
            (self.SCOPE + "MEMORY.md", self.TABLE % "| `topics/gone.md` | x | mode:study |\n")])
        inv15, fails = self.tagged(repo, "[INV15]", kind="fails")
        self.assertEqual(inv15, [], fails)


class UnitFilesRouted(RepoCase):
    """INV16: a unit file is reachable from the boot set, and a named one exists."""

    TABLE = "| file | contents | load |\n|---|---|---|\n%s"
    SCOPE = "2-2/subj/_claude/"
    ROWS = ("| `topics/model.md` | x | mode:study |\n"
            "| `topics/units/` | x | on demand (the unit the session works in) |\n"
            "| `topics/log.md` | x | on demand (lookup) |\n")

    def inv16_of(self, model, log="", units=("bending.md",), scope=None):
        scope = scope or self.SCOPE
        extra = [(scope + "MEMORY.md", self.TABLE % self.ROWS),
                 (scope + "topics/model.md", model), (scope + "topics/log.md", log)]
        extra += [(scope + "topics/units/" + name, "# unit\n") for name in units]
        return self.tagged(self.make_repo(extra=extra), "[INV16]", kind="fails")

    def test_a_unit_file_named_in_a_boot_file_passes_in_both_path_forms(self):
        model = "| bending | `topics/units/bending.md` | a |\n| torsion | units/torsion.md | b |\n"
        inv16, fails = self.inv16_of(model, units=("bending.md", "torsion.md"))
        self.assertEqual(inv16, [], fails)

    def test_a_unit_file_no_boot_file_names_fails_naming_it(self):
        inv16, fails = self.inv16_of("no table\n")
        self.assertEqual(len(inv16), 1, fails)
        self.assertIn("topics/units/bending.md is named in no boot-loaded file", inv16[0])

    def test_a_name_in_an_on_demand_file_does_not_route_a_unit_file(self):
        inv16, fails = self.inv16_of("no table\n", log="see `topics/units/bending.md`\n")
        self.assertEqual(len(inv16), 1, fails)

    def test_a_named_unit_file_that_is_missing_fails(self):
        inv16, fails = self.inv16_of("| bending | `topics/units/bending.md` |\n", units=())
        self.assertEqual(len(inv16), 1, fails)
        self.assertIn("topics/units/bending.md, which does not exist", inv16[0])

    def test_a_placeholder_and_another_scopes_path_are_not_names(self):
        model = ("a unit-bound entry goes to `topics/units/<unit>.md`\n"
                 "see 2-2/other/_claude/topics/units/gone.md\n"
                 "| bending | `topics/units/bending.md` |\n")
        inv16, fails = self.inv16_of(model)
        self.assertEqual(inv16, [], fails)

    def test_an_archived_scope_is_left_alone(self):
        inv16, fails = self.inv16_of("no table\n", scope="archive/2-1/subj/_claude/")
        self.assertEqual(inv16, [], fails)


if __name__ == "__main__":
    unittest.main()
