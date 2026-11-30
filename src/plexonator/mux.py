"""tmux and cmux: which pane a process lives in, and how to focus it."""
import json
import os
import shutil
import subprocess

from .config import HOME


def _run(*cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def mux_map(cmux_pids):
    """shell pid -> {"where", "title", "sid", "target"} for tmux panes and cmux agent terminals."""
    out = {}
    if shutil.which("tmux"):
        fmt = "#{pane_pid}\t#{session_name}:#{window_index}.#{pane_index}\t#{pane_id}\t#{pane_title}"
        for row in _run("tmux", "list-panes", "-a", "-F", fmt).splitlines():
            pid, where, pane_id, title = (row.split("\t") + ["", "", ""])[:4]
            if pid.isdigit():
                out[int(pid)] = {"where": "tmux " + where, "title": title, "sid": None, "target": ["tmux", pane_id]}
    cmux = HOME / ".cmux" / "bin" / "cmux"
    if cmux.exists() and any(k.startswith("CMUX_") for k in os.environ):
        try:
            terms = json.loads(_run(str(cmux), "--json", "terminal", "list") or "[]")
        except ValueError:
            terms = []
        for t in terms:
            extra = t.get("extra") or {}
            if not extra.get("agent"):
                continue
            tid = t["id"]
            if tid not in cmux_pids:  # one lookup per terminal, then cached
                try:
                    cmux_pids[tid] = json.loads(_run(str(cmux), "--json", "terminal", tid,
                                                     "process", "show"))["pid"]
                except (ValueError, KeyError, TypeError):
                    continue
            out[cmux_pids[tid]] = {"where": "cmux", "title": t.get("title", ""),
                                   "sid": extra.get("agent_session_id"), "target": ["cmux", t.get("tab_id")]}
    return out


def jump(target):
    """Focus the pane an agent runs in. True when the multiplexer accepted it."""
    kind, ident = target or (None, None)
    if not ident:
        return False

    def ok(*cmd):
        try:
            return subprocess.run(cmd, capture_output=True, timeout=5).returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False
    if kind == "tmux":
        done = ok("tmux", "select-window", "-t", ident) and ok("tmux", "select-pane", "-t", ident)
        ok("tmux", "switch-client", "-t", ident)  # only matters when the pane is in another session
        return done
    # cmux: focusing a tab only selects it inside its pane, so walk up and focus each level
    cmux = str(HOME / ".cmux" / "bin" / "cmux")

    def show(scope, ident):
        try:
            return json.loads(_run(cmux, "--json", scope, ident, "show") or "{}")
        except ValueError:
            return {}
    pane = show("tab", ident).get("pane_id")
    screen = show("pane", pane).get("screen_id") if pane else None
    workspace = show("screen", screen).get("workspace_id") if screen else None
    for scope, target_id in (("workspace", workspace), ("screen", screen)):
        if target_id:
            ok(cmux, scope, target_id, "focus")
    return bool(pane) and ok(cmux, "pane", pane, "focus") and ok(cmux, "tab", ident, "focus")
