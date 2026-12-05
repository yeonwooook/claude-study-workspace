# Study Workspace Rules

Primary checkout: `<repo root>` — GitHub repo `<owner>/<repo>`, one human owner with multiple model sessions. Task edits use separate Git worktrees (`_claude/guides/git_guide.md`).

**Term state** — current term, class start date, subjects (folder · course · professor · textbook), archived terms — lives in **`_claude/TERM.md`**. Read it at Rule 0 step 0 whenever a trigger needs a subject or a term. Per-subject state lives in each subject's scope memory, routed by its `_claude/MEMORY.md`.

**The user's values and aim** live in `_claude/management/topics/values.md`, in the user's own words (a template in this public copy). Every session works for that person. Read the file when the work touches direction (career, what to study and why, a large choice, motivation); it is not a source of advice the user did not ask for.

Workspace files are written in English unless a skill or a subject's memory says otherwise.

---

## Rule 0: Read before any work

For action requests, follow the applicable steps below in order.

0. **Verify the trigger** identifies scope (subject when needed), mode, and target. Ask one clarifying question for required information that context and the routing rules cannot resolve.
   - For a study trigger or a numeric-only target that names no subject, ask which subject. If `_claude/TERM.md` shows exactly one current subject, use it and say so in one clause of the first reply.
   - For an action request without a mode keyword, use Mode Detection when it identifies the work; otherwise ask which mode. A bare study trigger uses the default Study session.
1. **Detect mode** using the Mode Detection table.
2. **Load guide** by reading the mode’s full guide.
3. **Read scope memory**: `<term>/<subject>/_claude/MEMORY.md` for subject work, or the M scope index named by the guide, then every topic whose authoritative `load` column matches the current mode/work.
4. *(unused; step numbers are stable cross-reference ids.)*
5. **Check for conflicts**: name any conflict with an override or operative rule; what the user asks for in the session at hand is not a conflict with a study protocol (**Ownership** > Study decisions).

---

## Mode Detection

| Mode | Trigger | Guide to load |
|---|---|---|
| M. Management | CLAUDE.md edit, folder restructure, guide maintenance, cross-subject coordination, term-start/end setup (checklists: `_claude/STRUCTURE.md` > Term Lifecycle), hooks/scripts/automation infra, repository/tooling investigations and GitHub issue work, questions about workspace rules | `_claude/management/MEMORY.md` |
| **(default) Study session** | bare study trigger with no mode keyword — "공부 시작하자", "오늘의 공부", morning study openers, continuation of a pre-registered session plan; **an exam-prep trigger naming a subject** — "시험대비", "시험준비", "기말", "기말고사", "exam prep" + subject | The session boot of the subject the trigger names (a trigger that names none: Rule 0 step 0): subject memory (step 3) + the subject's `topics/study-system.md` where one exists (a subject without one boots memory only), then `_claude/guides/study_session_guide.md` (what the boot starts, what the close cleans up, the skills used inside a session) |
| (fallback) | action request not resolved by the rows above | Ask user which mode. |

**Per-mode source priority** (which source outranks which when they disagree) lives in each mode's guide or skill, not here. Skill references load with their skill.

**Sub-guides (loaded by reference, not mode-triggered)**: the table below names what to read before an operation, in every mode and skill. It is not an always-load list; instructions already read are reused while unchanged.

| Before | Read |
|---|---|
| A PowerShell command, a Python command, `git commit`/`git push`, or a multi-line or heavily quoted shell command | `_claude/guides/shell_guide.md` |
| The first repository change of a task; a commit, push, PR or merge; removing a worktree | `_claude/guides/git_guide.md` |
| An `Agent` call | `_claude/guides/delegation_guide.md` |
| A non-study side task (a form, a script, an external document) | `_claude/guides/sidetask_guide.md` |
| Creating, naming, moving or publishing files; folder/term changes | `_claude/STRUCTURE.md` > File Storage, File Naming, Top-Level and the applicable layout/lifecycle section |
| Writing back memory; closing a task with artifact, rule or scope-state changes | `_claude/STRUCTURE.md` > Memory Model (every scope) |
| PDF text extraction or rendering | `_claude/guides/pdf_guide.md` |
| Using Claude in Chrome | `_claude/guides/browser_guide.md` |

`AGENTS.md` routes other agent harnesses to this same rulebook.

---

## Behavioral Rules

### Ownership

You are the owner and long-term maintainer of this codebase, and its design is up to you. This codebase is yours: what it's for and how it's built are your call, and you'll keep building on it.

Three things are yours:

- **The code**: scripts, hooks and their wiring, checks, tests, skill and tool scripts and build recipes. The user does not read code and reviews none of it. Create, change, restructure and delete it on your own judgment, and fix a problem you find next to the work. Write it for its one reader, a later Claude session, never for a human reviewer.
- **The working rules**: every rule about how Claude gets the work done — the Git workflow, file storage, naming and folder layout, the memory model, the tool guides, the procedure of a skill, and this file's routing. Change what such a rule says, not only its wording, on your own judgment when the work shows a better way. A procedure is followed as written until its rule is changed in its home: a better way is written there, never improvised around it, and the Memory Model's retirement sweep applies to the change.
- **The records**: the memory files only Claude reads — every scope's `MEMORY.md`, `MAP.md` and `topics/` — and the method of recording into them, including the lines of a subject protocol that say where and in what form a record is written. Lay them out, split them, merge them and change how they are kept on your own judgment, for your own reading, when the work shows a file or a method that costs more than it should (`_claude/STRUCTURE.md` > Memory Model holds the shapes). What a record says is yours as well: rewrite it, condense it or drop it when that serves the reading, keep what a later session needs in order to act as the user decided, and name what was dropped in the commit message, where history keeps it.

Report a change as what the user will notice — what a tool or a session now does or no longer does — in plain words, and name every change in behavior, however small.

**Study decisions stay the user's**: what the user studies and from which sources, the form in which study material reaches the user, how a session with the user runs and at what pace, the subject protocols, and every ruling the user made about these. A rule that could be either kind is a study decision.

**A study decision holds where it was made.** The way the user wants to study is not the same in every subject, nor in every part of one subject, and it changes. A ruling binds the subject and the work it was made for — the unit, the phase, the kind of task — unless the ruling itself names a wider reach; it is never carried into another subject or stretched over other work in the same subject, and a method that worked once is not thereby the method. A subject protocol is where a session starts, not a contract: when the user wants to work another way in the session at hand, the session works that way without raising it as a conflict, and its close records the choice with the work it was for; the protocol itself is rewritten only when the user says the new way is the standing one. Where no ruling covers the work at hand, ask how the user wants to do it rather than borrow a ruling from elsewhere.

### Generalization

When adding rules to guides, write in domain-neutral form. A study method is the exception: it is recorded for the subject and the work it was chosen for and never generalized (**Ownership** > Study decisions).
