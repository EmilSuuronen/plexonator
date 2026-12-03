"""--serve: a web page and JSON API for watching and answering agents from another device.

It listens on this computer's Tailscale address, which only this person's own Tailscale devices can
reach and which Tailscale encrypts; without Tailscale, on 127.0.0.1 only. Everything but the static
page needs the token of a paired device, and what a device may do is fixed when it is paired.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from . import config
from . import board, learn, work
from .agents import Watcher, press, rename
from .brain import Brain, fix, push, start_agent
from .demo import DEMO_CHANGES, DEMO_REVIEW, DEMO_SUGGESTIONS, DEMO_TASKS
from .health import FIXES
from .config import DEFAULTS, HOME, load_json, save_json
from .fmt import ctx_pct
from .mux import KEYS, _json, send, spawn, stop
from .page import ASSETS

LEVELS = ("view", "reply", "launch")  # each level includes the ones before it
LOCK = threading.Lock()  # one writer of remote.json at a time within the server


# ── paired devices ──────────────────────────────────────────────────────────
def load_remote():
    return {"devices": {}, **load_json(config.REMOTE, {})}


def save_remote(data):
    """Like save_json, but never readable by other users: the file guards the pairing code."""
    config.REMOTE.parent.mkdir(parents=True, exist_ok=True)
    tmp = config.REMOTE.with_suffix(f".{os.getpid()}.tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(data, f, indent=1)
    tmp.replace(config.REMOTE)


def digest(secret):
    return hashlib.sha256(str(secret).encode()).hexdigest()


def clean(text):
    """Text from a device, without control characters: it may be typed into a terminal."""
    return re.sub(r"[\x00-\x1f\x7f]", " ", str(text))


def new_pairing(level):
    """A six-digit code that pairs one device at `level`. It replaces any earlier code."""
    code = "".join(secrets.choice("0123456789") for _ in range(6))
    with LOCK:
        save_remote({**load_remote(), "pair": {"hash": digest(code), "expires": time.time() + 600, "tries": 0, "level": level}})
    return code


def pair(code, name):
    """Trade a pairing code for a device token, or None. A code works once, for ten minutes,
    and is dropped after five wrong tries."""
    with LOCK:
        data = load_remote()
        pending = data.get("pair")
        if not pending or time.time() > pending["expires"]:
            return None
        if not hmac.compare_digest(pending["hash"], digest(re.sub(r"\D", "", str(code)))):
            pending["tries"] += 1
            if pending["tries"] >= 5:
                del data["pair"]
            save_remote(data)
            return None
        token = secrets.token_urlsafe(32)
        name = base = " ".join(clean(name or "").split())[:40] or "device"
        n = 1
        while name in data["devices"]:
            n += 1
            name = f"{base} {n}"
        data["devices"][name] = {"hash": digest(token), "level": pending["level"], "added": time.time()}  # the token itself is not kept
        del data["pair"]
        save_remote(data)
        return token


def device(token):
    """(name, level) of the paired device that holds this token, or None."""
    if not token:
        return None
    return next(((name, d["level"]) for name, d in load_remote()["devices"].items()
                 if hmac.compare_digest(d["hash"], digest(token)) and d.get("level") in LEVELS), None)


def unpair(name):
    with LOCK:
        data = load_remote()
        found = data["devices"].pop(name, None) is not None
        save_remote(data)
    return found


# ── what the page gets, and what it may do ──────────────────────────────────
def public(r):
    """One agent row as the page sees it."""
    hook = (r.get("hook") or {}) if r["state"] == "needs" else {}
    pct, tok = ctx_pct(r), r.get("tok")
    return {"id": str(r["id"]), "name": r["name"], "sub": r.get("sub"), "state": r["state"], "title": r["title"], "named": r.get("named", False),
            "project": os.path.basename(r["cwd"]) or r["cwd"], "folder": r["cwd"].replace(str(HOME), "~", 1),
            "where": r["where"], "model": r.get("model"), "ctx": None if pct is None else round(pct),
            "tokens": sum(tok) if tok else None, "active": r["act"], "started": r["started"],
            "message": hook.get("message"), "asked": hook.get("ts"), "ask": public_ask(hook.get("ask")),
            "stuck": r.get("stuck") and {"kind": r["stuck"]["kind"], "text": r["stuck"]["text"],
                                         "fixes": [{"id": f, "label": FIXES[f]} for f in r["stuck"]["fixes"]]},
            "news": r.get("news") or [], "branch_own": (r.get("tree") or {}).get("branch"), "base": (r.get("tree") or {}).get("base"),
            "key": r.get("key"),
            "clash": [text for severe, text in r["clash"] if severe],
            "shared": [text for severe, text in r["clash"] if not severe],
            # a subagent shares its session's pane, and zellij panes cannot be typed into
            "control": bool(r.get("target")) and not r.get("sub") and r["target"][0] != "zellij"}


def public_ask(ask):
    """A permission question as the page sees it: what is asked, how risky, and what you answered before."""
    if not ask:
        return None
    count = learn.streaks().get((ask.get("repo"), ask.get("rule")), [0])[0] if ask.get("rule") else 0
    return {"tool": ask.get("tool"), "text": ask.get("text"), "note": ask.get("note"), "risk": ask.get("risk") or "normal",
            "label": ask.get("label"), "can_always": bool(ask.get("rule")), "count": count,
            "project": os.path.basename(str(ask.get("repo") or "").rstrip("/"))}


def installed(cfg):
    return [n.strip() for n in str(cfg["agents"]).split(",") if n.strip() and shutil.which(n.strip())]


def folder_path(path):
    """An existing folder as a full path, or None. Any folder the computer's user can open is allowed:
    a device that may launch is trusted with that, as the person sitting at the computer would be."""
    path = os.path.realpath(os.path.expanduser(str(path or "")))
    return path if path.startswith("/") and os.path.isdir(path) else None


def tailscale_ip():
    """This computer's Tailscale IPv4 address, or None when Tailscale is not installed or not signed in."""
    ips = ((_json("tailscale", "status", "--json") or {}).get("Self") or {}).get("TailscaleIPs") or []
    return next((ip for ip in ips if "." in ip), None)


