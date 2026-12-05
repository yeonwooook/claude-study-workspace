"""Run the repository checks on this computer.

    python _claude/scripts/run_checks.py [--root <dir>]

The steps the GitHub Actions job `repository-checks` ran until 2026-10-11, in the same order:
the structure check (check_structure.py), the syntax check (check_syntax.py), the Python
regression tests, the JavaScript regression tests (`node --test` on every tests/test_*.js) and the
whitespace check of every change since the branch left origin/master,
committed or not (`git diff --check <merge base>`, so a commit made in the same command line as
the push is covered; a file not yet added to git is covered from the next push on). Steps the job
never ran come just before the whitespace check: for each mod folder (a folder under
.claude/skills/ that holds .claude-plugin/plugin.json), that mod's `claude plugin validate` and
`claude plugin test`, named with the folder (`mod tests (<folder>)`). No step reads another's
output, so they all run at the same time and the report lists them in this order. Every step runs
even after another fails, so one report names every failure.

Prints one line per step -- ok, FAIL or skipped, with its time -- the structure check's WARN
lines, the tail of
each failed step's output, and a closing count. A step whose program is missing (no node) or that has nothing to compare against (no origin/master) is skipped and does not
fail the run.

Exit 0 when no step failed, 1 when one did, 2 when <root> is not a checkout of this repository.
push_hooks.py runs it before every `git push`; it is also run by hand.
"""
import glob
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

TAG = "[checks]"
TAIL = 25
STEP_TIMEOUT = 300


def mods(root):
    """The mod folders, repository-relative: each folder under .claude/skills/ that holds
    .claude-plugin/plugin.json."""
    base = os.path.join(root, ".claude", "skills")
    names = sorted(os.listdir(base)) if os.path.isdir(base) else []
    return [".claude/skills/" + name for name in names
            if os.path.isfile(os.path.join(base, name, ".claude-plugin", "plugin.json"))]


def steps(root):
    """(name, command) for each step, in order."""
    py = sys.executable
    tests = os.path.join(root, "_claude", "scripts", "tests")
    js = sorted(os.path.relpath(p, root).replace("\\", "/")
                for p in glob.glob(os.path.join(tests, "test_*.js")))
    found = [
        ("structure", [py, "-B", "_claude/scripts/check_structure.py"]),
        ("syntax", [py, "-B", "_claude/scripts/check_syntax.py"]),
        ("python tests", [py, "-B", "-m", "unittest", "discover", "-s", "_claude/scripts/tests",
                          "-p", "test_*.py"]),
    ]
    if js:
        found.append(("javascript tests", ["node", "--test"] + js))
    for mod in mods(root):
        name = mod.rsplit("/", 1)[1]
        found.append(("mod validate ({})".format(name), ["claude", "plugin", "validate", mod]))
        found.append(("mod tests ({})".format(name), ["claude", "plugin", "test", mod]))
    found.append(("whitespace", ["git", "diff", "--check"]))  # + the merge base, at run time
    return found


def run_step(name, command, root):
    """(status, seconds, output) with status 'ok', 'FAIL' or 'skipped: <why>'."""
    if name == "whitespace":
        probe = subprocess.run(["git", "merge-base", "origin/master", "HEAD"],
                               cwd=root, capture_output=True, text=True)
        if probe.returncode or not probe.stdout.strip():
            return "skipped: no origin/master to compare with", 0.0, ""
        command = command + [probe.stdout.strip()]
    start = time.monotonic()
    # Output goes to a temporary file, not a pipe: on Windows a timed-out run waits for its
    # pipes to close, and a process the step started may keep them open.
    with tempfile.TemporaryFile() as sink:
        try:
            done = subprocess.run(command, cwd=root, stdout=sink, stderr=subprocess.STDOUT,
                                  stdin=subprocess.DEVNULL, timeout=STEP_TIMEOUT)
        except FileNotFoundError:
            return "skipped: {} not found".format(command[0]), 0.0, ""
        except subprocess.TimeoutExpired:
            return "FAIL", time.monotonic() - start, "timed out after {} s".format(STEP_TIMEOUT)
        sink.seek(0)
        output = sink.read().decode("utf-8", "replace")
    return ("ok" if done.returncode == 0 else "FAIL"), time.monotonic() - start, output


def check(root):
    """The report lines and the number of failed steps."""
    found = steps(root)
    with ThreadPoolExecutor(max_workers=len(found)) as pool:
        results = list(pool.map(lambda step: run_step(*step, root), found))
    lines, counts = [], {"passed": 0, "failed": 0, "skipped": 0}
    for (name, _), (status, seconds, output) in zip(found, results):
        lines.append("{} {}: {} ({:.1f} s)".format(TAG, name, status, seconds))
        if name == "structure":
            lines += ["    " + l for l in output.splitlines() if l.startswith("WARN")]
        if status == "FAIL":
            counts["failed"] += 1
            lines += ["    " + l for l in output.rstrip().splitlines()[-TAIL:]]
        else:
            counts["skipped" if status.startswith("skipped") else "passed"] += 1
    lines.append("{} {}.".format(TAG, ", ".join("{} {}".format(n, k)
                                                for k, n in counts.items() if n)))
    return lines, counts["failed"]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = os.getcwd()
    if "--root" in argv and argv.index("--root") + 1 < len(argv):
        root = argv[argv.index("--root") + 1]
    root = os.path.abspath(root)
    if not os.path.isfile(os.path.join(root, "_claude", "scripts", "check_structure.py")):
        print("{} {} is not a checkout of this repository.".format(TAG, root))
        return 2
    lines, failed = check(root)
    print("\n".join(lines))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
