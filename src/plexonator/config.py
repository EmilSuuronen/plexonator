"""Paths, defaults and the JSON helpers every module shares. Standard library only."""
import json
import os
from pathlib import Path

HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", HOME / ".config")) / "plexonator" / "config.json"
CACHE = Path(os.environ.get("XDG_CACHE_HOME", HOME / ".cache")) / "plexonator" / "tokens.json"
STATE = CACHE.parent / "state"  # one small file per agent session, written by the hook
CLAUDE_SETTINGS = HOME / ".claude" / "settings.json"
REMOTE = CONFIG.parent / "remote.json"  # paired devices of --serve; written by server.py, never world-readable


def load_json(path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def save_json(path, data, indent=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")  # per process: the dashboard and the server may save at once
    tmp.write_text(json.dumps(data, indent=indent))
    tmp.replace(path)  # atomic: a kill mid-write never leaves a broken file


# port, folders and notify_url belong to --serve; set them with `plexonator --set key=value`
# phone: the dashboard also serves the phone page, as --serve does
DEFAULTS = {"refresh": 2, "theme": "tokyo-night", "logo": True, "replies": False, "phone": False,
            "agents": "claude,codex,gemini,aider,opencode,amp", "port": 7433, "folders": "", "notify_url": "",
            # worktrees: a new agent in a git repository gets its own branch and folder; review: who gives the
            # second opinion on finished work (auto, off, codex, gemini, claude); parallel: tasks running at once
            "worktrees": True, "review": "auto", "parallel": 3}