def tailscale_name():
    """This computer's name on the tailnet, like wsl.tailcf1cf7.ts.net, or ""."""
    return str(((_json("tailscale", "status", "--json") or {}).get("Self") or {}).get("DNSName") or "").rstrip(".")


def address(port):
    """The page's address for the user's devices: https once Tailscale serves it, else the plain Tailscale one."""
    ip = tailscale_ip()
    return (secure_url(port, setup=False) or f"http://{ip}:{port}") if ip else None


def secure_url(port, setup=True):
    """https://<this computer>.<tailnet>.ts.net when `tailscale serve` passes it to 127.0.0.1:port, else None.
    setup: ask Tailscale to start doing so. It refuses until `sudo tailscale set --operator=$USER` ran once;
    it never asks for a password here, so a restart never waits on one."""
    name = tailscale_name()
    if not name:
        return None
    if f"127.0.0.1:{port}" in json.dumps(_json("tailscale", "serve", "status", "--json") or {}):
        return f"https://{name}"
    if not setup:
        return None
    try:  # without sharing allowed on the tailnet Tailscale waits on a click in a browser: give up instead
        ok = subprocess.run(["tailscale", "serve", "--bg", f"http://127.0.0.1:{port}"], capture_output=True,
                            stdin=subprocess.DEVNULL, timeout=15).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        ok = False
    return f"https://{name}" if ok else None


def listen(port, demo=None, watch=None):
    """The phone page's servers, sharing one Remote: on the Tailscale address, and on 127.0.0.1, where
    `tailscale serve` brings https. Raises OSError when the port is taken."""
    ip = tailscale_ip()
    servers = [make_server(port, demo, watch, ip or "127.0.0.1")]
    try:
        if ip:
            servers.append(make_server(port, demo, watch, "127.0.0.1", servers[0].remote))
    except OSError:
        servers[0].server_close()
        raise
    servers[0].remote.port = port
    return servers


def serving_elsewhere(port):
    """True when another plexonator (--serve, or a dashboard) already serves the page on this port."""
    try:
        with urllib.request.urlopen(f"http://{tailscale_ip() or '127.0.0.1'}:{port}/manifest.json", timeout=2) as r:
            return b"plexonator" in r.read()
    except (OSError, ValueError):
        return False


