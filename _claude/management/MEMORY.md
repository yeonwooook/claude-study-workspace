# Management — Memory Index

> Mode M entry point and authoritative topic-loading table.
> Read this index first; classify the request before loading topic details.

## Key facts (always loaded)

- **User**: the workspace's owner, a student; background → `topics/profile.md`; current term and courses → `_claude/TERM.md`.
- **Values and aim**: the user's own statements → `topics/values.md` (routed to every session by `CLAUDE.md`).
- **Communication**: Korean conversation; the shared reply rules (terms, talking about
  workspace work) and the opening paragraph on role and pace come from a prompt mod installed in
  the owner's app (not included in this public copy; a subject protocol may set its own for its
  sessions). Files are written in English (`CLAUDE.md`). Background → `topics/profile.md`.
- **Decisions**: the user chooses study matters; code, working rules and Claude's own records are Claude's own call
  (`CLAUDE.md` > Ownership). A structural change is explained from layout to rules to workflow,
  using the simplest adequate design. Details → `topics/profile.md`.

## Request routing

Classify from the request: a specific rule question, repository/tooling investigation, maintenance
or environment setup. Load every matching row below; combine
conditions for mixed requests and reassess when the task changes. A bare M opener loads this
index until a target is supplied. A narrow rule question reads its owning rule/guide through
`CLAUDE.md` without expanding into unrelated management topics.

The table routes context; operation-specific guides still load through `CLAUDE.md` > Sub-guides.
The story of a rule change is in the commit log of the rule's file; a topic keeps the current
state and the observations behind it.

## Topics

| file | contents | load |
|---|---|---|
| `topics/profile.md` | communication, decision-making and language background | on demand (preference interpretation or changes) |
| `topics/values.md` | the user's values and aim in the user's own statements, what was Claude's wording and not the user's, what is not said, how a session uses it | on demand (work that touches direction: career, what to study and why, a large choice or motivation) |
| `topics/role.md` | management responsibilities and memory-review boundary | on demand (management scope, guide maintenance or memory review) |
| `topics/repository.md` | the state behind the Git rules: GitHub server settings, checks and review, task-worktree and sync observations, build-output tracking | on demand (repository or tooling investigations, GitHub work) |
| `topics/tooling.md` | hook architecture, skill listing, user-level settings, agent tooling and other local setup observations | on demand (hook architecture, runtime setup or local environment troubleshooting) |
