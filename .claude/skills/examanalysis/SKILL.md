---
name: examanalysis
description: 'Exam-setting analysis (출제분석) of one subject''s exam, from the user''s recall right after the exam or from a paper on file — read the paper as a product: which written artifact each item was made from and how, what each item measures, what principles the whole paper follows, which preparation decisions left items uncovered, and what that changes for the next exam of the same professor. Use when the user says they will recall an exam''s problems and wants them analysed, or asks how an exam was set ("출제분석", "시험 복기", "기억나는 문제 복기할게", "어떻게 출제됐는지 분석해줘", "문제 유형 분석") — runs inside that subject''s study session (/examanalysis <subject> [exam]).'
argument-hint: "[subject] [exam]"
arguments: subject exam
---

# /examanalysis — exam-setting analysis: the direction

Exam-setting analysis is **not a mode**. This skill is a tool the subject's study session uses —
invoked by the user (`/examanalysis ...`) or by Claude on a chat request (a chat request still
passes CLAUDE.md Rule 0: subject confirmed, step-5 conflict check, then the skill runs inside that
subject's session). The subject's
memory supplies the exam's context, the prior papers, the preparation record and the record
homes; **this file sets the direction** — what the analysis is for, what it looks at, what it
is not, and what Claude may ask while the user recalls. It applies to every subject.
`_claude/guides/git_guide.md` applies unchanged.

## 0. Arguments

Form: `/examanalysis <subject> [exam]`. This call: subject = [$subject], exam = [$exam]
(`[]` = not given). The subject is a subject folder named in `_claude/TERM.md`, or
`archive/<term>/<subject>` for an archived one; the exam names the paper (`midterm` / `final`,
plus the term when it is not the current one, or a paper on file in the subject's exam bank).
When the exam is not given and the subject's memory shows exactly one exam just taken, use it
and say so in one clause as the analysis opens. If the subject is missing or the exam is ambiguous, ask
**one** question and stop. Never infer the subject from folder or Drive contents.

## 1. Purpose

The object is **the paper as a product**: how its items were made from the course's written
artifacts and what they make the solver do, what principles the whole paper follows, where the
preparation matched it and where it did not, and what that changes for the next exam of the
same professor. The user studies to understand, not to recognise; the analysis serves that by
exposing how items are generated, so that the next preparation covers the corpus the way the
generator does.

## 2. What the analysis looks at

1. **Source and transformation** — for every item, the written artifact it was made from (a
   notes page or section, a deck page, a handout problem, an exercise sheet, a homework
   problem, a code cell) and the transformation that made it: a definition turned into an
   item; a worked example re-executed on a changed setup to a named step; a derivation asked
   for its result or for one of its steps; a written line applied to an instance the corpus
   does not hold; an algorithm turned into code (the professor's own cell, or code never
   shown); a handout example reproduced; an example shown "for motivation" asked for its
   constants or its error order. Each mapping is verified against the artifact (Read Before
   Describing); a mapping inferred from the shorthand alone is marked as such.
2. **Measurement** — what the item makes the solver do: recall a definition or a boxed result,
   judge statements, execute a procedure with a calculator, give a derivation's result or one
   of its steps, transfer a written line to a new instance, write or complete code, use the
   programming language's own idioms, count or estimate — counted over the paper.
3. **Design** — coverage against teaching time, with the professor's range statement read
   literally (a tooling handout, a motivation example, an introductory lecture's definitions
   are in the corpus unless excluded in writing); layering (a derivation as result and step,
   an algorithm as hand run and code, a set piece as the same setup asked for one quantity);
   transfer; how the distractors were built (edits of the right answer — a sign, an index, a
   coefficient, a power, a grouping, a dropped factor, a bound shifted — and the "none of the
   above" policy, including whether it was live); the format constants across the professor's
   papers and what changed from the prior papers on record; where the paper discriminates (one
   killer item, or breadth × precision under time).
4. **Generation source** — whether content the professor only *said* got items, and whether
   content they *wrote* but played down got items; the reading of what generated the paper.
5. **Preparation audit** — which recorded preparation decisions (a unit not built, a block
   read as the next exam's material, a source class excluded, an item type not drilled, a
   lecture treated as tooling only) left which items uncovered, and which artifacts covered
   the rest. Decisions, not effort.
6. **Implications** — preparation rules for the next exam of the same professor, each naming
   its evidence items: what the corpus is, what item types each artifact class yields, the
   format to drill against, the decisions to reverse. No predicted numbers, functions or
   setups.

## 3. What it is not

- **Reused-number matching.** Whether an item's function, numbers, bracket, initial guess or
  system was the lecture example's is no part of the analysis: the user's learning does not
  aim at recognising reused numbers, and the question spends the user's recall on nothing. An
  item is mapped by its content and transformation, not by its numbers.
- **The user's difficulty.** Which items or blocks the user found hard measures the
  preparation, which the audit already reads from the record; asking it adds nothing and
  signals that the purpose was misread.
- **Scoring.** No estimate of the user's result unless the user asks for one.
- **Value questions.** Claude never asks the user for numbers, functions, option texts or
  answers to reconstruct an item; the recall is the user's, in the user's shorthand, and the
  analysis works from what the shorthand shows plus the structural clarifications below.

## 4. How the recall is taken

- **The user leads.** Items arrive as one list or one per message, in shorthand (an item may
  be two words). Claude reads each line, proposes a reading, and moves on.
- **Format facts first** — one question if the list does not already show them: the number of
  items, the time, the option scheme (how many options; whether one is "none of the above" and
  on which items; single answer or select-all), the language, whether code appeared printed.
- **Clarifications are structural, in one batch, each a proposed reading with a yes/no**: what
  the item tested; what the options varied in; whether a stem was symbolic or numeric; whether
  an item was a step of a derivation or its result; whether two items on the same method used
  different setups (that they differed is structural; which setups is not).
- **Never a value question**: not which function, which initial guess, which increment, which
  bracket, which system, which number came out, what the option texts were.
- **Unrecalled stays unrecalled.** An item the user cannot recall keeps what is known and is
  marked unrecalled; do not press, do not list it as an open question at the end.
- **A correction of direction ends that line of questioning.** When the user says a question
  misses the point, drop it entirely, say in one line what changes, and re-derive from what was
  already given. Do not re-ask a narrower version of the same question.

## 5. Baseline, result and record

- **Baseline**: everything the subject keeps on the professor's prior papers (its exam file,
  the exam bank in `_claude/sources/exams/`, student-review transcripts and their syntheses,
  the first-hand records of the same professor's other papers) and the preparation record
  (`topics/progress.md`, the mock and drill sources). A ruling that restricted the **sources
  of a mock or drill** restricts drill production only, not this comparison; say so in one line when the
  comparison opens and such a ruling is on file.
- **Result**: in chat, Korean sentences with English terms — the source map, the measurement
  counts, the design principles with their evidence items, the audit and the implications.
  No re-solving of items; where the user says an item was not understood, one or two lines on
  what it asked about and where it is in the notes.
- **Record**: the subject's memory rules (`_claude/STRUCTURE.md` > Memory Model): the recall as
  `<term>/<subject>/_claude/sources/exams/<exam>_<term>.md`, a first-hand entry in the subject's exam
  file in that file's own shape, the preparation record retired in `topics/progress.md`, the
  index pointers; `_claude/guides/git_guide.md` for the commit and PR. The skill call authorizes the
  analysis and the record.
- **A blind check of the generation-source reading** (a separate fresh session that has not
  seen the recall generates a paper from the written corpus alone, and the two papers are
  compared by source and transformation, not by numbers) runs only on the user's go-ahead,
  never in the session that holds the recall.

## 6. Pitfalls — each is a rule above

- A value question: which function, which initial guess, which bracket, which setup, which
  number (§3, §4).
- Asking which block or item felt hardest (§3).
- Reporting that an item reused a lecture example's numbers as a finding (§3).
- Re-asking a narrower version of a question the user has just rejected (§4).
- Reading a ruling that restricted a mock's sources as a ban on the comparison baseline (§5).
- Leaving unrecalled items as open questions at the end (§4).
- Reading the professor's range statement narrower than written — treating motivation examples
  or tooling handouts as outside the corpus (§2).
- Turning the direction into a procedure: formats, taxonomies and experiment protocols are
  not what this skill is for; the subject's memory and the Memory Model hold the record
  shapes, and the analysis itself is judgment against the written corpus.
