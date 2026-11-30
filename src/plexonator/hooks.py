"""The Claude Code hook and its installer. Standard library only: it runs on every agent event."""
import json
import re
import shlex
import shutil
import sys
import time
from pathlib import Path

from . import config
from .config import save_json

# Claude Code runs `plexonator.py --hook` on these events with a JSON description on stdin.
# We only remember the last one per session; the dashboard turns it into a status.
HOOK_EVENTS = {"UserPromptSubmit": "working", "PostToolUse": "working", "PostToolUseFailure": "working",
               "PermissionDenied": "working", "ElicitationResult": "working",
               "PermissionRequest": "needs", "Elicitation": "needs", "Notification": None,
               "Stop": "done", "SessionEnd": None}


def hook_state(d):
    """needs / working / done for one hook event, or None when it says nothing new."""
    event = d.get("hook_event_name")
    if event == "Notification":  # also fires for "waiting for input", which Stop already covered
        asks = d.get("notification_type") in ("permission_prompt", "elicitation_dialog")
        return "needs" if asks or "permission" in str(d.get("message", "")).lower() else None
    return HOOK_EVENTS.get(event)


def hook(stream):
    try:
        d = json.load(stream)
        path = config.STATE / (re.sub(r"[^A-Za-z0-9_-]", "", str(d["session_id"])) + ".json")  # it becomes a file name
        if d.get("hook_event_name") == "SessionEnd":
            path.unlink(missing_ok=True)
        elif state := hook_state(d):
            save_json(path, {"state": state, "message": d.get("message"), "tool": d.get("tool_name"),
                             "ts": time.time()})
    except Exception:
        pass  # a hook must never get in the agent's way


def install_hooks(settings, remove=False):
    """Add (or remove) our hook in Claude Code's settings.json. Other hooks are left alone."""
    data = json.loads(settings.read_text()) if settings.exists() else {}  # invalid JSON: stop, do not overwrite
    backup = settings.with_name(settings.name + ".plexonator-backup")
    if settings.exists() and not backup.exists():
        shutil.copy2(settings, backup)
    # the bundled binary, else the launcher script or the pip-installed `plexonator` command
    entry = Path(sys.executable if getattr(sys, "frozen", False) else sys.argv[0]).resolve()
    command = f"{shlex.quote(str(entry))} --hook"
    if entry.suffix == ".py" and shutil.which("python3"):
        command = "python3 " + command  # plain python3 starts faster than uv; the hook needs only the standard library
    hooks = data.setdefault("hooks", {})
    for event in HOOK_EVENTS:
        kept = [g for g in hooks.get(event, [])
                if not any("plexonator" in h.get("command", "") and "--hook" in h.get("command", "")
                           for h in g.get("hooks", []))]
        if not remove:
            kept.append({"hooks": [{"type": "command", "command": command, "async": True}]})
        if kept:
            hooks[event] = kept
        else:
            hooks.pop(event, None)
    if not hooks:
        del data["hooks"]
    save_json(settings, data, indent=2)
    return backup
