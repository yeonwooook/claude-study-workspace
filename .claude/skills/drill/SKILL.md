---
name: drill
description: Produce a drill / problem-sheet PDF (problem + workspace pages) for one subject's study session — write the .tex from the bundled template, build it with the dvipdfmx-safe script, record it in the subject's memory. Use when the user asks for a drill, problem sheet, practice sheet or worksheet for a subject ("드릴 만들어줘", "문제지", "연습문제 시트", "sheet 뽑아줘") — runs inside that subject's study session (/drill <subject> <target>).
argument-hint: "[subject] [target]"
arguments: subject target
---

# /drill — drill production inside a subject's study session

Drill production is **not a mode**. This skill is a tool the subject's
study session uses — invoked by the user (`/drill ...`) or by Claude on a chat request (a chat
request still passes CLAUDE.md Rule 0: subject confirmed, step-5 conflict check,
then the skill runs inside that subject's session): the **subject's session protocol** (its `topics/study-system.md`, spine /
plan, unit table) decides *what* goes on a sheet and *from which sources*; this skill and its
references decide only *how the file is made*. Paths below are relative to the repo root
(`<repo root>`). `_claude/guides/git_guide.md` and `_claude/STRUCTURE.md` >
Memory Model apply unchanged.

Bundled files — read on demand, not up front:

| file | read when |
|---|---|
| `references/format.md` | naming, ID scheme + unit-table row, template macros, Korean wrapping, problem ordering (5+ problems), verification checklist, agent-usage limits |
| `references/build.md` | the build script fails, a non-standard build is needed, or a build is delegated (brief rules) |
| `scripts/build_pdf.py` | every build — run it, do not re-derive the recipe |
| `assets/sample_drill.tex` | every new sheet — file-copy it, never author a preamble |

## 0. Arguments

Form: `/drill <subject> <target>`. This call: subject = [$subject], target = [$target]
(`[]` = not given). The subject is a subject folder named in `_claude/TERM.md`, or
`archive/<term>/<subject>` for an archived one; the target is a unit / station / sheet name the
subject's memory knows, or an ad-hoc name. If either is missing or ambiguous, ask **one**
question and stop. Never infer the subject from folder or Drive contents.

## 1. Boot the subject (skip what this session already holds)

1. `_claude/TERM.md` → confirm the subject and term.
2. `<term>/<subject>/_claude/MEMORY.md` + `MAP.md`, then every topic whose load column says
   `always` or whose `mode:` list includes `study`, plus `on demand` rows matching this
   drill target. Follow the subject's named read boundaries: load the complete
   continuity/learner core, then its
   required station references, unit table, source evidence and production rules.
   A unit-table read does not imply reading unrelated lecture/artifact history in the
   same file. The content rules for the sheet live in the subject's homes, not here.
3. If the target conflicts with a subject ruling (a deferred unit, a closed station, a
   deactivated format), name the conflict and ask — a `/drill` call never reverses a ruling.

## 2. Source pool = the subject's protocol

The subject's protocol fixes which sources may feed a sheet (a spine's source labels, a unit
table's assigned sets, a catalog). Use exactly that pool. `references/format.md` > Source
Priority applies only where the subject is silent. A thin station is a finding to report, not
a reason to reach into the textbook problem pool.

## 3. Pre-execution check-in

Report in one message: subject · target · the item list with source labels · **the §7-0
arrangement** (`references/format.md`): each group's members, its shared feature (form and
composition by default, or the axis the subject's protocol sets), and the reason for the group
sequence — reconcile a stale item list with §7-0 before
reporting, and name any grouping decision left open · sheet format
(`format: template (sample_drill)`; lean = problem + figure + workspace, solutions as `%`
comments — unless the subject's protocol says otherwise) · output paths
(`<term>/<subject>/_claude/drills/<ID>_<Topic>.tex` → `<term>/<subject>/drills/<same>.pdf`).
Then go on to §4 without waiting: the request authorizes the build, its memory write-back and
commit. Stop and ask only where §1 step 3, the
subject's protocol (an optional item, a sheet it produces only on the user's call) or
`references/format.md` leaves the choice to the user.

## 4. Author the .tex

```bash
cp .claude/skills/drill/assets/sample_drill.tex <term>/<subject>/_claude/drills/<ID>_<Topic>.tex
```

Edit **content only**: the `\fancyhead[L]` header line, the `\graphicspath` line, the body
(`\prob` / `\workspace` blocks, `%` cribs). The preamble stays verbatim — the file copy is the
only guarantee, so never paste or author a preamble. Naming and ID rules:
`references/format.md` §0 and `_claude/STRUCTURE.md` > File Naming. Verbatim Korean originals go through a
body-level `\ko{...}` (font mechanism — unwrapped Hangul renders blank). Figures follow the
subject's rule (extracted crops via `\includegraphics`, or TikZ / pgfplots). A sheet longer
than ~200 lines is written in chunks: an initial `Write`, then sequential `Edit` appends.

## 5. Build and check the render

```bash
python .claude/skills/drill/scripts/build_pdf.py <term>/<subject>/_claude/drills/<ID>_<Topic>.tex
```

The script runs `xelatex -no-pdf`, retries `miktex-dvipdfmx` until exit 0 **and** `%%EOF`,
copies lock-safely into `<term>/<subject>/drills/`, cleans its temp dir, and prints one
verdict line (`OK <pdf> (N pages, …)`) plus any `!` error lines. On `FAIL` read the log path
it prints; on `LOCKED` ask the user to close the viewer. Then eyeball 2–3 pages with `Read` and a
`pages` range (first read `_claude/guides/pdf_guide.md`). Check Korean, figures,
workspace, page count — **and compare the finished `.tex` and the PDF's problem sequence against
the §7-0 arrangement recorded at the check-in** (count, renumbering and rendering alone do not
pass this; an unresolved grouping decision is reported, not silently resolved).

## 6. Write back and commit

`_claude/STRUCTURE.md` > Memory Model, in the subject scope, state only: the unit-table row in
`topics/progress.md` (TeX path, page count, status — `references/format.md` §0); the sheet's entry
in the subject's own artifact home (the station reference named by its spine, or the spine itself
where it owns the inventory; the production log where the subject keeps one), and one pointer to
it from the session-state queue, not a second copy. The item groups live in the `.tex` META
block. Build attempts, timings and render checks go to the commit message. A built sheet is
produced, not consumed: the subject protocol records consumption in its own home when the study
happens. Commit the
`.tex` + the built PDF (a tracked build output in the subject-root output folder, built in
the task worktree — `references/build.md`) + memory (`git check-ignore -v` if unsure what is
tracked).

## Rebuild only

For a rebuild, read the subject's `MEMORY.md` + `MAP.md`, the matching `progress.md`
row and the subject's artifact-use/production rules, including any freeze or re-audit
constraints. Follow their dependencies before editing; a rebuild does not waive them.
Then edit the `.tex`, run the script, re-check the render and record the rebuild in the
subject's artifact home. Content or scope changes use the full drill boot above.