class Remote:
    """The server's view of the agents, refreshed in the background, and the actions on them."""

    def __init__(self, demo=None, watch=None):
        """watch: the dashboard's Watcher when the dashboard serves the page, so logs are read once."""
        self.own = watch is None
        self.watch, self.rows, self.cfg = watch or Watcher(demo), [], dict(DEFAULTS)
        self.running = True
        self.port = self.https = None  # set by listen(); https once Tailscale serves the page
        self.machine = ""  # the name to SSH to over Tailscale
        self.brain, self.diffs = Brain(), {}  # diffs: checkout -> (when read, its changes)

    def start(self):
        if self.own:
            self.watch.start()
        threading.Thread(target=self.loop, daemon=True).start()
        threading.Thread(target=self.secure, daemon=True).start()

    def secure(self):
        """Keep asking Tailscale for https: it may be allowed later, without a restart."""
        self.machine = tailscale_name().split(".")[0]
        while self.running and self.port and not self.https:
            self.https = secure_url(self.port)
            time.sleep(0 if self.https else 60)

    def refresh(self, before=None):
        """Read the agents again. Returns their states; `before` is the last call's, for notifications."""
        self.cfg = cfg = {**DEFAULTS, **load_json(config.CONFIG, {})}  # read again: --set applies without a restart
        self.rows = rows = self.watch.rows(str(cfg["agents"]))
        states = {r["id"]: r["state"] for r in rows if not r.get("sub")}
        for r in rows:
            changed = before is not None and before.get(r["id"]) != r["state"] and r["id"] in states
            if changed and r["state"] in ("needs", "done") and cfg["notify_url"]:
                # the project name only: this line leaves the machine
                word = "needs you" if r["state"] == "needs" else "is done"
                push(str(cfg["notify_url"]), f"{r['name']} {word} in {os.path.basename(r['cwd']) or r['cwd']}")
        return states

    def loop(self):
        states = None
        while self.running:
            try:
                states = self.refresh(states)
                if not self.watch.demo:
                    self.brain.step(self.rows, self.cfg)
            except Exception:
                pass  # one bad read must not stop the server; the next one is two seconds away
            time.sleep(2)

    def launch_options(self):
        """Agents that can be started, and folders to offer first: the settings' and wherever one runs now."""
        listed = {os.path.expanduser(f.strip()) for f in str(self.cfg["folders"]).split(",") if f.strip()}
        return {"agents": installed(self.cfg), "home": str(HOME),
                "recent": sorted(f for f in listed | {r["cwd"] for r in self.rows if not r.get("sub")} if os.path.isdir(f))}

    def tasks(self):
        if self.watch.demo:
            return DEMO_TASKS if self.watch.demo == "busy" else []
        data = board.tasks()
        by_id = {t["id"]: t for t in data}
        return [board.public(t, by_id) for t in data]

    def suggestions(self):
        if self.watch.demo:
            return DEMO_SUGGESTIONS if self.watch.demo == "busy" else []
        return [{k: (v.replace(str(HOME), "~", 1) if k == "repo" else v) for k, v in x.items()} for x in learn.suggestions()]

    def changes(self, r):
        """What an agent changed, with the second opinion on it. Read from git at most every few seconds."""
        if self.watch.demo:
            return {**DEMO_CHANGES, "review": DEMO_REVIEW} if r.get("tree") else {"files": [], "none": "No changes yet."}
        top = work.root(r["cwd"])
        if not top:
            return {"files": [], "none": "This folder is not in a git repository."}
        at, found = self.diffs.get(top, (0, None))
        if time.time() - at > 4:
            found = work.changes(r["cwd"]) or {"files": []}
            found.pop("text", None)
            self.diffs[top] = (time.time(), found)
        review = load_json(board.reviews_file(), {}).get(top)
        return {**found, "review": review and {**review, "stale": review.get("hash") != found.get("hash")},
                "reviewer": board.reviewer(self.cfg["review"] if self.cfg["review"] != "off" else "auto", r["name"])}

    def audit(self, who, action, what, ok):
        try:
            config.CACHE.parent.mkdir(parents=True, exist_ok=True)
            with open(config.CACHE.parent / "remote.log", "a") as f:
                f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{who}\t{action}\t{what}\t{'ok' if ok else 'failed'}\n")
        except OSError:
            pass

    def handle(self, method, parts, body, who, level):
        """One API call from a paired device. Returns (HTTP status, JSON reply)."""
        def allowed(need):
            return LEVELS.index(level) >= LEVELS.index(need)
        refuse = 403, {"error": f"This device may only {level}. Pair it again for more: plexonator --pair=reply"}
        if method == "GET" and parts == ["agents"]:
            return 200, {"host": socket.gethostname(), "device": who, "level": level, "agents": [public(r) for r in self.rows],
                         "app": self.https, "user": os.environ.get("USER") or "you", "machine": self.machine or "your-computer",
                         "launch": self.launch_options() if allowed("launch") else None,
                         "tasks": self.tasks(), "suggestions": self.suggestions() if allowed("launch") else [],
                         "settings": {"worktrees": bool(self.cfg["worktrees"]), "review": str(self.cfg["review"]),
                                      "parallel": int(self.cfg["parallel"]),
                                      "reviewers": [n for n in board.REVIEWERS if shutil.which(n)]}}
        if parts == ["handoff"] and method == "POST":  # the plain page sends this device on to the https app
            if not self.https:
                return 409, {"error": "The app address is not ready yet."}
            self.audit(who, "handoff", self.https, True)
            return 200, {"url": f"{self.https}/#pair={new_pairing(level)}"}
        if parts == ["unpair"] and method == "POST":
            return 200, {"ok": unpair(who)}
        if parts == ["launch"] and method == "POST":
            if not allowed("launch"):
                return refuse[0], {"error": refuse[1]["error"].replace("=reply", "=launch")}
            folder, agent = folder_path(body.get("folder")), body.get("agent")
            if agent not in installed(self.cfg):  # only agents from the settings: never an arbitrary command
                return 400, {"error": "That agent is not in this computer's settings."}
            if not folder:
                return 400, {"error": "That folder does not exist."}
            ok, message, _, _ = start_agent(folder, agent, clean(body.get("prompt") or "").strip()[:4000],
                                            bool(body.get("worktree", self.cfg["worktrees"])))
            self.audit(who, "launch", f"{agent} in {folder}", ok)
            return (200, {"ok": True, "message": message}) if ok else (502, {"error": message})
        if parts == ["folders"] and method == "POST":  # the folder browser of the start page
            if not allowed("launch"):
                return refuse[0], {"error": refuse[1]["error"].replace("=reply", "=launch")}
            folder = folder_path(body.get("path") or str(HOME))
            if not folder:
                return 404, {"error": "That folder does not exist."}
            try:
                dirs = sorted((e.name for e in os.scandir(folder) if e.is_dir() and not e.name.startswith(".")), key=str.lower)
            except OSError:
                dirs = []
            return 200, {"path": folder, "parent": os.path.dirname(folder) if folder != "/" else None, "dirs": dirs[:500],
                         "repo": bool(work.root(folder)), "checks": board.suggest_checks(folder)}
        if parts[:1] == ["tasks"] and method == "POST":
            if not allowed("launch"):
                return refuse[0], {"error": refuse[1]["error"].replace("=reply", "=launch")}
            if len(parts) == 3 and parts[2] in ("cancel", "retry", "delete"):
                ok = board.act(parts[1], parts[2])
                self.audit(who, "task " + parts[2], parts[1], ok)
                return (200, {"ok": True}) if ok else (409, {"error": "That task can no longer be changed that way."})
            if len(parts) != 1:
                return 404, {"error": "Not found."}
            prompt, to = str(body.get("prompt") or "").replace("\x00", "").strip()[:8000], str(body.get("to") or "")
            target = next((r for r in self.rows if to and r.get("key") == to and not r.get("sub")), None)
            folder, agent = (target["cwd"], target["name"]) if target else (folder_path(body.get("folder")), body.get("agent"))
            if not prompt:
                return 400, {"error": "Say what the task is."}
            if to and not target:
                return 400, {"error": "That agent is no longer running."}
            if not target and agent not in installed(self.cfg):
                return 400, {"error": "That agent is not in this computer's settings."}
            if not folder:
                return 400, {"error": "That folder does not exist."}
            known = {t["id"] for t in board.tasks()}
            task = board.add(clean(prompt) if not target else prompt, folder, agent, [i for i in body.get("after") or [] if i in known],
                             clean(body.get("check") or "")[:300], bool(body.get("worktree", self.cfg["worktrees"])), to)
            self.audit(who, "task", f"{agent} in {folder}", True)
            return 200, {"ok": True, "id": task["id"]}
        if parts[:1] == ["suggestions"] and method == "POST" and len(parts) == 2:
            if not allowed("launch"):
                return refuse[0], {"error": refuse[1]["error"].replace("=reply", "=launch")}
            found = next((x for x in learn.suggestions() if x["id"] == parts[1]), None)
            if not found:
                return 404, {"error": "That suggestion is gone."}
            if body.get("accept"):
                ok = learn.accept(found["repo"], found["rule"])
                self.audit(who, "rule", f"{found['rule']} in {found['repo']}", ok)
                return (200, {"ok": True, "message": f"{found['label']} is now always allowed in {found['project']}."}) if ok else \
                    (409, {"error": "That repository's Claude settings file is not valid JSON, so it was left alone."})
            learn.dismiss(found["repo"], found["rule"])
            return 200, {"ok": True}
        if parts == ["settings"] and method == "POST":
            if not allowed("launch"):
                return refuse[0], {"error": refuse[1]["error"].replace("=reply", "=launch")}
            new = {}
            if isinstance(body.get("worktrees"), bool):
                new["worktrees"] = body["worktrees"]
            if body.get("review") in ("auto", "off", *board.REVIEWERS):
                new["review"] = body["review"]
            if isinstance(body.get("parallel"), int) and 1 <= body["parallel"] <= 8:
                new["parallel"] = body["parallel"]
            if not new:
                return 400, {"error": "Nothing to change."}
            save_json(config.CONFIG, {**load_json(config.CONFIG, {}), **new})
            self.cfg = {**self.cfg, **new}
            return 200, {"ok": True}
        r = next((r for r in self.rows if str(r["id"]) == parts[1]), None) if len(parts) > 1 and parts[0] == "agents" else None
        if not r:
            return 404, {"error": "That agent is gone." if parts[:1] == ["agents"] else "Not found."}
        if method == "GET" and len(parts) == 2:
            d, screen = self.watch.detail(r, 40)
            chat = [{**m, "text": m["text"][:6000]} for m in d.get("chat", [])]
            return 200, {**public(r), "branch": d.get("branch"), "screen": screen, "chat": chat,
                         **{k: str(d.get(k) or "")[:limit] for k, limit in (("prompt", 2000), ("tool", 400), ("reply", 4000))}}
        if method == "GET" and len(parts) == 3 and parts[2] == "changes":
            return 200, self.changes(r)
        if method == "POST" and len(parts) == 3 and parts[2] in ("always", "fix", "merge", "pr", "discard", "review"):
            action = parts[2]
            if r.get("sub"):
                return 400, {"error": "A subagent takes this from its session."}
            if not allowed("reply" if action == "fix" and body.get("kind") != "restart" else "launch"):
                return refuse if action == "fix" else (refuse[0], {"error": refuse[1]["error"].replace("=reply", "=launch")})
            if action == "always":
                ask = (r.get("hook") or {}).get("ask") or {}
                if r["state"] != "needs" or not ask.get("rule") or body.get("asked") != (r.get("hook") or {}).get("ts"):
                    return 409, {"error": "The agent is asking something new. Read it, then answer."}
                if not learn.accept(ask["repo"], ask["rule"]):
                    return 409, {"error": "That repository's Claude settings file is not valid JSON, so it was left alone."}
                ok = press(r, "enter") if public(r)["control"] else True
                self.audit(who, "rule", f"{ask['rule']} in {ask['repo']}", ok)
                return 200, {"ok": True, "message": f"{ask['label']} is now always allowed in {os.path.basename(ask['repo'])}."}
            if action == "fix":
                if body.get("kind") not in FIXES or not public(r)["control"]:
                    return 409, {"error": "plexonator cannot type into this agent's pane."}
                ok, message = fix(r, body["kind"])
                self.audit(who, "fix " + body["kind"], f"{r['name']} {r['pid']} {r['where']}", ok)
                return (200, {"ok": True, "message": message}) if ok else (502, {"error": message})
            if action == "review":
                threading.Thread(target=self.brain.second_opinion, args=(r, {**self.cfg, "review": body.get("by") or self.cfg["review"]
                                                                              if self.cfg["review"] != "off" else body.get("by") or "auto"},
                                                                           str(body.get("asked") or ""), True), daemon=True).start()
                return 200, {"ok": True, "message": "Asked for a second opinion."}
            title = r["title"] or os.path.basename(r["cwd"])
            if action == "merge":
                ok, message = work.merge(r["cwd"], title)
                if ok and body.get("close"):
                    stop(r)
                    work.remove(r["cwd"])
                    message += " The agent is stopped and its worktree removed."
            elif action == "pr":
                ok, message = work.pull_request(r["cwd"], title)
            else:
                ok = bool(work.worktree_of(r["cwd"])) and stop(r) and work.remove(r["cwd"])
                message = "Its work is thrown away." if ok else "This agent has no worktree of its own to throw away."
            self.audit(who, action, f"{r['name']} {r['pid']} {r['cwd']}", ok)
            self.diffs.clear()
            return (200, {"ok": True, "message": message}) if ok else (409, {"error": message})
        if method == "POST" and len(parts) == 3 and parts[2] == "stop":
            if not allowed("launch"):
                return refuse[0], {"error": refuse[1]["error"].replace("=reply", "=launch")}
            if r.get("sub"):
                return 400, {"error": "A subagent ends with its session."}
            ok = stop(r)
            self.audit(who, "stop", f"{r['name']} {r['pid']} {r['where']}", ok)
            return (200, {"ok": True}) if ok else (502, {"error": "It did not stop. Try again."})
        if method == "POST" and len(parts) == 3 and parts[2] == "name":
            if not allowed("reply"):
                return refuse
            if r.get("sub"):
                return 400, {"error": "A subagent cannot be renamed."}
            name = " ".join(clean(body.get("name") or "").split())[:60]
            if not rename(r, name):
                return 409, {"error": "This agent has no session to keep a name in."}
            self.audit(who, "rename", f"{r['name']} {r['pid']} {name!r}", True)
            return 200, {"ok": True}
        if method == "POST" and len(parts) == 3 and parts[2] in ("key", "reply"):
            if not allowed("reply"):
                return refuse
            if not public(r)["control"]:
                return 409, {"error": "plexonator cannot type into this agent's pane."}
            if parts[2] == "key":
                key = body.get("key")
                if key not in KEYS:
                    return 400, {"error": "Unknown key."}
                # the key answers a question: it must be the question this device was shown
                if r["state"] == "needs" and body.get("asked") != (r.get("hook") or {}).get("ts"):
                    return 409, {"error": "The agent is asking something new. Read it, then answer."}
                ok = press(r, key)
            else:
                # shortcut: one line only, a newline would send the text early; paste it as a block if needed
                text = clean(body.get("text") or "").strip()[:4000]
                if not text:
                    return 400, {"error": "Nothing to send."}
                ok = send(r["target"], text, "enter")
            self.audit(who, parts[2] if parts[2] == "reply" else key, f"{r['name']} {r['pid']} {r['where']}", ok)
            return (200, {"ok": True}) if ok else (502, {"error": f"Could not type into {r['where']}."})
        return 404, {"error": "Not found."}


