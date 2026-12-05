# MAP — scope pointers (per-subject detail maps carry the real pointers and load at scope boot)

> Instance pointers, not schema — schema/layout rules live in `_claude/STRUCTURE.md`.
> Follow the pointer for the scope you are working in and read ONLY that scope's map/index.
> Keep this file TINY and ACCURATE (a stale pointer misroutes). Per-subject maps load at scope
> boot via the `always` row in each subject's `MEMORY.md`; this root file is the cross-scope index.
> Per-subject detail maps: `<subject>/_claude/MAP.md` — every subject has one (create with new subjects).

- **<subject> / <subject> / … (current term <term>)** -> `<term>/<subject>/_claude/MAP.md`
- term state (current term, class start date, subjects) -> `_claude/TERM.md`
- guides (mode workflows) -> `_claude/guides/`
- Git task worktrees / PR handoff -> `_claude/guides/git_guide.md` | PR template -> `.github/` | pre-push checks -> `_claude/scripts/run_checks.py`, `push_hooks.py`
- management memory -> `_claude/management/MEMORY.md`
- archived terms -> `archive/<term>/<subject>/_claude/MAP.md` (one line per archived term, added at term end)
- agent usage -> `_claude/guides/delegation_guide.md`
- drill production (`/drill` skill: procedure + format/build references + `scripts/build_pdf.py` + the drill template) -> `.claude/skills/drill/`
- exam-setting analysis, every subject (`/examanalysis` skill: the direction — what the analysis looks at, what it is not, what Claude may ask during the recall; per-exam recall records live in each subject's `_claude/sources/exams/`) -> `.claude/skills/examanalysis/`
- scripts / hooks -> `_claude/scripts/` (wiring: `.claude/settings.json`)
