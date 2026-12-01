"""tmux, cmux, zellij, WezTerm and kitty: which pane a process lives in, and how to focus, read and type into it."""
import json
import os
import shutil
import subprocess

import psutil

from .config import HOME


def _run(*cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _ok(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, timeout=5).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _json(*cmd):
    try:
        return json.loads(_run(*cmd) or "null")
    except ValueError:
        return None


def zellij_panes(shells, list_panes):
    """shells: [(pid, environment)] of a zellij server's children. Zellij lists no pids, so the
    pane is read from the two variables zellij sets in every pane; nothing else is looked at."""
    out, listings = {}, {}
    for pid, env in shells:
        session, pane = env.get("ZELLIJ_SESSION_NAME"), env.get("ZELLIJ_PANE_ID")
        if not session or not str(pane).isdigit():
            continue
        if session not in listings:
            listings[session] = {p.get("id"): p for p in list_panes(session) or [] if not p.get("is_plugin")}
        row = listings[session].get(int(pane), {})
        out[pid] = {"where": f"zellij {session}:{row.get('tab_position', 0) + 1}", "title": row.get("title", ""),
                    "sid": None, "target": ["zellij", session, pane, row.get("tab_id")]}
    return out


def wezterm_panes(rows):
    """Keyed by tty, not pid: `wezterm cli list` names each pane's terminal device."""
    return {p["tty_name"]: {"where": f"wezterm {p.get('tab_id')}.{p.get('pane_id')}", "title": p.get("title", ""),
                            "sid": None, "target": ["wezterm", p.get("pane_id"), p.get("tab_id")]}
            for p in rows or [] if isinstance(p, dict) and p.get("tty_name")}


def kitty_panes(os_windows):
    return {w["pid"]: {"where": f"kitty {tab.get('id')}.{w.get('id')}", "title": w.get("title", ""),
                       "sid": None, "target": ["kitty", w.get("id")]}
            for o in os_windows or [] for tab in o.get("tabs", []) for w in tab.get("windows", []) if w.get("pid")}


def mux_map(cmux_pids):
    """pane's shell pid (WezTerm: its tty path) -> {"where", "title", "sid", "target"}."""
    out = {}
    if shutil.which("zellij"):
        for server in psutil.process_iter(["name", "cmdline"]):
            if server.info["name"] == "zellij" and "--server" in (server.info["cmdline"] or []):
                shells = []
                for child in server.children():
                    try:
                        shells.append((child.pid, child.environ()))
                    except psutil.Error:
                        pass
                out.update(zellij_panes(shells, lambda s: _json("zellij", "-s", s, "action", "list-panes", "--json", "--tab")))
    if shutil.which("wezterm"):
        out.update(wezterm_panes(_json("wezterm", "cli", "list", "--format", "json")))
    # kitty only answers on a socket: it needs allow_remote_control and listen_on in kitty.conf
    if os.environ.get("KITTY_LISTEN_ON") and shutil.which("kitty"):
        out.update(kitty_panes(_json("kitty", "@", "--to", os.environ["KITTY_LISTEN_ON"], "ls")))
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
                                   "sid": extra.get("agent_session_id"), "target": ["cmux", t.get("tab_id"), tid]}
    return out


def jump(target):
    """Focus the pane an agent runs in. True when the multiplexer accepted it."""
    kind, *ids = target or [None]
    if not ids or ids[0] in (None, ""):
        return False
    ident, ok = ids[0], _ok
    if kind == "tmux":
        done = ok("tmux", "select-window", "-t", ident) and ok("tmux", "select-pane", "-t", ident)
        ok("tmux", "switch-client", "-t", ident)  # only matters when the pane is in another session
        return done
    if kind == "zellij":
        if ids[2] is not None:  # focusing a pane does not bring its tab into view
            ok("zellij", "-s", ident, "action", "go-to-tab-by-id", str(ids[2]))
        return ok("zellij", "-s", ident, "action", "focus-pane-id", f"terminal_{ids[1]}")
    if kind == "wezterm":
        ok("wezterm", "cli", "activate-tab", "--tab-id", str(ids[1]))
        return ok("wezterm", "cli", "activate-pane", "--pane-id", str(ident))
    if kind == "kitty":
        return ok("kitty", "@", "--to", os.environ.get("KITTY_LISTEN_ON", ""), "focus-window", "--match", f"id:{ident}")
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


def _pane(target):
    """(kind, the id its read and write commands take), or (None, None) when there is no pane."""
    kind, *ids = target or [None]
    if not ids or ids[0] in (None, ""):
        return None, None
    return kind, str(ids[-1] if kind == "cmux" else ids[0])  # cmux: the terminal id, not the tab


def peek(target, rows=12):
    """The last lines on an agent's screen, as plain text. "" when the pane cannot be read."""
    kind, ident = _pane(target)
    kitty = ("kitty", "@", "--to", os.environ.get("KITTY_LISTEN_ON", ""))
    cmd = {"tmux": ("tmux", "capture-pane", "-p", "-t", ident),
           "wezterm": ("wezterm", "cli", "get-text", "--pane-id", ident),
           "kitty": (*kitty, "get-text", "--match", f"id:{ident}"),
           "cmux": (str(HOME / ".cmux" / "bin" / "cmux"), "terminal", ident, "screen", "read")}.get(kind)
    # shortcut: zellij can only dump the focused pane to a file, so it has no preview; add it when
    # `zellij action dump-screen` takes a pane id
    lines = _run(*cmd).rstrip().splitlines() if cmd else []
    return "\n".join(line.rstrip() for line in lines[-rows:])


KEYS = {"enter": "\r", "escape": "\x1b"}


def send(target, text="", key=None):
    """Type `text` into an agent's pane, then press `key` (one of KEYS). True when all of it was accepted."""
    kind, ident = _pane(target)
    raw = KEYS.get(key, "")
    if kind == "tmux":
        steps = [("tmux", "send-keys", "-t", ident, "-l", "--", text)] if text else []
        steps += [("tmux", "send-keys", "-t", ident, key.capitalize())] if raw else []
    elif kind == "wezterm":  # the key goes separately: text that ends in a newline can be taken as a paste
        steps = [("wezterm", "cli", "send-text", "--pane-id", ident, "--no-paste", "--", part) for part in (text, raw) if part]
    elif kind == "kitty":  # kitty reads backslash escapes in the text it is given
        steps = [("kitty", "@", "--to", os.environ.get("KITTY_LISTEN_ON", ""), "send-text", "--match", f"id:{ident}",
                  "--", part.replace("\\", "\\\\")) for part in (text, raw) if part]
    elif kind == "cmux":
        cmux = (str(HOME / ".cmux" / "bin" / "cmux"), "terminal", ident)
        steps = ([(*cmux, "write", "--text", text)] if text else []) + ([(*cmux, "keys", key)] if raw else [])
    else:
        steps = []  # shortcut: zellij types into the focused pane only; add it when write-chars takes a pane id
    return bool(steps) and all(_ok(*s) for s in steps)
