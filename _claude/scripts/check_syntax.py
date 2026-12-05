#!/usr/bin/env python3
"""Syntax check for the live tools: ast-parse every tracked .py outside archive/ and
`node --check` every tracked .js. No bytecode is written, nothing is executed.

Usage: python _claude/scripts/check_syntax.py        (exit 1 on any failure)
Archived code is frozen legacy and is not parsed: a .py is skipped when `archive` is a
component of its path, the rule check_structure.is_archived applies, so the root archive/
and a nested one are skipped alike. Every other tracked .py is parsed wherever it lives;
an allowlist of live folders left the courseplan scripts and the subjects' _claude/tools/
helpers unchecked.
"""
import ast
import shutil
import subprocess
import sys


def tracked(pattern):
    r = subprocess.run(["git", "ls-files", "-z", "--", pattern], capture_output=True, text=True)
    return [p for p in r.stdout.split("\0") if p]


def is_archived(path):
    """True if `archive` is a path component of `path` (check_structure.is_archived)."""
    return "archive" in path.replace("\\", "/").split("/")


def main():
    fails = []
    py = [p for p in tracked("*.py") if not is_archived(p)]
    for path in py:
        try:
            with open(path, encoding="utf-8") as fh:
                ast.parse(fh.read(), path)
        except (SyntaxError, UnicodeDecodeError, OSError) as exc:
            fails.append(f"{path}: {exc}")
    js = tracked("*.js")
    node = shutil.which("node")
    if js and node is None:
        fails.append("node is not on PATH -- the JavaScript syntax check cannot run")
    elif js:
        for path in js:
            r = subprocess.run([node, "--check", path], capture_output=True, text=True)
            if r.returncode != 0:
                said = (r.stderr or r.stdout).strip().splitlines()
                fails.append(f"{path}: {said[-1] if said else 'node --check failed'}")
    for f in fails:
        print("FAIL " + f)
    print(f"check_syntax: {len(py)} .py parsed, {len(js)} .js checked, {len(fails)} failure(s).")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
