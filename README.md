# claude-study-workspace

A complete, working example of [Claude Code](https://claude.com/claude-code) used as a long-term
**study workspace** instead of a codebase: the rulebook, the memory model, the checks and the
skills one undergraduate runs every day, published as a one-time snapshot. The point of the
workspace, in its owner's words, is learning for understanding.

## What this is

- It was built by a mechanical engineering undergraduate who does not read or write code. Every
  rule, script and check here was written by AI agents, mainly Claude Code, under the owner's
  direction, and has been in daily use since May 2026 across three terms and eleven courses.
- It is the **system only**. The study records it manages (lecture notes, drill sheets, exam
  material, the per-subject memory) are not included.
- It is a **snapshot of 2026-12-05 and is not maintained here**. It will not receive updates.
  Fork it and change it; seeing how others reshape it is the reason it is public.

## The problem it works on

Most public Claude Code setups are written by developers, for code. Study is a different load:

- **State accumulates for months.** What a subject's sessions have learned about the material and
  about the learner has to survive across hundreds of sessions, and a session must be able to
  start by reading what it needs and no more. The memory model (index + topic files, a boot set
  with a size alarm, a record layout decided per subject) exists for that.
- **The owner cannot review code.** So the workflow cannot rest on human review. It rests on
  written rules, on hooks that block a wrong step before it happens, and on structural checks
  that run before every push.
- **Rules rot.** A rule that no check or no reader ever meets again is dead weight in every
  session's context. The rulebook says where each rule lives, who may change it, and how a
  retired rule is swept out.

## How a session runs

1. **Boot** (`CLAUDE.md` > Rule 0): verify what was asked, detect the mode, load that mode's
   guide, read the scope's memory index and the topic files its load column routes to this kind
   of work.
2. **Work**: a study session (`_claude/guides/study_session_guide.md`), a skill, or workspace
   upkeep (Management mode).
3. **Close**: write back what a later session needs, to the home the memory model names
   (`_claude/STRUCTURE.md` > Memory Model).
4. **Ship**: one task is one branch in its own Git worktree; the agent opens the pull request and
   merges it itself once the pre-push checks pass (`_claude/guides/git_guide.md`).

## What is in the box

| Path | What it holds |
|---|---|
| `CLAUDE.md` | The rulebook: boot order, mode routing, and who owns what (the code, the working rules and the records are Claude's; study decisions are the user's). |
| `AGENTS.md` | Routes other agent harnesses to the same rulebook. |
| `_claude/STRUCTURE.md` | Where everything lives: file storage and naming, the subject folder layout, the memory model and its invariants, the term lifecycle, recipes for extending the system. |
| `_claude/guides/` | Guides loaded by reference before an operation: Git workflow, shell use on Windows, delegation to subagents, study sessions, PDFs, browser use, side tasks. |
| `.claude/skills/` | `drill` (problem-sheet PDFs) and `examanalysis` (how an exam was set, from recall or from the paper). |
| `_claude/scripts/` | The hooks and checks behind the rules (`check_structure.py` holds the structural invariants; `run_checks.py` runs everything before a push) and their tests. |
| `.claude/settings.json` | The wiring: which hook runs when, and which built-in tools are switched off to keep the fixed context small. |
| `_claude/TERM.md`, `_claude/MAP.md`, `_claude/management/` | Templates: the term's subjects, the workspace map, and the management scope's memory (including a slot for the user's own values and aims). |

## Using it

It was developed on Windows 11 with PowerShell and Git Bash; paths and shell guidance assume that.

- Needed: Claude Code, Git, the GitHub CLI (`gh`), Python 3.
- For `/drill`: a TeX distribution with `xelatex` and `dvipdfmx` (MiKTeX was used), and the Source
  Han Serif KR font placed in `_claude/fonts/` (not redistributed here; the folder is git-ignored).
- For the PDF guide: `pypdf` and `pdftoppm`.

To start:

1. Fork, and fill in `_claude/TERM.md`. A term name is one digit, a dash and one letter or digit
   (`1-1`, `2-S`); the checks read it from that file and block a push without it.
2. The shipped `.gitignore` covers year-2 term folders (`2-*`). For another year, copy those
   lines as `_claude/STRUCTURE.md` > Term Lifecycle > Term-start checklist, step 4, says.
3. Follow the Term-start checklist to create the first subject.

Rules are written in English; the trigger phrases and some examples are Korean, the owner's
language. A few guides record the owner's own setup (the browser guide, the capture watcher in
the study-session guide): adapt them or leave them unused.

## Rough edges

This is a snapshot of a living workspace, not a product. A review before publication found
places where documents lag behind each other, for example the drill format reference still
describing solution pages that the current template no longer uses. They are left as they were.

## What was removed for publication

Study records, course planning and grades, the management scope's records, personal notes, an
institution-specific LMS skill and its automation, the lecture-recording transcription skill,
tools for the owner's own machine, and fonts.
Names of people and of the institution are gone, and machine-specific values became placeholders
(`<repo root>`, `<owner>/<repo>`, `<lms-host>`, `<task dir>`). Where a rule points at something that
was removed, it says "(not included in this public copy)". Subject folder names
(`solidmech1`, `fluids1`, …) were kept as examples.

## Provenance

The rules, scripts and tests were written by AI agents (Claude Code on several Claude models)
directed by the owner, who reviewed behaviour and never code. The copy was prepared for
publication by Claude agents and then checked by separate review agents and by the repository's
own checks. This README was written by Claude.

## License

MIT. See `LICENSE`.