# ── HTTP ────────────────────────────────────────────────────────────────────
# The page loads nothing from elsewhere and runs no inline script, so text from an agent's log
# can never become code even if the page's own escaping had a hole.
HEADERS = {"Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                                      "img-src 'self'; manifest-src 'self'; worker-src 'self'; base-uri 'none'; "
                                      "form-action 'none'; frame-ancestors 'none'",
           "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"}


class Handler(BaseHTTPRequestHandler):
    timeout = 30  # a stalled connection gives its thread back
    server_version, sys_version = "plexonator", ""

    def log_message(self, *args):
        pass

    def answer(self, status, body, ctype="application/json", cookie=None):
        data = body if isinstance(body, bytes) else body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(status)
        for key, value in {**HEADERS, "Content-Type": ctype, "Content-Length": str(len(data))}.items():
            self.send_header(key, value)
        if cookie is not None:
            secure = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
            self.send_header("Set-Cookie", f"plexonator={cookie}; Path=/; Max-Age={31536000 if cookie else 0}; "
                                           f"HttpOnly; SameSite=Strict{secure}")
        self.end_headers()
        self.wfile.write(data)

    def same_origin(self):
        """A browser names the page a POST comes from. Refuse pages other than our own."""
        origin = self.headers.get("Origin")
        return not origin or urlsplit(origin).netloc in (self.headers.get("Host"), self.headers.get("X-Forwarded-Host"))

    def route(self, method):
        try:
            path = self.path.split("?")[0]
            if method == "GET" and path in ASSETS:
                return self.answer(200, ASSETS[path][1], ASSETS[path][0])
            if not path.startswith("/api/"):
                return self.answer(404, {"error": "Not found."})
            body = {}
            if method == "POST":
                if not self.same_origin():
                    return self.answer(403, {"error": "Cross-site request refused."})
                size = int(self.headers.get("Content-Length") or 0)
                if size > 65536:
                    return self.answer(413, {"error": "Too large."})
                body = json.loads(self.rfile.read(size) or b"{}")
                if not isinstance(body, dict):
                    return self.answer(400, {"error": "Expected a JSON object."})
            if path == "/api/pair" and method == "POST":
                token = pair(body.get("code"), body.get("name"))
                if not token:
                    time.sleep(1)  # slows guessing further
                    return self.answer(403, {"error": "That code is wrong or has expired. Run plexonator --pair for a new one."})
                return self.answer(200, {"ok": True}, cookie=token)
            cookie = SimpleCookie(self.headers.get("Cookie") or "").get("plexonator")
            who = device(cookie.value if cookie else None)
            if not who:
                return self.answer(401, {"error": "This device is not paired."})
            status, out = self.server.remote.handle(method, path.split("/")[2:], body, *who)
            self.answer(status, out, cookie="" if path == "/api/unpair" else None)
        except ValueError:
            self.answer(400, {"error": "Bad request."})
        except Exception:
            self.answer(500, {"error": "Something went wrong on this computer."})

    def do_GET(self):
        self.route("GET")

    def do_POST(self):
        self.route("POST")


