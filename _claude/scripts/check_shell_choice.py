"""PreToolUse hook: enforce _claude/guides/shell_guide.md on PowerShell tool calls.

Wired in .claude/settings.json (PreToolUse, matcher "PowerShell"). Reads the hook JSON
from stdin and BLOCKS (exit 2; stderr is fed back to Claude) when the command contains:

  1. a here-string opener (@' or @")     - PS 5.1 here-string parsing broke commits/builds
  2. git commit / git push               - git write operations go through the Bash tool
  3. an embedded newline (multi-line)    - multi-line shell work goes through the Bash tool

Single-line Windows-specific PowerShell (registry, scheduled tasks, CIM, Get-* queries,
read-only git) passes through untouched. Known over-block: read-only git commands whose
ARGUMENTS contain the word commit/push (e.g. `git log --grep=commit`) also match rule 2
-- accepted, the redirect to Bash is cheap and under-blocking a write would be worse.
Exit 0 = allow. Messages are ASCII-only so the hook itself can never hit the cp949
console encoding trap it exists to reduce.
"""
import json
import re
import sys


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0  # malformed input: never block on our own failure

    if data.get("tool_name") != "PowerShell":
        return 0

    cmd = (data.get("tool_input") or {}).get("command") or ""
    problems = []

    # Opener must sit at end-of-line (PS 5.1 requirement) and follow a
    # position where a here-string can start -- a bare @' inside a quoted
    # string (e.g. --author='foo@') is not an opener.
    if re.search(r"(?:^|[\s=(,])@['\"]\s*$", cmd, re.MULTILINE):
        problems.append(
            "here-string opener (@' / @\") detected - here-strings are banned "
            "(PS 5.1 parsing repeatedly broke commits and builds); use the Bash tool"
        )
    if re.search(r"\bgit\b[^\r\n]*\b(commit|push)\b", cmd):
        problems.append(
            "git commit/push via PowerShell - run git write operations through the Bash tool"
        )
    if "\n" in cmd.strip():
        problems.append(
            "multi-line PowerShell command - multi-line shell work goes through the "
            "Bash tool; PowerShell is reserved for Windows-specific one-liners"
        )

    if problems:
        sys.stderr.write(
            "[shell-choice] Blocked by _claude/guides/shell_guide.md:\n"
            + "".join("  - " + p + "\n" for p in problems)
            + "Re-issue this work via the Bash tool (or a single-line PowerShell command "
            "if it is genuinely Windows-specific).\n"
        )
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
