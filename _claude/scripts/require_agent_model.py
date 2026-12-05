#!/usr/bin/env python3
"""Claude Code PreToolUse hook: every Agent spawn sets `model` explicitly.

Backing rule: _claude/guides/delegation_guide.md (Model) -- the model is named on
every call and chosen per task (`opus` unless a skill or brief names another alias), so this
hook judges only the value's presence, never the value. An Agent call without `model` silently
inherits the main-thread model -- incident 2026-07-26: a transcription subagent ran on the
main-thread model. Block = exit 2 + stderr; fail-open on any parse error (exit 0).

The Workflow tool, whose agent() calls this hook could not see, is denied in
.claude/settings.json.
"""
import json
import sys

try:
    payload = json.load(sys.stdin)
    tool_input = payload.get("tool_input") or {}
    model = tool_input.get("model")
    if isinstance(model, str) and model.strip():
        sys.exit(0)
    sys.stderr.write(
        "[require-agent-model] Agent spawn blocked: no explicit `model` parameter "
        "(_claude/guides/delegation_guide.md). An unset model silently inherits the main-thread model. Re-issue the "
        "call with the model the task calls for (`opus` unless a skill or brief names another).\n"
    )
    sys.exit(2)
except Exception:  # fail open; the SystemExit above is not an Exception and passes through
    sys.exit(0)