def make_server(port, demo=None, watch=None, host="127.0.0.1", remote=None):
    httpd = ThreadingHTTPServer((host, port), Handler)  # never 0.0.0.0: not the café Wi-Fi, only Tailscale
    httpd.daemon_threads = True
    httpd.remote = remote or Remote(demo, watch)
    return httpd


def pairing_link(url, level="launch"):
    """(link that pairs the phone that opens it, the code, the QR code as text or "")."""
    code = new_pairing(level)
    link = f"{url}/#pair={code}"  # after the #: the browser keeps it, no server or proxy log ever sees it
    try:
        import io
        import segno
        buf = io.StringIO()
        segno.make(link, error="l").terminal(out=buf, compact=True)
        qr = buf.getvalue()
    except ImportError:
        qr = ""
    return link, code, qr


def show_pairing(url, level="launch"):
    """A QR code that opens the page and pairs the phone that scans it, and the same as text."""
    _, code, qr = pairing_link(url, level)
    print(qr, end="")
    print(f"Scan this with your phone's camera, or open {url} and enter {code[:3]} {code[3:]}.")
    print("It pairs one device, works once, for 10 minutes. Another one: plexonator --pair")


def serve(demo=None):
    port = int({**DEFAULTS, **load_json(config.CONFIG, {})}["port"])
    try:
        servers = listen(port, demo)
    except OSError as e:
        sys.exit(f"Cannot listen on port {port}: {e}. Is plexonator --serve already running? "
                 f"Another port: plexonator --set port=7434")
    sys.stdout.reconfigure(line_buffering=True)  # under nohup or a service the lines below must not sit in a buffer
    servers[0].remote.start()
    for extra in servers[1:]:
        threading.Thread(target=extra.serve_forever, daemon=True).start()
    httpd = servers[0]
    url = address(port)
    count = len(load_remote()["devices"])
    if url and not count:
        show_pairing(url)
    elif url:
        print(f"Your devices open {url}   ({count} paired; add one with plexonator --pair)")
    else:
        print(f"Tailscale is not signed in, so the page is on this computer only: http://127.0.0.1:{port}")
    print("Leave this running. Ctrl+C stops it.", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print()


def pair_command(level):
    if level not in LEVELS:
        sys.exit(f"unknown level: {level} (choose from {', '.join(LEVELS)})")
    can = {"view": "see your agents", "reply": "see your agents, answer their questions and type replies",
           "launch": "see, answer and reply to your agents, and start new ones"}[level]
    url = address(int({**DEFAULTS, **load_json(config.CONFIG, {})}["port"]))
    if url:
        show_pairing(url, level)
    else:
        code = new_pairing(level)
        print(f"Pairing code: {code[:3]} {code[3:]}   (works once, for 10 minutes). Enter it on the plexonator page.")
    print(f"The device will be able to {can}. Other levels: --pair=view, --pair=reply, --pair=launch")


def devices_command():
    devices = load_remote()["devices"]
    for name, d in devices.items():
        print(f"{name:<30} {d['level']:<7} paired {time.strftime('%Y-%m-%d', time.localtime(d['added']))}")
    print("Remove one with: plexonator --unpair NAME" if devices else "No devices are paired. Pair one with: plexonator --pair")
