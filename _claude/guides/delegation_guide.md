# Agent delegation (subagents)

> Loaded by reference (`CLAUDE.md` > Sub-guides): read before an `Agent` call.

Claude decides what to delegate, writes the brief, verifies what comes back and owns the result: delegate labour, keep judgement, and treat an agent's output as a draft. When and how to delegate otherwise follows the harness's own agent guidance; the rules below are this workspace's own.

- **Model**: every `Agent` call names its `model` — `opus` unless a skill or brief names another alias; an unset model silently inherits the main-thread model. Enforcement: `require_agent_model.py` blocks a call without one. The `Workflow` tool is not available here: `.claude/settings.json` denies it (`_claude/management/topics/tooling.md` > Fixed context).
- **The brief carries the rules**: the default `general-purpose` executor starts with the `CLAUDE.md` files in its context, so every brief names it a delegated executor that runs no Rule 0 boot or check-in of its own, and gives the executor contract — do only what the brief says, in the files it names; edit only inside the task worktree and branch it names; list every file changed and what changed in it; flag uncertainty instead of deciding it silently; stage, commit or merge only where the brief says so. The brief names the rule homes each item needs.
- **Verification**: check an executor's edits against `git diff`. When two independent channels disagree, surface the discrepancy instead of picking one silently. An independent check that calls for agents uses real spawns.
- **Blank-slate prompts**: a panel, review or other independent-check prompt carries the material to judge, without the main thread's classifications, counts or conclusions.
- **Provenance**: an agent-produced artifact states in the artifact itself which engine produced which part and how far it was verified.
- **Main thread only**: tutoring dialogue and source-fidelity verification (whether a text matches its print or audio source).
