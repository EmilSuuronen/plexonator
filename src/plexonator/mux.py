"""tmux, cmux, zellij, WezTerm and kitty: which pane a process lives in, and how to focus, read and type into it."""
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import time
from pathlib import Path

import psutil

from .config import HOME

IN_CMUX = bool(os.environ.get("CMUX_TUI_SOCKET"))  # before mux_map fills it in for a service started outside cmux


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
    if cmux.exists() and not os.environ.get("CMUX_TUI_SOCKET"):
        # outside a cmux pane (over SSH, or --serve started elsewhere) cmux must be told its session socket.
        # shortcut: takes the first session when several run; add a choice if anyone runs more than one
        sockets = sorted(Path(f"/run/user/{os.getuid()}/cmux-tui-{os.getuid()}").glob("*.sock"))
        if sockets:
            os.environ["CMUX_TUI_SOCKET"] = str(sockets[0])  # inherited by every cmux call: peek, send, jump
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
    if not ids or ids[-1 if kind == "cmux" else 0] in (None, ""):
        return None, None
    if kind == "cmux":
        return kind, str(ids[-1])  # the terminal id (or an agent name), not the tab
    return kind, str(ids[0])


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


KEYS = {"enter": "\r", "escape": "\x1b", "up": "\x1b[A", "down": "\x1b[B"}  # up, down: pick an answer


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
    ok = bool(steps)
    for i, step in enumerate(steps):
        if i and text and raw:
            # Claude Code reads keys that arrive right after text as part of a paste: the enter would only
            # add a line. A short pause makes it a key press of its own.
            time.sleep(0.4)
        ok = ok and _ok(*step)
    return ok


def stop(r):
    """End an agent: close its tmux pane (and so its window, when it was the last pane), then make sure its
    process is gone. Its conversation stays on disk. True once it no longer runs."""
    try:
        p = psutil.Process(r["pid"])
        if abs(p.create_time() - r["started"]) > 1:
            return True  # that pid is another process now: the agent already ended
    except psutil.Error:
        return True
    if (r.get("target") or [None])[0] == "tmux":
        _ok("tmux", "kill-pane", "-t", r["target"][1])  # the pane's processes get SIGHUP
    for signal in (p.terminate, p.kill):  # elsewhere (cmux, a terminal, a background job) the process alone
        try:
            if p.is_running():
                signal()
                p.wait(5)
            return True
        except psutil.TimeoutExpired:
            continue
        except psutil.Error:
            return True
    return False


def spawn(folder, agent, prompt="", pane="current"):
    """Start `agent` in `folder`: a new tab in cmux (in `pane`, the one the person looks at, so it is not
    split smaller each time), else a new tmux window. Returns (started, what to tell the person)."""
    exe = shutil.which(agent)
    if not exe:
        return False, f"{agent} is not installed on this computer."
    if not os.path.isdir(folder):
        return False, f"{folder} is not a folder."
    name = re.sub(r"[^A-Za-z0-9]+", "-", os.path.basename(folder.rstrip("/")) or "home")[:20].strip("-") + "-" + secrets.token_hex(2)
    cmux = HOME / ".cmux" / "bin" / "cmux"
    rows = [r.split("\t") for r in _run("tmux", "list-sessions", "-F",
            "#{session_attached}\t#{session_activity}\t#{session_name}").splitlines()] if shutil.which("tmux") else []
    rows = [r for r in rows if len(r) == 3 and r[1].isdigit()]
    # started outside both (the phone service): a tmux someone has open beats a cmux that may run with no window
    if cmux.exists() and os.environ.get("CMUX_TUI_SOCKET") and (IN_CMUX or not any(r[0] != "0" for r in rows)):
        try:
            r = subprocess.run([str(cmux), "--json", "agent", "start", name, "--pane", pane, "--cwd", folder, "--no-focus",
                                "--cmd", shlex.quote(exe), "--timeout", "60s"], capture_output=True, text=True, timeout=75)
        except (OSError, subprocess.SubprocessError):
            return False, "cmux did not answer."
        if r.returncode in (4, 124):  # a startup question (such as trusting a new folder) or slow: it runs, but not ready
            return True, f"Started {agent} in {name}, but it is not ready for a prompt: it may ask something first. " \
                         "Answer it from its page, then send your prompt."
        if r.returncode != 0:
            try:
                reason = json.loads(r.stdout or r.stderr)["reason"]
            except (ValueError, KeyError, TypeError):
                reason = ((r.stderr or r.stdout).strip().splitlines() or ["no reason given"])[-1]
            return False, f"cmux could not start it: {str(reason)[:200]}"
        if prompt and not send(["cmux", None, name], prompt, "enter"):
            return True, f"Started {agent} in {name}, but the prompt could not be typed. Send it from its page."
        return True, f"Started {agent} in {name}."
    if shutil.which("tmux"):
        if prompt.startswith("-"):  # passed as an argument: a dash would make it an option of the agent
            return False, "In tmux a prompt cannot start with a dash."
        window = ("-d", "-c", folder, "-n", name, "--", exe, *([prompt] if prompt else []))
        # the phone service runs outside tmux, so tmux would guess the session: put it where the person looks
        target = ("-t", f"={max(rows, key=lambda r: (r[0] != '0', int(r[1])))[2]}:") if rows else ()
        if _ok("tmux", "new-window", *target, *window) or _ok("tmux", "new-session", "-s", "plexonator", *window):
            return True, f"Started {agent} in tmux window {name}."
        return False, "tmux could not start it."
    return False, "Starting agents needs cmux or tmux."
