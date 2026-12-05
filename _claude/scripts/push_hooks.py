"""Push hook: the repository checks before a push.

Wired in .claude/settings.json as PreToolUse with matcher "Bash"; any other hook event asks for
nothing. Backs _claude/guides/git_guide.md > Save and open the PR. Until 2026-10-11 the checks ran in
GitHub Actions (the `repository-checks` job); the user moved them to this computer.

Which commands: a simple command `git [global options] push ...` that is not a `--delete` / `-d`
or `--dry-run` / `-n` push, found by tokenizing the command line as check_worktree_remove.py does,
so quoted prose, comments and heredoc bodies never count. Its checkout is the payload cwd, moved
by an earlier `cd <dir>` in the same command line and by `git -C <dir>` (a Git Bash drive path such
as /c/... is read as C:/...). A path that needs shell expansion leaves the checkout unknown, and an
unknown checkout, or one without run_checks.py, is let through.

Before `git push`: runs that checkout's run_checks.py and BLOCKS the push (exit 2; stderr goes
back to Claude) with its report when a step fails. A runner that cannot start, times out or prints
no report lets the push through.

Fail-open: malformed input, a missing program, a timeout or an unexpected error lets the command
through. Messages are ASCII-only, like the other hooks.
"""
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile

# The tokenizer below (HEREDOC, VALUE_OPTIONS, PREFIXES, strip_heredocs and the lexer set-up in
# simple_commands) is the one in check_worktree_remove.py: change both together.
# Heredoc openers (<<EOF, <<-EOF, <<'EOF', << "EOF"); not here-strings (<<<)
HEREDOC = re.compile(r"(?<!<)<<-?(?!<)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
# git global options whose value is the next word
VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
# Words that can stand before the program name of a simple command
PREFIXES = {"sudo", "env", "command", "exec", "nohup", "time",
            "do", "then", "else", "elif", "if", "while", "until", "{", "!"}
GIT_BASH_DRIVE = re.compile(r"^/([A-Za-z])(?:/|$)")
CHECKS_TIMEOUT = 540


def run(args, cwd, timeout=60):
    """(exit code, stdout); a missing program or a timeout is a failure. Output goes to a
    temporary file, not a pipe, so that on Windows a timed-out run does not wait for pipes a
    helper of the command still holds (as in session_start_sync.py)."""
    try:
        with tempfile.TemporaryFile() as out:
            done = subprocess.run(args, cwd=cwd, stdout=out, stderr=subprocess.DEVNULL,
                                  stdin=subprocess.DEVNULL, timeout=timeout)
            out.seek(0)
            return done.returncode, out.read().decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError, ValueError):
        return 1, ""


def strip_heredocs(command):
    """Drop heredoc bodies: text handed to a program, never run as commands."""
    kept, pending = [], []
    for line in command.split("\n"):
        if pending:
            if line.strip() == pending[0]:
                pending.pop(0)
            continue
        kept.append(line)
        pending.extend(m.group(2) for m in HEREDOC.finditer(line))
    return "\n".join(kept)


def simple_commands(command):
    """The command line's simple commands as word lists, or None when it cannot be tokenized."""
    lexer = shlex.shlex(strip_heredocs(command), posix=False, punctuation_chars=";&|()\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    found, words = [], []
    try:
        for token in list(lexer) + ["\n"]:
            if token and not token.strip(";&|()\n"):
                if words:
                    found.append(words)
                words = []
            else:
                words.append(token)
    except ValueError:
        return None
    return found


def unquote(word):
    if len(word) >= 2 and word[0] == word[-1] and word[0] in "\"'":
        return word[1:-1]
    return word


def native(path):
    """A Git Bash drive path (/c/...) as C:/... on Windows; any other path unchanged."""
    if os.name != "nt":
        return path
    return GIT_BASH_DRIVE.sub(lambda m: m.group(1).upper() + ":/", path, count=1)


def program(words):
    """Index of the program word of a simple command, or None."""
    i = 0
    while i < len(words) and (words[i] in PREFIXES
                              or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[i])):
        i += 1
    return i if i < len(words) else None


def name_of(word):
    base = unquote(word).replace("\\", "/").rsplit("/", 1)[-1].lower()
    return re.sub(r"\.exe$", "", base)


def kind_of(words, i):
    """('push' | None, [the -C directories]) for the simple command at word i."""
    if name_of(words[i]) != "git":
        return None, []
    rest = [unquote(w) for w in words[i + 1:]]
    dirs, j = [], 0
    while j < len(rest) and rest[j].startswith("-"):
        if rest[j] in VALUE_OPTIONS:
            if rest[j] == "-C" and j + 1 < len(rest):
                dirs.append(rest[j + 1])
            j += 2
        else:
            j += 1
    if rest[j:j + 1] != ["push"] or any(w in ("--delete", "-d", "--dry-run", "-n")
                                          for w in rest[j + 1:]):
        return None, []
    return "push", dirs


def target(command, cwd):
    """(kind, checkout) of the command's first push; checkout None = unknown."""
    commands = simple_commands(command)
    if commands is None:
        return None, None
    base = os.path.normpath(cwd)
    for words in commands:
        i = program(words)
        if i is None:
            continue
        if name_of(words[i]) == "cd":
            where = native(unquote(words[i + 1])) if i + 1 < len(words) else "~"
            if base is None or "$" in where or "%" in where or where == "-":
                base = None
            else:
                base = os.path.normpath(os.path.join(base, os.path.expanduser(where)))
            continue
        kind, dirs = kind_of(words, i)
        if not kind:
            continue
        checkout = base
        for d in dirs:
            d = native(d)
            if checkout is None or "$" in d or "%" in d:
                return kind, None
            checkout = os.path.normpath(os.path.join(checkout, os.path.expanduser(d)))
        return kind, checkout
    return None, None


def ascii_only(text):
    return text.encode("ascii", "backslashreplace").decode("ascii")


def checks_before_push(checkout):
    """Exit code for the hook: 2 with the report when run_checks.py fails."""
    script = os.path.join(checkout, "_claude", "scripts", "run_checks.py")
    if not os.path.isfile(script):
        return 0
    code, out = run([sys.executable, "-B", script], checkout, timeout=CHECKS_TIMEOUT)
    if code != 1 or not out.strip():  # a runner that never reported (timeout, no start) passes
        return 0
    sys.stderr.write(ascii_only(
        "[pre-push] Blocked by _claude/guides/git_guide.md: the repository checks failed in {}. "
        "Fix what they report, commit, then push again.\n{}\n".format(checkout, out.rstrip())))
    return 2


def main():
    try:
        payload = json.load(sys.stdin)
        command = (payload.get("tool_input") or {}).get("command")
        cwd = payload.get("cwd")
        if not isinstance(command, str) or not isinstance(cwd, str):
            return 0
        if payload.get("hook_event_name") != "PreToolUse":
            return 0
        kind, checkout = target(command, cwd)
        if kind != "push" or not checkout or not os.path.isdir(checkout):
            return 0
        return checks_before_push(checkout)
    except Exception:
        return 0  # fail-open: never block on our own failure


if __name__ == "__main__":
    sys.exit(main())
