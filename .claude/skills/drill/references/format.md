# Drill Format Reference — `/drill` skill, `references/format.md`

> **Precedence**: the subject's session protocol (its `topics/study-system.md`, spine / plan, unit table) outranks every strategy rule here — type taxonomy (§1, §4–§6), problem counts, selection, the inside-group ordering of §7-1/§7-2, and Source Priority. These bind in every subject: §0 (ID scheme + unit-table row), Output Language, §7-0 (the default arrangement and its brief/verify duty; a subject's own grouping or order outranks the default layers), §8 (template copy + Korean wrapping), §9 (checklist) and §10 (agent limits). The template is `assets/sample_drill.tex`; the build recipe is `scripts/build_pdf.py` (`references/build.md`). Mark numbers cited below refer to this file's git history.

> Converts user-named drill units (TOPICs) into **conceptual drills**, **problem-bank drills**, or **hybrid sets**.
>
> Drill type is determined by topic's exam slot and learning bottleneck — not by asking the user "concept or problem bank?"

## Output Language

**All drill content is written in English** by default. This includes solutions, explanations, answer keywords, meta sections, and any problem text that is synthesized or a generated variant.

Korean retained only for:
- Professor exam-vocabulary terms (the allowlist the subject's own memory holds, extended only on explicit user instruction) and load-bearing quoted wording — verbatim ORIGINAL problem text is the next bullet, not this one
- **Verbatim Korean problem text that has an existing Korean original** — 기출 (past exams), lecture-slide problems, textbook 연습문제 — wrapped in `\ko{...}` (set 2026-06-22). Rationale: the exam is written in Korean, so practicing on the verbatim Korean problem is truer than an English paraphrase. **Only verbatim originals qualify**; a synthesized or generated-variant problem (no Korean original) stays English. The `\ko` macro is defined at **body level** (like `\src`): `\newcommand{\ko}[1]{{\kfont #1}}` — uses the template's `\kfont` (SourceHanSerifKR, CIDFontType0, build-safe). `\ko{...}` wrapping is REQUIRED as a font mechanism — the Latin Modern main font has no Hangul glyphs, so un-wrapped Korean renders blank in the PDF. Solutions are still authored (English by default) — do **not** paste a publisher's worked solution verbatim.

Technical terms use standard English (e.g., "Mohr's circle", "Reynolds number", "boundary layer") — not Korean transliterations.

---

## Source Priority

Inside a subject session the subject's protocol fixes the **source pool** first — a spine's source labels, a unit table's assigned sets, a catalog — and a sheet draws from that pool only (a thin station is reported, not padded from the textbook). The order below applies only where the subject is silent: when sources disagree, **textbook → lecture slides → lecture transcript**. The subject's exam context overrides this order where it fixes the exam's source (e.g. a textbook-verbatim exam): it lives in the exam file named in the subject's `MEMORY.md` topics table — do NOT assume a file named `exam.md` exists. (Moved here from CLAUDE.md 2026-09-02.)

---

## 0. Topic Input (unit table)

Drill topics are **named by the user** — the `/drill <subject> <target>` arguments carry the
target (SKILL.md step 0). The A0 topic-selection mode and the `candidates.md` layer were
retired 2026-07-17 with Mode A; the per-unit production record lives in the
subject's **`topics/progress.md` unit table**, which this guide owns.

- **Unit-table row**: `ID | Topic | Section scope | Status | Output path | Notes`; statuses =
  **Queued / In progress / Complete** (no Hold/Excluded — any listed unit is eligible). Output
  path = the TeX source path (the PDF is the tracked build beside it, §2); Notes = page count plus
  what a study session needs to pick the sheet up, never the item list (the `.tex` META block
  holds it) nor build telemetry (commit message). Status keeps the meaning the subject's unit
  table gives it (this guide's default is production status); a build alone never advances it,
  because producing a sheet is not consuming it — consumption is the subject protocol's state,
  recorded where that protocol says.
- **ID scheme**: textbook section number (`5.10`, `6.7`) or a `<sec>-<slug>` unit ID; additional
  outputs within the same unit take a semantic suffix (`5.10-drill`). This unit ID is the
  `TOPIC-ID` used in file basenames and drill Meta blocks (§§2–6).
- A user-named target is matched to an existing unit-table row if one fits; an ad-hoc target
  without a table row is fine — add the row when the output lands.
- Sequential requests ("다음 유닛") resolve in unit-table order (vacation prep: `topics/prep-plan.md`
  sequences the same units by week).
- Each output includes: unit ID, topic name, exam signals used, source materials, output type.

Do not auto-set status to Complete after one drill. Add output path to the unit-table row /
evidence log. Set Complete only when all planned outputs for that unit are done.

---

## 0-1. Exam Signal & Drill Gate

Check exam signal before choosing drill type.

| Grade | Signal | Drill action |
|---|---|---|
| 1. Strongest | Professor: "this will be on the exam", "you need to memorize this", "obviously this comes up" | Immediate candidate |
| 2. Strong | Extended explanation of key formula/diagram/comparison in single session | Immediate candidate |
| 3. Answer keyword | PPT red text, bold, box | Conceptual answer-keyword candidate |
| 4. Comparison structure | Two cases side-by-side in figure/table | Conceptual comparison/judgment candidate |
| 5. Example/reference | PPT example, assignment values, textbook problem | Problem-bank variation candidate |

Gate rules:
- Grade 1–2: strong drill candidate.
- Grade 3–4: check conceptual drill value first.
- Grade 5: use as problem-bank drill only when example ties to actual exam signal.
- Strong signal but no repetitive skeleton → drill-unsuitable (§1): report it at the pre-execution check-in and let the user choose.
- Each question gets a source log noting which signal it maps to.

**Grade ↔ Tier mapping** (legacy cross-reference to the archived A0 guide's §2-3 exam-signal tiers — not included in this public copy):
- Grade 1–2 ≈ Tier 1 (top priority, immediate production)
- Grade 3–4 ≈ Tier 2 (conditional)
- Grade 5 ≈ Tier 3 (problem-bank only)

---

## 1. Drill Type Classification

Record classification briefly in output file.

| Type | When to use | Typical output |
|---|---|---|
| Conceptual drill | Definitions, conditions, comparison axes, mechanisms, answer keywords need repetition | 8–10 short-answer/comparison items + scoring keywords |
| Problem-bank drill | Formula application, numerical calculation, assignment variation, hand-solve space needed | PDF worksheet, calculation drill, solutions |
| Hybrid set | Both concept discrimination and calculation automation are exam bottlenecks | Conceptual check/drill + problem-bank drill, same TOPIC-ID, separate files |
| Drill-unsuitable | No repetitive skeleton for 8+ iterations, or weak exam signal | No sheet by default: report it at the pre-execution check-in (`SKILL.md` step 3) with the options — teach it in the study session, or review existing outputs — and let the user choose |

Classification criteria:
- "Know once and done" definition → drill-unsuitable (table above), not a drill.
- "Change conditions, same procedure" formula → problem-bank drill.
- "Confuse comparison axes/exceptions/keywords" → conceptual drill.
- "Must discriminate concept before choosing formula" → hybrid.
- If the unit table's notes have hints (problem-bank drill priority, concept drill, both, short concept check), follow them.

Current-term examples (2-2):
- Stress transformation / Mohr's circle (solidmech1): hybrid (concept + calculation).
- Axial elongation of stepped/multi-segment bars (solidmech1): problem-bank (same procedure, varied geometry).
- Manometry / hydrostatic force on plane surfaces (fluids1): problem-bank + short concept check.
- Continuum hypothesis / no-slip condition explanation (fluids1): conceptual drill, or drill-unsuitable (table above).

---

## 2. Storage

See **`_claude/STRUCTURE.md` > File Storage** for all paths. Summary:

- TeX source → `<term>/<subject>/_claude/drills/<TOPIC-ID>_<topic>.tex`
- PDF output → `<term>/<subject>/drills/<TOPIC-ID>_<topic>.pdf` (same basename as the tex source — no subject/type tokens, per `_claude/STRUCTURE.md` > File Naming)

All drill types (conceptual, problem-bank, hybrid) go in the same folder. TeX source is git-tracked (source of truth); the built PDF is a tracked build output, committed together with its source (`references/build.md`).

---

## 3. Minimum Output Requirements

Every drill file must contain:

```text
## 0. Meta
- TOPIC-ID
- Topic
- Output type: conceptual / problem-bank / hybrid component
- Exam signals used
- Source materials

## 1. Drill Type Classification
- Why this type fits
- Why other types were excluded

## 2. Repetitive Skeleton
- The judgment or procedure learner must repeat per question

## 3. Problems

## 4. Answers & Explanations
- Required answer keywords or calculation steps

## 5. Per-Question Evidence Log
| # | Signal grade | Source | Mapping reason |
```

Do not mix different exam slots in one file. If combining multiple TOPICs, mark `Combined Review` on first page and list all included TOPIC-IDs.

---

## 4. Conceptual Drill Rules

A conceptual drill is **not** a summary quiz — it repeats the **same judgment 8–10 times** with variations.

Good fits:
- Definition vs condition discrimination
- Two-case comparison axis
- Answer keywords directly linked to slide/lecture emphasis
- Qualitative mechanism that must be verbally reconstructed

Writing rules:
- 8–10 questions standard.
- First 1–2 may be warm-up term checks.
- Remaining questions: must be variations of the **same judgment procedure**.
- Mix short-answer/comparison/description, but same core procedure repeated.
- Answers: include required keywords + common wrong answers (not just correct/incorrect).
- If 2+ distinct procedures exist, split into separate files by sub-topic.

Bad fits:
- One-time memorization definitions
- Comprehensive quiz testing different concepts per question
- Calculation-core topic with no solve space

---

## 5. Problem-Bank Drill Rules

Hand-solve PDF worksheets. Includes calculation, diagrams, assignment variations, solution sets.

### 5-1. PDF Types

**Default for "make me problems" / "문제 만들어" = Type F**. Switch only when the user specifies an original-collection extraction, worksheet, school-assignment format, or submission PDF.

| Type | Purpose |
|---|---|
| A | Homework submission solution PDF |
| B | Blank-workspace worksheet PDF |
| C | Page extraction from source PDF (exam-scope problems only) |
| D | School assignment format reproduction PDF |
| E | Formula-focused exam prep summary PDF |
| F | Single-concept repeated-solve drill PDF |

### 5-2. Type F Rules

- One solve type per PDF.
- 8–10 problems standard (minimum 6).
- All problems solvable by the **same procedure**.
- Vary only: values, angles, conditions, units, judgment criteria.
- Free-response format. Multiple-choice only on explicit user request.
- **Interleave layout**: problem → `\workspace` → solution → next problem. Never batch solutions at end.

Good problem-bank candidates (current-term examples):
- Axial elongation `δ = Σ P_i L_i / (A_i E_i)` — stepped / multi-segment bars (solidmech1)
- Torsion `τ = Tρ/I_p` + power–torque conversion (solidmech1)
- Manometer pressure chains `p = p_0 + Σ ρgh` (fluids1)
- Hydrostatic force magnitude + center of pressure on a plane surface (fluids1)

Low drill value:
- Single-constant multiply (1-step, no judgment)
- Only numbers change, zero new decisions per problem
- Qualitative concept forced into calculation form

---

## 6. Hybrid Set Rules

Use when one TOPIC has both concept bottleneck and solve bottleneck.

Recommended sequence:

1. **Concept check or conceptual drill**: terms, conditions, comparison axes, formula selection criteria
2. **Problem-bank drill**: same TOPIC-ID calculation/solve procedure as TeX source + local PDF
3. **Unit-table update**: the row's output path is the TeX source path; the PDF is the tracked
   build output beside it (§2) and needs no second path

Never mix both in one file. All drill TeX sources go in `_claude/drills/`. Local PDF → `drills/` under subject in semester folder. Cross-reference partner file in title and meta.

- Short 4–6 question pre-check → store in `drills/`, note "pre-check" in meta
- Full 8–10 question repeated procedure → store in `drills/`, note "full drill" in meta

---

## 7. Problem Ordering (Self-Study Sequence)

For any drill with **5+ problems**, order them in two layers. Applies to conceptual, problem-bank, and hybrid drills alike.

### 7-0. Groups first — form and composition of the analysed object (user ruling 2026-09-05)

**Layer 1 — grouping.** Group the problems by the **form and composition of the analysed object**: its basic shape, its internal make-up, and how its parts join. Problems whose object has the same form and composition sit together; support, load or boundary conditions do NOT split a group (user check 2026-09-05: fixed-fixed and free-end shafts of the same form belong together). **Group order**: base form → variants of the form → changes in composition or joining (stepped, built-up, multi-material) → problems that compare forms. Group names are OUTCOMES of applying this rule to the actual items — name them in the brief, never as fixed vocabulary; source labels (lecture / homework / textbook / exam) never set the order.

**Layer 2 — inside a group**: the subject's own rule where its protocol defines one (e.g., solidmech1's solution-method axis, its `topics/materials.md` > Sheet order), otherwise §7-1/§7-2 (dependency tier first, difficulty within tier second).

**A subject's own grouping or order**: where a subject's protocol defines its own grouping of the problems or its own group order, that rule takes precedence over the default layers above, and the brief and verification below record and check the arrangement it produces.

Domain-neutral by construction — test-applied 2026-09-05 to torsion (solid shaft · hollow tube · rectangular thin-walled tube · length-varying section · composite shaft · hollow-vs-solid comparison), bending stress (solid → hollow → flanged → varying → composite → comparison) and axial members (single bar → tube → stepped/tapered → series → parallel → comparison). Supersedes source-label order; the solidmech1 08-27 theme-first ruling is this rule's ancestor (Mark 11).

**Brief and verify against the arrangement (same ruling, carried in from a review comment)**: before briefing an executor, apply this section to the ACTUAL items and write the group membership, each group's shared feature and the reason for the sequence into the brief — reconcile a stale item list with the rule first. At verification (§9), compare the finished source and the rendered PDF against that concrete arrangement; a preserved problem count, correct renumbering, source/PDF order match or clean rendering does not establish it. Record unresolved grouping or sequencing decisions explicitly; an existing list's order or its source labels are never evidence of user approval.

### 7-1. Tier definition (layer 2 default)

A tier is a group of problems sharing the same conceptual prerequisites. Problem B depends on A if B's solution explicitly uses a result, formula, or method that A introduces or derives.

### 7-2. Rules

1. **Dependency precedence**: if B uses a result derived in A, A must come before B. Non-negotiable.
2. **Within-tier difficulty**: when problems share the same prerequisite level (none depends on another), order from simplest to most complex.
3. **Slide / textbook order ≠ self-study order**: source material often introduces a hard concept early as motivation, then drills simpler cases. Self-study from zero benefits from the inverse — canonical/simplest cases first, generalizations later.
4. **Lecture vs HW mixing allowed**: pedagogical tier outranks problem source. A simple HW problem can precede a hard Lecture problem when it sits in an earlier tier.
5. **Topic-block separation outranks mixing-by-difficulty**: if a drill spans two fundamentally different methods (e.g., an energy-method block vs an equilibrium-method block for the same chapter), keep them as separate blocks in dependency order. Method-switching every problem hurts learning more than the difficulty gain.
6. **Tier 0 = "no integration / no prior result" warmups**: include 1–2 inspection-only or trivial-symmetry problems at the start if they exist in the source material. They anchor the concept before formal mechanics.
7. **Extension/twist problems are parent-adjacent** (user decision 2026-07-03): a Tier-2 problem — one that extends a specific base problem's skeleton by one step — is placed **immediately after the problem it extends**, not deferred to a tier tail at the end of its type group. Fine-grained skill similarity is the primary sort key; the twist rides right behind its parent so the connection is fresh when it is met. (Example: a one-step twist of a base problem rides immediately after that base problem, before the drill moves on to the next skill group.) Supersedes the "all Tier-1 first within the group, Tier-2 shared tail" layout (2026-07-02).

### 7-3. When to apply

Apply when:
- Building a new drill (Type F or hybrid) with multiple problems.
- Restructuring an existing drill that follows source-material order, when the user is doing self-study.

Skip when:
- Drill is single-concept repeated-solve with no inter-problem dependencies (pure "change numbers" practice).
- User explicitly requests a different order (e.g., exam-format reproduction, alphabetical by code, original textbook sequence for assignment submission).

### 7-4. Implementation tool

For existing drills, use the reorder script — it preserves the preamble verbatim by construction, avoiding the regression class where wholesale rewrites silently revert recent macro/preamble work:

```
python _claude/scripts/reorder_drill.py <tex_file> "comma,separated,old,numbers"
```

The mapping argument is a permutation of `1..N` listing the **OLD** problem numbers in the **NEW** order. Example: `"5,7,1,2,3"` means new P1 = old P5, new P2 = old P7, new P3 = old P1, etc.

Script behavior:
- Parses each `% Pn: ...` section header + `\prob{n}{` pair. Two `\prob` header styles auto-detected (2026-07-02 update): the legacy fenced `% ===` header and the current single-line `% Pn: topic` header (optionally with a `% ----` separator above and extra `%` comment lines between header and `\prob`).
- Rearranges blocks per the mapping, renumbers `\prob{N}` labels, updates section comments with `(was Pn)` annotation when changed.
- Leaves preamble, macros, header comments above the first `% Pn:` block, and `\end{document}` untouched.
- Refuses a source with a duplicated `\examhdr` label or `% Pn` header number and writes nothing (2026-09-07): the file is edited in place, and a duplicate used to overwrite the earlier block silently (examhdr) or die with a traceback (fenced).
- CAVEAT (single-line format): free-standing group/tier banner comments between problems travel with the PRECEDING block — review and fix banners after any reorder.

For new drills, just author problems in the intended self-study order from the start.

### 7-5. Example

Canonical worked case: an archived 23-problem Centroid drill (its record is not included in this
public copy). Lesson (still binding): anchor the concept
first (Tier 0 by inspection), escalate method complexity, place applications last.

---

## 8. Local PDF Build

Build = `python .claude/skills/drill/scripts/build_pdf.py <tex>` (temp build dir, `xelatex -no-pdf`, `miktex-dvipdfmx` retried until exit 0 + `%%EOF`, lock-safe copy, cleanup). Background, fallback recipe, font rules: `references/build.md`.

### Template — BINDING for every new drill (Mark 6)

A new drill `.tex` is created by **file-copying** the template, never by authoring or pasting a preamble:

1. `cp .claude/skills/drill/assets/sample_drill.tex <target>.tex` (disk copy — the preamble costs zero output tokens).
2. Edit **content only**: the `\fancyhead[L]` header line, the `\graphicspath` line (uncomment for figure drills), the title block, and the `\prob`/`\workspace`/`\sol`/`\ans` bodies. Everything else in the preamble stays verbatim.
3. Worked-solution / exam sets are NOT exempt: the solution still goes after `\workspace` via `\sol` (next page). An IT block is content — write it inline inside the `\sol` body (`\textbf{[IT]}` + `verbatim`); do not define macros for it.

Prohibited: custom preambles, copying an older drill's preamble, and "set consistency" as a reason to deviate — the pre-2026-06-12 drill preambles (V/G final set, A1–A7 etc.) are **frozen legacy, not precedent**. If the template genuinely cannot express something, stop and ask the user; the fix is a template patch, not a per-drill fork.

The pre-execution check-in for a drill build names the output format: "format: template (sample_drill)". The file copy is the only guarantee — never author or paste a preamble.

Key macros:

```text
\prob{N}{problem text}    — problem header + body (auto \clearpage between problems; stores N in \probnum)
\workspace{mm}            — hand-solve box (top rule + "Workspace" label, open bottom)
\sol                      — \clearpage + "Solution to Problem N" header (reads \probnum)
\ans{content}             — final answer box
\kw{Korean text}          — render an allowlisted Korean exam term via the CJK font (SourceHanSerifKR)
\ko{Korean text}          — verbatim Korean ORIGINAL (기출/slide/교재 연습문제); define at BODY level: \newcommand{\ko}[1]{{\kfont #1}} (see Output Language)
```

Layout: problem page (problem body + workspace box) → solution page ("Solution to Problem N" + solution body) → next problem page → …  Each problem and its solution occupy two consecutive pages, alternating throughout the PDF. Font: **Latin Modern** (body/headers — real bold/italic, no CID-TrueType embedding); `\kw{...}` → SourceHanSerifKR for the few allowlisted Korean exam terms; LaTeX default (math). **Do NOT set H2MJSM as the drill main font** — it embeds many CID subsets and triggers the intermittent `miktex-dvipdfmx` crash (root cause + build recipe: `references/build.md` §3.1). (Legacy/archived passages use H2MJSM for their Korean body — rebuilds only.)

### Graphs & plots

**`pgfplots` is the default tool for any graph drawn in a drill** (function plots, parametric curves, freehand-style sketches). It is loaded in the template unconditionally (parallel to `graphicx`), so no package edit is needed — do **not** add a separate plotting package or a per-drill preamble line.

Draw inside the problem or `\sol` body with a `tikzpicture`/`axis` environment; parametric curves take `({x(t)},{y(t)})`:

```latex
\begin{tikzpicture}
  \begin{axis}[axis lines=middle, xlabel=$x$, ylabel=$y$]
    \addplot[domain=0:3, samples=100] ({t^2}, {t^3-9*t});
  \end{axis}
\end{tikzpicture}
```

Textbook figure *images* (not drawn graphs) still use the `\graphicspath` line + `\includegraphics` — unchanged.

### Format Rules

- No cover page.
- A4 single-column default.
- `\workspace` immediately after each problem for hand-solve space.
- Accurate subscripts, superscripts, Greek letters.
- Type C (page extraction): no added text.

---

## 9. Verification Checklist

Before output:

- [ ] Matches a unit in the subject's `topics/progress.md` unit table (or is a user-named ad-hoc target — add its table row with the output)
- [ ] Type classification recorded in file
- [ ] Each question maps to actual exam signal or source evidence
- [ ] Conceptual: repeats same judgment procedure
- [ ] Problem-bank: same solve procedure throughout
- [ ] Hybrid: two outputs not mixed in one file
- [ ] **Problems ordered per §7** — §7-0 form-and-composition groups first (base → variants → composition changes → comparisons) unless the subject's protocol sets its own grouping or order, then the subject ladder or dependency tier / difficulty inside each group (skip if drill has <5 problems or single-concept repeated-solve)
- [ ] **Arrangement verified against the brief (§7-0)** — the brief's recorded groups, shared features and sequence reason compared with the finished `.tex` and the rendered PDF; count / renumbering / render checks alone do not pass this item; unresolved grouping decisions recorded
- [ ] **Preamble = `sample_drill.tex` verbatim** — file was created by copying the template; only the marked header/title/graphicspath lines differ (§8, Mark 6)
- [ ] Built with `scripts/build_pdf.py` (temp build dir cleaned by the script; verdict line shows the page count)
- [ ] PDF: page count, Korean text, formulas, solve space verified

---

## 10. Agent Usage

Choose direct or delegated production (`_claude/guides/delegation_guide.md`). The main thread selects the target, verifies the draft against the sources (source fidelity stays with the main thread) and owns the result. When delegated, an Opus executor (`model: opus`) authors the content, assembles the `.tex` from the template and builds the PDF (`references/build.md`). Its brief carries the subject context the spawn does not hold: exam intel, learner model, spine or plan, the professor's tendencies, and the source pool the subject's protocol fixes.

Use review subagents only when:
- User explicitly requests subagent/parallel/deep review.
- Exam signals conflict and type classification is ambiguous.
- 3+ repetitive skeletons compete within one TOPIC.

Max 2 review roles:
- **Exam signal-evidence reviewer**: verify questions map to real exam signals
- **Drill type reviewer**: verify type classification and repetitive skeleton

Where deeper checking is warranted: a blind re-solve of each problem without the answer key, compared with the key, every mismatch fixed before the sheet ships; and a review of the whole set that cuts low-yield or redundant items.

The selected writer integrates and writes the file; the main thread verifies the built PDF and the diff before the unit closes.

---

## 11. Legacy Compatibility

Former `concept_drill_guide.md` and `problem_bank_drill_guide.md` were merged into this document (2026-05) and deleted; `_claude/guides/drill_guide.md` and `_claude/guides/references/build.md` moved into this skill 2026-09-02 (`references/format.md`, `references/build.md`). Old references in memory/docs point here.
