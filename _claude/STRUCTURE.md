# Workspace Structure Map

> **Authoritative spec** for folder layout and memory organization in this workspace.
> When the filesystem and this map disagree, **this map wins** — fix the layout, not the map.
> Companion to `CLAUDE.md`: the root holds common rules and task routing; this file owns
> file storage/naming, folder layout and the complete memory write-back contract.
> Read the named section when creating/naming files, changing structure or writing back memory;
> follow that section's references. It is not an additional always-loaded boot file.
> Term state (current term, class start date, subjects) lives in `_claude/TERM.md` —
> the only per-term file CLAUDE.md points to; CLAUDE.md itself holds only time-invariant,
> all-work-common rules.

---

## Top-Level

Term folders are `<year>-<term>` (`2-1` = year 2 spring, `2-S` = summer, `2-2` = fall, `-W` = winter); subjects live at `<term>/<subject>/`, past terms under `archive/<year>-<term>/`. The current term and its subjects are defined in `_claude/TERM.md`.

**Term-folder shape is a default, not a fixed form.** The default is one folder per subject and nothing else. A term may add a folder of its own shape when the user asks for one; each such folder is described under **Term-specific folders** below and named in `_claude/TERM.md`.

```
<repo root>/
├── README.md      — what this public copy is and how to start from it
├── LICENSE        — MIT
├── AGENTS.md      — entry point for other agent harnesses; routes to CLAUDE.md, no duplicate policy
├── CLAUDE.md      — workspace rules (always loaded)
├── .github/       — PR template only; the checks run on this computer (`_claude/scripts/push_hooks.py`)
├── .gitattributes — `*.pdf binary`: the tracked build-output PDFs get no text diff, whitespace check or
│                    line-ending conversion (Typst output has no NUL in its first 8 KB, so git would
│                    otherwise treat it as text and the whitespace check would fail on its xref table)
├── .claude/       — tracked harness settings/skills; worktrees/<task>/ is local-only
├── _claude/       — workspace-level Claude-managed files (guides, scripts, management memory, fonts)
│                    + scripts/tests/ = offline regression tests for the live tools, run before every push (`_claude/scripts/tests/README.md`)
│                    + TERM.md = term state (current term, class start date, subject table; rewritten at
│                    term transitions — the only per-term file CLAUDE.md points to)
│                    + fonts/ = Source Han Serif KR for the drill build (not included in this public copy:
│                    install it yourself and put it here)
├── 2-2/           — a term folder, e.g. year-2 fall (solidmech1, fluids1, numanalysis, cad); the current
│                    term is named in `_claude/TERM.md`. Term folders follow <year>-<term>.
└── archive/       — previous terms at archive/<year>-<term>; which terms are archived and how each is
                     kept → `_claude/TERM.md` (Archived terms). Only the term-folder names were
                     normalized; subject and inner folders keep their original layout.
```

---

## File Storage

Repo-relative paths resolve against the active task worktree (`git rev-parse --show-toplevel`), not the primary checkout. Local-only inputs in the primary checkout need explicit paths (`_claude/guides/git_guide.md`). Read the relevant layout section below for paths outside this summary. When the filesystem and this map disagree, fix the layout.

| Content | Location | Git |
|---|---|---|
| Drill source — **`.tex` only**; never author new `.md` source (pre-migration `.md` is frozen legacy). `/drill` writes `.tex` from its template | `<term>/<subject>/_claude/drills/` (legacy passages: `_claude/passages/`, frozen) | tracked via `.gitignore` `!` re-include |
| Drill PDF (+ legacy passage PDFs) and the other build-output PDFs (`notes/`, `primers/`, `studymaps/`, `examsets/`) | `<term>/<subject>/drills/` (legacy: `passages/`) and the sibling output folders | tracked via `.gitignore` `!` re-include — built in the task worktree and committed with the source (`_claude/guides/git_guide.md`) |
| Subject memory | `<term>/<subject>/_claude/MEMORY.md` + `topics/` | tracked |
| Source transcripts + extraction banks (tracked text twins of gitignored originals) | `<term>/<subject>/_claude/sources/` | tracked |

Per-call intermediates go to the session scratchpad, never the repo, and are deleted at unit close. A `_claude/` root holds only `MEMORY.md` + `MAP.md` + the standard subfolders. Drill template lives in the skill. Tracked `.claude/` = `settings.json` + `skills/`; `settings.local.json` is gitignored. The workspace's one prompt mod is an installed plugin, not files here (the mod and its management topics are not included in this public copy).

### File Naming

Format: `<section>_<EnglishTopic>.<ext>`
- Example: `5.3_Fick1stLaw_IronMembrane.tex`
- No subject prefix (parent folder is the subject)
- No Korean in filenames
- No version suffix (`Mark1`, `_v2`, etc.) — revisions edit the existing file in place
- Underscores between words, CamelCase for terms

