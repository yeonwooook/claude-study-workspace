"""PreToolUse hook: a worktree removal must not start inside the worktree it deletes.

Wired in .claude/settings.json (PreToolUse, matcher "Bash|PowerShell"). Backs
_claude/guides/git_guide.md > After the merge: a worktree removed by hand is removed from
outside it. Merged task worktrees are removed by session_start_sync.py, which runs the
removal from the primary checkout.

Windows cannot delete a folder that a native process uses as its working
directory. Claude Code starts each shell command in the session's working
directory (the payload `cwd`), and the process it starts keeps that folder until
the command ends: the native Git Bash launcher (Git/bin/bash.exe, which runs the
MSYS bash) for the Bash tool, powershell.exe for the PowerShell tool. A removal
started inside the worktree therefore deletes the files and the registration,
then fails on the folder itself with `Permission denied` and leaves it empty.
A `cd <primary>` or `git -C <primary>` earlier in the same command does not help:
it moves only the inner bash or git, and Set-Location never changes the
PowerShell process directory. `git -C <worktree> worktree remove` fails the same
way from anywhere, because git itself then runs inside the folder.

A session that started inside a worktree (one the desktop app made for it) never
gets out: Claude Code moves the shell back to the starting folder after any `cd`
out of it, so the separate `cd` the message advises cannot work there. Such a
worktree is left to the app, which takes the folder back when the session is
archived or deleted, by the user or by the app's auto-archive once the
session's PR has merged (observed 2026-10-01; desktop app 2.16120).

Origin: three task cleanups (2026-09-21/22) each left
an empty, unregistered folder under .claude/worktrees/. Every case above was
reproduced on 2026-09-23 in a scratch repository (Git 2.54, Windows 11).

BLOCKS (exit 2; stderr is fed back to Claude) when a simple command runs
`git [global options] worktree remove ...` and either the payload cwd or one of
that command's `-C` directories lies inside `.claude/worktrees/<name>/`. Removing
some other worktree from inside a worktree is blocked too: one extra `cd` is
cheaper than resolving every target. A `-C` directory that needs shell expansion
("$WT") is not resolved. Prose that only mentions the command passes: quoted
strings, comments, heredoc bodies, grep patterns. Command text the tokenizer
cannot parse is scanned instead and judged by the cwd alone.

Fail-open: malformed input or an unexpected error allows the command. Messages
are ASCII-only, like check_shell_choice.py.
"""
import json
import re
import shlex
import sys

# A path inside a task worktree: <primary checkout>/.claude/worktrees/<name>[/...]
IN_WORKTREE = re.compile(r"^(?:(.*?)/)?\.claude/worktrees/([^/]+)(?:/|$)", re.IGNORECASE)
# Heredoc openers (<<EOF, <<-EOF, <<'EOF', << "EOF"); not here-strings (<<<)
HEREDOC = re.compile(r"(?<!<)<<-?(?!<)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
# git global options whose value is the next word (`git -C <dir> worktree ...`)
VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
# Words that can stand before the program name of a simple command
PREFIXES = {"sudo", "env", "command", "exec", "nohup", "time",
            "do", "then", "else", "elif", "if", "while", "until", "{", "!"}
# Fallback for command text the tokenizer cannot parse
SCAN = re.compile(r"\bgit(?:\.exe)?\b[^\n;&|]*?\bworktree\s+remove\b", re.IGNORECASE)


def slashes(path):
    return path.replace("\\", "/")


def ascii_only(text):
    return text.encode("ascii", "backslashreplace").decode("ascii")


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


def removal_dirs(words):
    """The `-C` directories of a simple command `git [options] worktree remove ...`,
    or None when `words` is some other command."""
    i = 0
    while i < len(words) and (words[i] in PREFIXES
                              or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[i])):
        i += 1
    if i == len(words):
        return None
    name = words[i].strip("\"'").replace("\\", "/").rsplit("/", 1)[-1].lower()
    if re.sub(r"\.exe$", "", name) != "git":
        return None
    rest = [w.strip("\"'") for w in words[i + 1:]]
    dirs, j = [], 0
    while j < len(rest) and rest[j].startswith("-"):
        if rest[j] in VALUE_OPTIONS:
            if rest[j] == "-C" and j + 1 < len(rest):
                dirs.append(rest[j + 1])
            j += 2
        else:
            j += 1
    return dirs if rest[j:j + 2] == ["worktree", "remove"] else None


def removals(command):
    """([the -C directories of each removal], scanned).

    Tokenized with shlex, so quoted prose stays one word and is never
    a command. Comments are not stripped by the lexer (it would swallow the newline
    and merge the next line into the comment's command); a comment is simply never
    in command position. `scanned` marks the regex fallback for text shlex cannot
    parse."""
    text = strip_heredocs(command)
    lexer = shlex.shlex(text, posix=False, punctuation_chars=";&|()\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    found, words = [], []
    try:
        for token in list(lexer) + ["\n"]:
            if token and not token.strip(";&|()\n"):
                dirs = removal_dirs(words)
                if dirs is not None:
                    found.append(dirs)
                words = []
            else:
                words.append(token)
    except ValueError:
        # posix=False has no escape character: an unterminated or escaped quote ends here.
        return ([[]] if SCAN.search(text) else []), True
    return found, False


def main():
    try:
        payload = json.load(sys.stdin)
        command = (payload.get("tool_input") or {}).get("command")
        if not isinstance(command, str):
            return 0
        found, scanned = removals(command)
        if not found:
            return 0
        cwd = payload.get("cwd")
        inside = IN_WORKTREE.match(slashes(cwd)) if isinstance(cwd, str) else None
        into = [d for dirs in found for d in dirs if IN_WORKTREE.match(slashes(d))]
        if not inside and not into:
            return 0
        lines = ["[worktree-remove] Blocked by _claude/guides/git_guide.md "
                 "(merged task worktrees are removed by _claude/scripts/session_start_sync.py)."]
        if inside:
            primary = inside.group(1) or "<primary checkout>"
            lines.append(
                "  This command would start inside the worktree {}/.claude/worktrees/{}. The "
                "process that starts a command keeps that folder until the command ends, so on "
                "Windows the removal deletes the files and the registration and then fails on "
                "the folder itself; a `cd` or `git -C` earlier in the same command does not "
                "help. A session started in the primary checkout first runs `cd \"{}\"` as a "
                "command of its own, then re-runs the removal. A session that started inside a "
                "worktree cannot: Claude Code moves its shell back after any `cd` out of its "
                "starting folder. It leaves a worktree the desktop app made to the app and any "
                "other removal to a session started in the primary checkout.".format(
                    inside.group(1) or "", inside.group(2), primary))
        for d in into:
            lines.append(
                "  `git -C {}` runs git itself inside a worktree, and on Windows git cannot "
                "delete the folder it runs in. Drop that -C and run `git worktree remove <path>` "
                "from the primary checkout.".format(d))
        if scanned:
            lines.append("  (The command could not be tokenized; a text scan matched it.)")
        sys.stderr.write(ascii_only("\n".join(lines) + "\n"))
        return 2
    except Exception:
        return 0  # fail-open: never block on our own failure


if __name__ == "__main__":
    sys.exit(main())
