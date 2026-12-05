# Offline regression tests for the live tools

Run from the repository root:

```bash
python -m unittest discover -s _claude/scripts/tests -p "test_*.py" -v
python _claude/scripts/check_syntax.py
```

`python _claude/scripts/run_checks.py` runs exactly these, with the structure and whitespace
checks and each mod's own suite (`claude plugin validate` and `claude plugin test` on every
folder under `.claude/skills/` that holds `.claude-plugin/plugin.json`, its tests in that
folder's `tests/`), and the PreToolUse hook
`push_hooks.py` runs it before every `git push` -- the Python runner, and `node --test` for any
`tests/test_*.js`, each as their own step. Dependencies: the Python standard
library, and Node (any current LTS) once a JavaScript test exists -- nothing to install.

Every suite is offline: external programs and git remotes are stubbed or
faked. A test never logs in or builds a real PDF.

Each test file loads its script by path (the scripts are not packages) and names the regression
it pins:

| file | script(s) | pins |
|---|---|---|
| `test_reorder_drill.py` | `reorder_drill.py` | duplicate source labels refused before the file is touched |
| `test_memory_sync.py` | `check_memory_sync.py` | per-scope write-back; the command's repository; primer sources are artifacts (2026-10-16) |
| `test_worktree_remove.py` | `check_worktree_remove.py` + hook wiring | task cleanups that left emptied worktree folders (2026-09-21/22) |
| `test_session_start_sync.py` | `session_start_sync.py` + hook wiring | merged task worktrees left behind (2026-10-11); a manual run waiting on an open stdin (2026-10-14); a worktree the app parked on a squash-merged head (2026-11-14) |
| `test_run_checks.py` | `run_checks.py` | the checks moved off GitHub Actions (2026-10-11) |
| `test_push_hooks.py` | `push_hooks.py` + hook wiring | the checks moved off GitHub Actions (2026-10-11) |
| `test_check_structure.py` | `check_structure.py` (including current LMS destinations) | incomplete runs never reported as passes; shared sources of the current term and of `archive`; current LMS destinations outside `ref/`; harness frontmatter; every build-output folder, `examsets/` against `_claude/drills/` (2026-10-16) |
| `test_check_syntax.py` | `check_syntax.py` | every tracked .py outside `archive/` (2026-10-16) |
| `test_build_pdf.py` | `build_pdf.py` | explicit inputs; timeouts, pass checks and a safe publish |

A failing test fails the pre-push check and blocks the push (unittest and `node --test` both
exit nonzero). Keep new tests offline and stub every external call; a test that needs a real
service belongs in a local procedure, not here.