**No .claude/ memory**: no memory files under `.claude/` — persistent information goes in `CLAUDE.md` or the relevant scope's `_claude/` (`MEMORY.md` + `topics/`). `.claude/` holds procedures (`skills/`) and harness config (`settings.json`), not memory.

---

## File-Location Maps

Git task layout and local-only input/output handling: `_claude/guides/git_guide.md`.
Each task worktree mirrors this structure; its `.git` is normally a pointer file. The primary
checkout keeps local course originals; worktrees do not automatically contain ignored inputs.

Location lookups run through a two-level map system — **location index lives in MAP files,
memory/context lives in MEMORY files**, never mixed:

- **Root `_claude/MAP.md`** — a tiny scope-pointer table (**scope entry points ONLY**, no
  deep-file shortcuts). No boot path loads it: a session opens it when it needs another scope's
  entry point, so it stays one pointer line per scope. Each subject's own `MAP.md` carries
  `always` in its MEMORY.md topics table, so Rule 0 step 3 loads it with the index at scope
  boot — the map arrives before any searching, by the ordinary boot manifest.
- **Scope `<subject>/_claude/MAP.md`** — instance pointers for that subject: slides, banks,
  drill sources, tooling, subject quirks (e.g. "no slides folder — use textbook PDFs").
  Loaded at that scope's boot through its `always` MEMORY.md row (above).

**New-subject setup**: create `<term>/<subject>/_claude/MAP.md` alongside `MEMORY.md`, and add
one pointer line for it to the root map. Same applies to any new scope with lookup-worthy files.
This note is a subset — the full per-subject procedure is **Term Lifecycle > Term-start checklist** below.

---

## Memory Model (every scope)

Each memory scope — every subject, plus `management` — uses the same two-layer layout:

```
<scope>/
├── MEMORY.md      — index + the few most load-bearing stable facts. Always loaded for that
│                    scope's mode. Keep concise; details live in topics/.
└── topics/
    └── <topic>.md  — authoritative concern-specific context, loaded as routed by MEMORY.md.
```

**Two layers** (index vs. topic homes):
- **Index** (`MEMORY.md`): concise routing plus the few most load-bearing stable facts.
- **Topic homes** (`topics/*.md`): authoritative detail loaded according to the index's `load`
  column.

**Index = routing only.** A `MEMORY.md` topics table carries `file | what it
holds | load` and **no live state** — no status, counts, or dates; those live in each home
topic, because a summary of live state inside an index goes stale.
Key facts may summarize **stable** state only, each naming its home.

**Load column vocabulary (INV10-checked)**: `always` (load with any of this
scope's work) · `mode:<X[,Y]>` (load only for those modes; X = a Mode Detection mode letter or
**`study`** — the subject's own study session, the Mode Detection default row, so `mode:study` =
study sessions only, not other-mode work in the scope; `mode:study,M`-style lists combine) · `on demand` — each
optionally followed by ONE `(condition/hint)` parenthetical, never a dash-separated free-text tail.
Rule 0 step 3 executes this column, so it is effectively the per-mode boot manifest.

**Boot set and its ceiling (INV15-checked).** A scope's boot set for a mode is its index plus
every file an `always` row or a `mode:` row of that mode routes to: what Rule 0 step 3 reads in
full before any work. A session pays for it at its first reply, on top of the fixed part the
harness loads (recorded in `_claude/management/topics/tooling.md` > Fixed context, a template in this public copy), so it holds only what a
session of that mode acts on, and no boot set exceeds **130,000 characters**. The ceiling is an
alarm, not the method. A boot set stays small because of where its records are written (the
State shape rules below: current state is overwritten, the knowledge of one unit lives in that
unit's file, dated material lives in on-demand files), and a set that nears the ceiling is
being written to in the wrong place. Measured 2026-12-05: 26,000 to 59,000 for three subjects;
the fourth had reached 160,000. Its learner model had been cut back on 2026-09-25 and on
2026-11-10 and had regrown within weeks each time, because the file every session read in full
was still the one place its closes wrote to. A close that would cross the ceiling first moves
records to those homes; nothing is deleted to fit.

**Write-back duty.** **This section is the operative home for the complete
write-back procedure.** At the close of every work unit, make the following writes in order;
Write 1b applies only when the unit CHANGED a rule rather than adding one, and Write 1c at every
close that resolved state a boot-loaded file still carries. Stable topics record
the **STATE** (what exists / what is true now); the work unit's commit message records the
**STORY** (what happened, what was decided, why).

**Explanation, investigation and issue-only records**: when the work changes no local artifact,
operative rule or maintained scope state, the requested response or GitHub issues hold the
findings, evidence, validation and limitations. Do not create a repository edit or commit solely
to narrate that work. Changes to maintained scope state still require Write 1 below. Intake:
`CLAUDE.md` > Rule 0.

**Write 1 — State → stable topics** (mandatory whenever state changed — state recorded only in a
commit message does not load for future sessions): new/changed artifacts → `progress.md` (especially
artifacts in gitignored folders — tracked memory is their only durable record); exam
scope/format/schedule changes → the scope's exam files (record provisional signals too, marked
provisional); new reference files → the scope `MEMORY.md` index; an entry of accumulated
knowledge → the home the scope's record layout names, and its dated instances → the on-demand
record file (State shape — knowledge that accumulates).

