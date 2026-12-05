"""Shared helpers for the offline regression tests: repo root, load-by-path, quiet calls,
hook calls and hook wiring."""
import contextlib
import importlib.util
import io
import json
import pathlib
import sys
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[3]


def load(rel_path, name):
    """Import a script by repository-relative path under a private module name."""
    spec = importlib.util.spec_from_file_location(name, ROOT / rel_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def quiet(fn, *args, **kwargs):
    """Call fn with stdout captured; returns (result, stdout). SystemExit -> ('EXIT', code)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            result = fn(*args, **kwargs)
        except SystemExit as exc:
            result = ("EXIT", exc.code)
    return result, buf.getvalue()


def call_hook(main, payload):
    """Call a hook's main() with `payload` on stdin -- JSON for any value but a string, which
    is sent as it is; returns (exit code, stdout, stderr)."""
    text = payload if isinstance(payload, str) else json.dumps(payload)
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.object(sys, "stdin", io.StringIO(text)), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main()
    return code, out.getvalue(), err.getvalue()


def wiring(script):
    """(event, matcher, command) for every hook in .claude/settings.json that runs `script`."""
    hooks = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    return [(event, rule.get("matcher"), hook.get("command", ""))
            for event, rules in hooks.items() for rule in rules
            for hook in rule.get("hooks", []) if script in hook.get("command", "")]


IS_WINDOWS = sys.platform == "win32"
