# Git workflow

> Loaded by reference (`CLAUDE.md` > Sub-guides): read before the first repository change of a
> task, and before a commit, push, PR, merge or worktree removal. The shell conventions for the
> commands themselves are in `_claude/guides/shell_guide.md`.

**One task, one branch, one worktree, one PR.** Sessions start in the primary checkout (`<repo root>`, GitHub repo `<owner>/<repo>`), which stays on `master`; the desktop app's worktree option is not used. A session that the app did start inside its own worktree uses that checkout as its task worktree and leaves it to the app.

## Start a task

Before its first repository change, from the primary checkout: `git fetch origin`, then `git worktree add --no-track -b <task-branch> .claude/worktrees/<task> origin/master`, both named after the task. Every edit, build and commit happens inside that worktree. Gitignored inputs (textbooks, slides, recordings, course PDFs) exist only in the primary checkout: read them there by full path. Build outputs are built in the worktree and committed with their source.

## Save and open the PR

Review the diff, stage explicit owned paths, commit with an English message, `git push -u origin <task-branch>`, and open a PR to `master` with `.github/pull_request_template.md`. Nothing runs in GitHub Actions: the hook `_claude/scripts/push_hooks.py` runs the repository checks (`_claude/scripts/run_checks.py`) before every push and blocks a failing one. One writer owns a worktree at a time.

## Merging

**Every PR merges itself.** The agent that opened a PR merges it once the pre-push checks pass, without asking the user: `gh pr merge <n> --squash --delete-branch --repo <owner>/<repo>`. This holds for workspace upkeep, study material and a study session's write-back alike (the user's instruction, 2026-12-05: no merge question). The reply then says in plain words what the merge changed. A merge GitHub refuses (a conflict with `master`, an open review thread) is resolved by that agent and reaches the user only when resolving it needs a study decision. An open PR whose session has ended is merged by the session that takes its task up.

## After the merge

The cleanup is automatic: at every session start the hook `_claude/scripts/session_start_sync.py` fast-forwards the primary checkout to `origin/master`, removes merged task worktrees with their branches and lists the open ones; run it directly to sync sooner. A worktree removed by hand is removed from outside it: on Windows a removal started inside the worktree it deletes leaves an emptied folder, and `_claude/scripts/check_worktree_remove.py` blocks it. The one step by hand is filing moved or downloaded gitignored material into the primary checkout (`_claude/STRUCTURE.md` > Material filing).

## Shared instruction changes

Shared instruction changes merge before dependent work starts; existing dependent tasks incorporate and re-read the merged rules.