**Single-home rule**: authoritative state lives in exactly ONE memory file; every other memory-file
mention is a pointer.
**MEMORY.md topics-table rows are ROUTING ONLY (`file | contents | load`) — never status, counts,
or dates**; state lives in the home topic. Key facts may summarize **stable** state only, naming
their home (`→ topics/...`). Derived counts in prose carry an as-of date or are omitted.

**Write 1b — Retire what the change reverses** (mandatory whenever the work unit CHANGES a rule
rather than adding one). Writing the new truth is only half the duty: strike or revise every
sentence the change reverses, narrows, replaces, or contradicts in the same commit. Sweep these
six homes — a rule can live in any of them:

| home | what to check |
|---|---|
| `CLAUDE.md` | the operative rule text |
| `_claude/STRUCTURE.md` | layout, lifecycle, and extension procedures |
| the mode's guide in `_claude/guides/` or the skill's `SKILL.md` / `references/` | procedure prose and its checklists/summary bullets |
| scope memory (`MEMORY.md` + `topics/`) | picks, pointers, load columns |
| `_claude/scripts/*.py` **docstrings** and hook messages | the blind spot — no other memory rule covers code prose |
| harness configuration: `.claude/settings.json` and the user-level `~/.claude/settings.json` (outside the repository; changed only on the user's instruction); the installed mod's own repository (its management topics are not included in this public copy) | permission rules, hook wiring, the mod's prompt text (it holds the shared reply rules) |

Grep the retired term across the repo before closing the unit; any hit that still states the old
rule is unfinished work.

**State shape — boot-loaded files.** A file that an `always` or `mode:` row loads holds current
state in fixed slots that the close overwrites, plus queues whose items leave when they resolve.
The continuity slots are the last real study flow, the current position or depth, the open
questions and promises, and the next start point. A dated narrative of a session or a run is never
written to a boot-loaded file: it goes to the commit message (Write 2) or to the on-demand log the
scope's index routes, and the boot file keeps at most a one-line pointer to it. A rule discovered
during the work is written to its rule home at the close, never left inside a narrative.

**State shape — knowledge that accumulates** (a learner model's anchors, slip patterns, agreed
terms and conduct lines; rulings; cards; what was learned about one topic of the course). It is
stored under the key a later session needs it by, never under the day it was written, and each
entry has one home.

**The layout is decided per scope, and decided again when the scope changes** (the user's
direction, 2026-12-05: no one rule for every subject). How a subject lays this knowledge out —
one file or several, and by what key — is chosen for that subject from what its knowledge looks
like, when the subject is set up, and is reconsidered whenever its work changes shape: a new unit
or phase, an exam passed, a close that finds the boot-loaded file growing with entries only one
unit uses, or a session that keeps needing what it did not load. The subject's `MEMORY.md` key
facts state the layout in force and its reason in a line or two, so that the next session
follows it and a later one can tell whether the reason still holds. A layout is never carried
to another subject because it worked in one. Two things hold under every layout:

- **What every session of the scope acts on is boot-loaded**: how the user thinks, a pattern or
  a term used across the course, a connection that spans units, a ruling on how sessions run.
  One entry per item — what it is and when it applies — rewritten in place when the item changes.
- **Dated material is part of no entry**: the instances behind an entry, the account of how it
  was reached, a day's record and the entries of work that has closed (an exam taken, a course
  finished) are appended to the on-demand record file the index routes, under the entry's key
  (State shape — topics that grow says when such a file is closed and continued).

The layouts in use, as a record of what was tried and not a list to pick from:

- **One boot-loaded file**: every entry in the file sessions read in full. It fits a scope whose
  entries are few, or are mostly used across units.
