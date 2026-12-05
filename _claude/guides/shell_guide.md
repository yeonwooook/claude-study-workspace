# Shell and Git command conventions

> All modes and skills: read before running a PowerShell command, a Python command,
> `git commit`/`git push`, or a multi-line or heavily quoted shell command.
> Repository edits and Git mutations also follow `_claude/guides/git_guide.md`.

- Run git commits and any multi-line or heavily-quoted shell work through the **Bash tool**, not PowerShell. PowerShell is for Windows-specific operations (registry, scheduled tasks, CIM queries).
- **No PowerShell here-strings** (`@'...'@`) — PS 5.1 parsing breaks them. Multi-line commit messages use multiple `-m` flags.
- In PowerShell, avoid `$var:`-shaped tokens (parsed as drive references, e.g. `$i:`) and complex one-liners that trip the sandbox regex guard — keep commands simple and single-purpose.
- **`python -I` takes `-X utf8`.** Isolated mode (`-I`, used when a script reads downloaded or extracted files) ignores the `PYTHONUTF8` and `PYTHONIOENCODING` values that `.claude/settings.json` sets: printing and `open()` fall back to cp949, and Korean or math glyphs come out as replacement characters or raise `UnicodeEncodeError`. Write `python -I -X utf8 ...`. An environment-variable prefix on the command changes nothing, because `-I` ignores that too.
- **A failed heredoc is replaced, not re-quoted.** When a Bash call that carries a heredoc fails with `unexpected EOF while looking for matching`, write the content with the Write tool (a script goes to the session scratchpad) and run or append that file.

**Enforcement**: PreToolUse hook `check_shell_choice.py` blocks PowerShell here-strings, `git commit`/`git push`, and multi-line commands with a redirect-to-Bash message; single-line Windows-specific PowerShell passes. No hook backs the Python and heredoc lines; the counts behind them → `_claude/management/topics/tooling.md` > Shell observations.