- **Unit files**: the entries bound to one unit of the course live in `topics/units/<unit>.md`
  with every other entry of the unit, and none of them is boot-loaded. A session reads the file
  of each unit it works in: at boot for the unit its start point names, and on entering another
  unit before it teaches there; a start point that names a range of units and no step loads none
  of them at boot. Its close writes a new or changed entry of a unit to that unit's file. The
  units are the subject's own (its unit table, the textbook's chapters or the exam ranges; a unit
  name is never coined for the files), and a unit file is created with its first entry. The
  boot-loaded file that holds the scope's knowledge carries the **unit table**: one row per unit
  with the unit, its file and the names of the entries in it — names only, because the text has
  its one home in the unit file — which is how a session working in one unit sees that another
  unit holds an entry worth opening. An entry that sessions on two or more units need is
  cross-unit and stays boot-loaded. INV16 holds the two ends together: every file under
  `topics/units/` is named in a boot-loaded file of its scope, and every unit file a boot-loaded
  file names exists.
  What 2026-12-05 showed: unit files fit knowledge that separates by unit (numanalysis: each
  unit's memorisation card). In a cumulative subject, where later units build on earlier ones,
  much of what looks unit-bound is needed elsewhere (solidmech1: of 74 entries first filed by
  unit, two independent reviews found 26 that sessions on other units need, and those went back
  to the boot-loaded file), so the gain there is that new entries of one unit stop growing the
  file every session reads, more than a smaller start.

A ruling is recorded once, in the file that holds such rulings; a state file points to it instead
of restating it per session.

**State shape — topics that grow.** A topic that gains an entry per lecture, session or build is
kept in parts once it no longer fits one `Read`: a **hub** with the facts that do not change by
entry and a routing table, a **live file** that new entries are appended to at its end, and a
**closed file** for each period that has ended (an exam taken, a phase finished), holding that
period's entries unchanged. The hub keeps the topic's filename, so an older pointer to an entry
resolves through its routing table, and the write rule names the live file, never the hub. A
table row is one editable line: a record that grows inside a cell moves to a detail file under the
row's heading, and the row keeps its paths, its status and the pointer. The parts are ordinary
topic files, each with its row in the scope's `MEMORY.md` index.

**Write 1c — Retire what the unit resolved** (mandatory at the close that resolves an item). An
item is resolved only when this unit completed or decided it and the evidence is in hand: the
artifact exists, the user confirmed it done, the grade or check result is recorded. Age, silence
and absence from recent sessions resolve nothing; an item whose status is unclear stays open. At
that close, delete the resolved queue item, collapse the completed row to its result and overwrite
the continuity slots. The same close keeps the boot set under its ceiling (Boot set, above): a
long form that a slot or an entry no longer needs moves to the on-demand file the index routes. Never retired under this write: an open promise, an unverified learner
observation, the next start point, the continuity of the last real lesson, and any operative rule
(rules change only under Write 1b; a rule found only inside a narrative is first written to its
rule home). The commit body names each retired item, so the removal is visible in review and
recoverable from history.

**Write 2 — Story → commit message**: the work unit's English commit message records requests,
feedback, direction changes, key decisions, and unresolved TODOs. For artifact work, name the file
paths and state the **done/not-done boundary** explicitly. File inventories belong in `progress.md`.

**Enforcement**: the PostToolUse hook `check_memory_sync.py` runs after every `git commit` and
flags (a) artifact additions (`_claude/{drills,passages,studymaps,notes,primers,calculator,scripts}/`;
new tests under `_claude/scripts/tests/` are not artifacts) without a
stable-topic update **in the same scope** — the artifact's subject, or the root for `_claude/...`;
a deleted memory file does not count; a mixed-scope commit is reported per scope — and (b) hard
invariant FAILs from `check_structure.py`; WARNs appear only in a manual run or the pre-push
check report. Its message names both
outcomes: record the new state in the scope's stable topics, or confirm that nothing changed and
proceed. Root-scope state goes to the management topic that owns it, not to
MEMORY.md key facts; a rule already written in its rule home needs no second copy. It checks the repository
the command itself selected (`cd <dir> &&` / `git -C <dir>`, resolved against the session cwd; on
Windows a Git Bash drive path such as `/c/...` names that drive) and every commit that command
landed, where a file added in one of those commits stays an addition when a later one edits it;
when the repository cannot be determined it says NOT CHECKED rather than checking the wrong
checkout. It is a checkpoint, not a hard error.

**Pre-push checks**: `_claude/scripts/run_checks.py` runs the structure, syntax, test, mod (each
plugin folder under `.claude/skills/`) and whitespace checks, and the PreToolUse hook `push_hooks.py` runs it before every `git push`,
blocking a failing push; the structure check's exit codes, where exit 2 (INCOMPLETE) is never a
pass → the docstring of `check_structure.py`.

### Canonical topic files — subjects

The subject's MEMORY load column and routed protocol determine read boundaries; this
table describes topic roles, not an additional always-load list. Where a subject splits
session continuity into `session-state.md`, its complete current state stays at study boot
while `progress.md` and exam evidence are read for the operations named by that index.

| file | holds | load |
|---|---|---|
| `exam.md` | exam context (format, hints, difficulty). Current-term subjects keep it in their own topics — the filename may vary per subject (**the subject `MEMORY.md` index names it** — do not assume `exam.md` exists). | per subject MEMORY index |
| `progress.md` | completed topics / production progress + the **drill unit table** (`.claude/skills/drill/references/format.md` §0); tutoring state also lives here unless the subject index names a separate continuity/learner topic | per subject MEMORY index |
| `session-state.md` | the current state of the subject's study in slots the close overwrites: position, queues, open promises, next start point (State shape — boot-loaded files) — where the subject keeps session continuity apart from `progress.md` | per subject MEMORY index (study boot) |
| `learner-model.md` | what every session of the subject teaches through — how the user thinks, anchors, patterns, terms and conduct lines — and, where the subject uses unit files, the unit table (State shape — knowledge that accumulates) | per subject MEMORY index (study boot) |
| `units/<unit>.md` | only where the subject's layout uses unit files: everything that accumulates about one unit of the course (its anchors, terms, slip notes, cards). One index row routes the folder | on demand (the unit the session works in) |
| `learner-archive.md` | the dated records behind the entries of `learner-model.md` and the unit files, under each entry's key | on demand |
| `tutoring-log.md` | per-session tutoring narratives — only if the subject is chat-tutored; current tutoring state stays in the state topic named by the subject's index | on demand |
| `reference.md` | lookup maps (slide↔section, textbook page map, reference files) — only if the subject has such data | on demand |
| `homework.md` | assignment LOGISTICS — set table (source, problems, assigned/due, status), submission rules, channel; per course when the scope is dual-course. **Kept apart from exam files**: exam files keep only the exam-linkage reading and point here. Verbatim notice text stays in the subject's LMS record; problem inventories stay in their catalogs | on demand + whenever a lecture/notice assigns homework; **always** for assignment-driven courses (cad) |

`MEMORY.md` (subject) = one-line index of the above + the few most load-bearing facts
(textbook edition, course facts, active overrides; live position and status stay in the
state topics the index routes to). Unit tables live in `progress.md`.

### Scope topic files — management

Same model; topics reflect each scope's content. The authoritative topic list is each scope's
`MEMORY.md` index; no list is kept here, because a copy goes stale:
- **management**: see the `MEMORY.md` index under `_claude/management/`.

---

## Canonical Subject Folder — lecture subjects (thermo1, matsci, dynamics1, engmath1, statics, calc2, solidmech1, fluids1, numanalysis, cad)

> Path shown generically; applies under any term folder (e.g. `2-2/<subject>/`; archived
> `archive/2-1/<subject>/`). An archived subject keeps the layout it had when archived, frozen
> — the `sources/` rule below binds current-term subjects only.

```
<term>/<subject>/
├── _claude/               — TRACKED (source of truth). The root holds ONLY MEMORY.md + MAP.md + the
│                            subfolders below — no loose files
│   ├── MEMORY.md
│   ├── MAP.md             — instance file-location pointers (see File-Location Maps)
│   ├── topics/            — memory (see Memory Model)
│   ├── sources/           — TEXT TWINS of external material: course documents flat
│   │                        (`syllabus_<COURSE>.md`, `lms_<COURSE>.md`, `review-transcripts.md`; beside an LMS
│   │                        record, `lms_<COURSE>.snapshot.json` — the last read of the course that the LMS skill
│   │                        (institution-specific, not included in this public copy) diffs against, written
│   │                        only by its `snapshot_diff.py` and covered by the record's
│   │                        own index row); extraction
│   │                        banks in sub-buckets named after their ORIGIN — `exams/` (past-exam transcripts),
│   │                        `lecturenotes/` (prior students' / professor-deck catalogs), `textbook/` (problem and
│   │                        example extracts, TOCs, engine-extracted problem pools as .md/.json). A bank is re-usable,
│   │                        costs quota to regenerate and is read by drills — that separates it from a `tools/`
│   │                        intermediate. Every file is a row in the subject's MEMORY.md table or a MAP.md pointer
│   ├── passages/          — passage TeX sources (LEGACY — archived subjects only)
│   ├── drills/            — drill TeX sources
│   ├── studymaps/         — Typst `.typ` study-map sources (tracked by default — no `*.typ` ban)
│   ├── notes/             — `.tex` sources of a per-professor notes PDF format (tracked via `!` re-include) — ONLY in the
│   │                        subjects that use the format (fluids1, numanalysis); other subjects never create it
│   ├── primers/           — primer `.tex` sources (tracked via `!` re-include)
│   ├── tools/             — task helper scripts + their small data (tracked; header = purpose + date; intermediates never live in the repo)
│   └── calculator/        — TI-Nspire build scripts (.py/.lua/.json) — source; only if the subject has a calc
├── passages/              — passage PDF output (LEGACY)  (tracked build output)
├── drills/                — drill PDF output           (tracked build output)
├── examsets/              — exam-format set PDF output (tracked build output; source = `_claude/drills/<unit>_ExamSet.tex`,
│                            built with `build_pdf.py --out-dir <term>/<subject>/examsets`)
├── studymaps/             — study-map PDF output       (tracked build output)
├── notes/                 — per-professor notes PDF output (tracked build output; only in the subjects that use the format)
├── primers/               — primer PDF output          (tracked build output)
│                            (build outputs: top-level PDFs re-included by `.gitignore`, committed with their source)
├── fig/                   — textbook figures referenced by sources (gitignored)
├── slides/                — lecture slides             (gitignored)
├── textbook/              — textbook PDFs + page renders (gitignored)
├── lms/                   — this term's course notices, supplementary files and retained reading assets
│                            that do not belong to `slides/`, `hw/` or `textbook/` (gitignored)
├── ref/                   — HISTORICAL material used to prepare for this term (gitignored).
│                            `exams/` = past exams and answers; `hw/` = past assignments and solutions;
│                            `lecturenotes/` = prior-course notes/decks; `lms/` = past-course LMS captures;
│                            `forum/` / `board/` / `chat/` = reviews of past offerings (forum posts,
│                            exam-info board entries, group-chat threads). Filing priority below.
│                            Curated text twins go to `_claude/sources/`
├── hw/                    — homework, `hwN` naming; graded weekly labs `labNN` (gitignored)
└── calculator/            — TI-Nspire .tns/.hex output (gitignored)
```

**Rules**:
- TeX **sources** live under `_claude/{passages,drills,notes}` (tracked); **PDF outputs** at the
  subject root `{passages,drills,notes}` (tracked build outputs, committed with their source).
  The source/output split is by location: sources under `_claude/`, built PDFs at the subject root.
- `examsets/` is an OUTPUT-only folder: exam-format sets (a subject's ExamSet drill class) keep their
  `.tex` in `_claude/drills/` with the other drill sources, and only their PDFs are separated from
  `drills/` so the exam-prep sheets sit together. Created on demand; fluids1 is the first user.
- `calculator/` follows the same source/output split: build scripts under `_claude/calculator/`
  (tracked), generated `.tns`/`.hex` at the subject root `calculator/` (gitignored). Only thermo1
  uses this today.
- `notes/` + `_claude/notes/` are a per-professor pair: the typeset clean copies of the user's class
  notes in that professor's notes PDF format (defined in the subject's own memory, not included
  in this public copy; fluids1 keeps one
  document per textbook chapter plus one core-sheet file of the final-range derivations, a page per
  derivation, `F_Derivations_Core`; numanalysis one clean copy per lecture plus one-page core sheets cut by
  exam topic — the variant that subject's memory defines, `M<n>_<Topic>_Core`). Only the subjects that use the format
  have the pair; the user's raw transcriptions are not filed there (fluids1: `hw/hwN/`, numanalysis: `slides/`).
- **No build intermediates in the repo.** LaTeX builds run in a temp location and their
  intermediates are never committed; the finished PDF is committed only in its subject-root output
  folder, never under `_claude/`.
- `fig/` sits at the subject root (not under `_claude/`).
- `hw/` uses `hwN` (no `#`); in a dual-course scope the course discriminator is a SUFFIX, `hwN_<COURSE>`,
  using one `_<COURSE>` tag per course — one discriminator
  vocabulary per scope (solidmech1 `hw/hw7_<COURSE>` …).
  A course that grades a separate weekly lab submission files each week's submitted set in
  `hw/labNN/`, NN = the zero-padded week number (cad `hw/lab03/`); its numbered homework keeps `hwN`.
- `_claude/sources/` is the ONLY home for tracked transcripts and banks; nothing sits loose at the `_claude/`
  root.
- Material placement follows **Material filing** below. MAP files carry instance pointers;
  they do not define a different meaning for a shared folder.
- A standard folder is created on demand (when the subject first needs it), not pre-created empty.

### Material filing

`ref/` holds historical material consulted for the current term. Current-course LMS information,
downloads and assignments never belong there. Decide the material's course/term context first,
then its role; acquisition channel, batch date, filename and PDF creation date do not override
that decision. A professor's older file reissued for this term is a current-course copy. Keep a
separately acquired historical copy's provenance when both contexts are useful.

| Context and role | Home |
|---|---|
| This term's lecture deck or teaching handout | `slides/` |
| This term's standalone assignment instructions, required inputs and own work | `hw/hwN/` (dual-course suffix rule above; graded weekly labs `hw/labNN/`) |
| This term's other course notices, supplementary data/examples and retained course-reading bundles | `lms/` |
| Textbook originals / textbook figure crops | `textbook/` / `fig/` |
| Past assignment lists, problem sheets, official answers and student solutions | `ref/hw/` |
| Past exam papers, reconstructions and answers | `ref/exams/` |
| Prior-course lecture notes/decks | `ref/lecturenotes/` (existing mapped historical names may remain) |
| Past-course LMS context captures spanning several activities | `ref/lms/` |
| Reviews of past course offerings | `ref/forum/`, `ref/board/` or `ref/chat/` (by origin) |

A combined teaching deck with assignment pages stays once in `slides/`; `topics/homework.md`
points to the pages/set. Do not duplicate a whole deck into each assignment folder. Select the
assignment folder from the course's homework table; record a provisional local set mapping if
the course provides no number. A submission deadline/status is evidence of current assignment
context, not a filename convention. Past HW remains HW even when it is used for exam preparation.

Apply this decision per file, including mixed incoming batches. The existing LMS mapping or
historical catalog records course/term context, role, original name/source and final local path.
The current LMS file-mapping table names its destination column **local path**. MAP points to
those records and useful locations; `progress.md` holds one line per file — local path, role,
status and a pointer to the mapping row — and never repeats the row's ids, names, sizes or hashes
(the file-record shape of the LMS skill, institution-specific and not included in this public copy). Keep source-linked
historical reading attachments with their historical context; reusable curated transcripts and
banks still follow the `_claude/sources/` rule. Do not create date-named batch folders.

Before closing a filing/move task, verify each target exists and compare its SHA-256 with the
input; refuse a conflicting destination. Sweep old paths across tracked pointers, tools and
local source attachments, updating live references while preserving provenance. Check the final
ignore status. Prepare and verify the task copy in the task worktree before PR review. After the
PR merges, publish it: move each file from the task worktree to its primary-checkout path, refuse
an existing destination that differs, compare its SHA-256 with the recorded value, confirm
`git check-ignore -v`, and record the publication in the owning record. The session-start sync
never removes a worktree that still holds such a file.

**Checks**: `check_structure.py` INV13 rejects destinations under `ref/` in current-term LMS
file-mapping tables, including in a task worktree without the ignored originals. Content classification,
historical catalogs and file existence/hash checks still require the local checks above; a
passing structure check alone does not verify them.

---

## Term-specific folders

A term folder may hold folders other than subjects. The default is none; one is added when the
user asks for it, shaped for that term, and recorded here with its layout. Such a folder is not a
subject and not a memory scope unless its entry says so.

### Exam prep — the default and the per-term folders

**Default**: exam prep runs inside each subject by that subject's own method, and the subject's
exam files are the source of truth for scope, format and schedule. There is no cross-subject mode
or guide (Mode E is deactivated). A term may add a cross-subject folder on top of this default.

---

## Tracked vs gitignored

- **Tracked**: non-binary text (`.md`/`.py`/`.json`) under `_claude/**` (memory, topics, `sources/`
  transcripts + banks, scripts, guides) + `.typ` studymap
  sources + `.tex` notes sources,
  `.claude/settings.json` (project env + hook wiring, `$CLAUDE_PROJECT_DIR` paths — tracked under
  `.claude/` together with `.claude/skills/`).
  `AGENTS.md` and `.github/` (PR template) are also tracked. **Build-output PDFs**
  at the subject root (`drills/`, `passages/`, `studymaps/`, `notes/`, `primers/`, `examsets/`) are tracked — plain git, no LFS; they are
  committed with their source (`_claude/guides/git_guide.md`).
  ⚠ **`.tex`/`.pdf`/`.html`/`.docx` are globally ignored EVEN under `_claude/`** — a tracked `.tex`
  or PDF exists only via an explicit `!` re-include in `.gitignore` (passages/, drills/, notes/, `.claude/skills/`,
  the build-output folders). Before assuming a new file is tracked: `git check-ignore -v <path>`.
- **Gitignored**: course-material PDFs and folders — `slides/`,`lms/`,`textbook/`,`fig/`,`ref/`,
  `hw/`,`calculator/`; every other PDF; all build artifacts; `__pycache__`; the rest of
  `.claude/*` (incl. `settings.local.json` = machine-local permission grants).

---

## Term Lifecycle

Term transitions are **procedures, not ad-hoc sessions**: an incomplete sweep at a lifecycle
event leaves archive-move leftovers in live scripts, stale "current" claims and un-bannered
archived docs.

### Term-start checklist (Mode M session, before/at the term's first week; adding a subject MID-term = run every step for that subject only)

1. Term folder + per-subject skeleton: `<term>/<subject>/_claude/{MEMORY.md, MAP.md,
   topics/{homework.md}}` — manual; do not rely on the checker. `homework.md` starts as
   the header + course facts + an empty set table, seeded from the
   syllabus/LMS grading split and HW form; MEMORY.md routing row +
   MAP.md pointer go in at the same time. The syllabus transcript — a new
   subject's first artifact — goes to `_claude/sources/syllabus_<COURSE>.md` (never loose at the
   `_claude/` root) with a MEMORY.md `on demand` row.
   The subject's record layout is not part of the skeleton: it is decided when the subject
   first gains knowledge that accumulates, from what that knowledge looks like, and written as a
   key-facts line (Memory Model > State shape — knowledge that accumulates); it is never
   copied from another subject.
2. One pointer line per subject in root `_claude/MAP.md`.
3. `_claude/TERM.md` (CLAUDE.md holds no term data): current term, class start
   date (W1 Monday), subject table (folder · course · professor · textbook),
   the archived-terms line. **Week-1 flip**: when classes start, re-run this step — phase wording
   (vacation → in semester) and any "activates in-semester" / "planned" claims in the subject table.
4. `.gitignore` coverage check for the new term (rules are `2-*/*` generic — extend for a new
   year prefix, e.g. `3-*`).
5. `python _claude/scripts/check_structure.py` (INV1 probes tex-trackability of the new dirs).
   INV8 takes the current term from `_claude/TERM.md` rather than from a script constant, so the new
   term folder is whitelisted the moment step 3 has rewritten that file — and a term-shaped folder
   TERM.md does not name WARNs until it is archived.

Term start creates no exam-prep folder: exam prep runs inside
each subject (Term-specific folders).

### Term-end checklist (when the term's last exam is done)

1. Final grades → the course-plan scope's record (not included in this public copy).
2. `git mv <term>/ archive/<term>/` (history-preserving renames). Commit the mv PURE — the
   banner/re-point edits (items 4–5) go in a follow-up commit: an edit in the same commit can push a
   small file past git's 50% rename-similarity threshold and sever its `git log --follow`.
3. `.gitignore` per-term split decision: Claude memory + sources + build-output PDFs tracked,
   heavy/binary course material local (the archive/2-1 pattern — mirror both the folder ignores
   and the output-folder PDF re-includes) — or whole-term local-only (the year-1 pattern).
4. Re-point root `_claude/MAP.md` (term line → archive pointer).
5. **Two-way reference sweep**: (a) grep live instructions — CLAUDE.md, `_claude/guides/`,
   `_claude/scripts/` **including data files** — for `<term>/` paths; generalize or re-point;
   (b) ARCHIVED banner + past-tense pass on the term's scope MEMORY.md files and hub docs.
6. `_claude/TERM.md` (the term moves to its archived-terms line; subject table cleared for the incoming term).
7. `check_structure.py` + confirm INV6 (no tracked-but-ignored) after the `.gitignore` changes.

## Extension recipes

Growth-driven procedures — siblings of the time-driven Term Lifecycle above. Each recipe lists
every touchpoint.

### New mode (add / remove)
1. CLAUDE.md > Mode Detection: add the row (trigger phrases + guide path).
2. Author the guide at `_claude/guides/<name>_guide.md`.
3. Sweep every mode-enumerating rule: in CLAUDE.md, Rule 0 (step-0 mode exceptions, the step-5
   conflict check); in this file, File Storage if the mode owns artifacts.
   Source priority is stated inside the mode's own guide.
4. New memory scope if the mode owns one → "New memory scope" below.
5. Removal = the same list in reverse; also sweep `.gitignore` exceptions and script constants
   like `TOP_ALLOWED`.
6. **Mode → skill conversion**: `git mv` the guide to
   `.claude/skills/<name>/SKILL.md` and add frontmatter (`arguments`; add `disable-model-invocation: true` only if the skill must stay
   user-typed — every current skill allows model invocation), move its references/scripts alongside, then run the removal sweep above; subject load tags
   `mode:<X>` become `on demand (<work> — read by /<name>)`. Quote a frontmatter value that
   starts with `[` or `{` unless the whole value is one YAML list or map
   (`argument-hint: "[subject] [target]"`): a frontmatter that does not parse loads with no
   fields, so the listing loses the description and named arguments are not substituted.
   The same applies to `.claude/agents/` and `.claude/output-styles/`; `check_structure.py`
   INV14 FAILs on the unquoted form.

### New enforcement hook
1. Script at `_claude/scripts/<name>.py` — stdin = hook JSON; allow = exit 0, block = exit 2 + a stderr
   message naming the rule it backs by its home; **fail-open** (wrap everything; crash → exit 0);
   test in isolation before wiring.
2. Wiring in `.claude/settings.json` (`$CLAUDE_PROJECT_DIR` paths; pick the event —
   PreToolUse / PostToolUse / Stop / SessionStart).
3. Add one **Enforcement** line at the rule's owning home. A task-specific home must be
   discoverable through CLAUDE.md's **Sub-guides** routing table; keep the mechanism's details
   in that home rather than duplicating them in the root.
4. Check the dispatcher-threshold note (`_claude/management/topics/tooling.md` > Hook architecture, a template in this public copy):
   ~10 hooks → consider a declarative rules file + single dispatcher.

### New memory scope
1. `MEMORY.md` (index + key facts) + `topics/` with the topic files needed by the scope.
2. List every active `topics/` file in the MEMORY.md index with a load column (INV5 WARNs on
   misses — literal filenames, no ellipsis ranges). INV5 WARNs in both directions: a `topics/`
   file the index never names, and an index row routing to a `topics/` file that does not exist.
3. MAP pointers: a scope `MAP.md` if it has lookup-worthy files, + one line in root `_claude/MAP.md`.
4. If mode-owned, wire the mode's guide / Rule 0 references to it.

### New shared tool / template
1. Cross-subject tool → `_claude/_common/<tool>/` with a `README.md` (purpose + invocation); document
   template → `_claude/templates/` (this public copy includes neither folder).
2. Reference it from the guide that consumes it (guides are how tools get found).
3. Root `_claude/MAP.md` templates/tools line, if the tool is lookup-worthy.

### New sub-guide (loaded by reference, not mode-triggered)
1. Author `_claude/guides/<name>_guide.md` with a header stating which guides/modes load it and when.
2. Add the loading reference in each consuming guide AND to CLAUDE.md's **Sub-guides** table,
   naming the operation that requires it. The table is the boot-visible index of non-mode guides,
   not an always-load list (INV3 only checks referenced guides exist). When a rule moves, re-point
   every citation to its new home: the full body has one home and no pointer section is left behind.
