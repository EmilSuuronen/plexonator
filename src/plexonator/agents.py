"""Find running agents, work out their state, and read details from their logs."""
import json
import os
import re
import shutil
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

import psutil

from . import config
from .config import HOME, load_json, save_json
from .digest import digests_file
from .health import stuck
from .learn import answered
from .work import records as worktree_records
from .demo import DEMO_CHAT, DEMO_DETAIL, DEMO_PEEK, demo_agents, demo_tokens
from .mux import mux_map, peek, send
from .tokens import SOURCES, scan_file, totals

RUNTIMES = ("node", "bun", "deno", "python", "python3")
# Claude Code keeps one record per process: its current session (it changes on /clear) and busy or idle
CLAUDE_SESSIONS = HOME / ".claude" / "sessions"
BUSY = {"busy": True, "idle": False}


def agent_name(name, cmdline, names):
    """Which configured agent a process is, or None. Only looks past argv[0] for script runtimes."""
    # argv[0] may be rewritten with words after the name: Claude's background job is "claude bg-spare"
    cands = [name] + [os.path.basename(c).split(" ")[0] for c in cmdline[:2 if name in RUNTIMES else 1]]
    return next((n for n in names if n in cands), None)


def session_log(name, cwd, sid, tokens):
    """The agent's session log, or None when we cannot tell which one it is."""
    if name == "claude":
        root = HOME / ".claude" / "projects"
        # shortcut: without a session id (non-cmux), two Claudes in one folder share the newest log
        files = root.glob(f"*/{sid}.jsonl") if sid else (root / re.sub(r"[^A-Za-z0-9]", "-", cwd)).glob("*.jsonl")
    elif name == "codex":  # shortcut: same folder ambiguity as above; Codex logs carry no process id
        files = [Path(p) for p, st in list(tokens.get("codex", {}).items()) if st.get("cwd") == cwd]
    else:
        return None  # shortcut: other agents are listed without log data; add a parser per agent when wanted
    best = None
    for f in files:
        try:
            mtime = f.stat().st_mtime
        except OSError:
            continue
        if not best or mtime > best[0]:
            best = (mtime, f)
    return best and best[1]


def agent_state(cpu, act, hook, now, busy=None):
    """needs / working / done / idle. The hook's last event wins while nothing has been logged since.
    busy: what Claude Code's own process record says (True, False, or None when it has none)."""
    fresh = hook and hook.get("state") in ("needs", "done") and (act is None or act <= hook["ts"] + 1)
    if fresh and hook["state"] == "needs":
        # shortcut: a tool that runs long after you approve it still reads "needs" until it finishes,
        # because Claude Code sends no event at approval
        return "needs"
    if busy is not None:
        return "working" if busy else "done" if hook and hook.get("state") == "done" else "idle"
    if fresh:
        return hook["state"]
    if cpu > 10 or (act is not None and now - act < 15):
        return "working"
    if hook and hook.get("state") == "working" and now - max(hook["ts"], act or 0) < 300:
        return "working"  # thinking quietly; without a Stop event this ages out
    return "done" if hook and hook.get("state") == "done" else "idle"


def context_window(st):
    # shortcut: Claude logs do not state the window; assume 200K, or 1M once a session exceeds that
    return st.get("win") or (1_000_000 if (st.get("ctx") or 0) > 200_000 or "[1m]" in str(st.get("model")) else 200_000)


def checkout(cwd):
    """The git checkout a folder is in (a worktree is its own), or the folder itself."""
    p = Path(cwd)
    return str(next((d for d in (p, *p.parents) if (d / ".git").exists()), p))


def conflicts(rows, now, window=3600):
    """Give every row "clash": [(severe, text)]. Severe: another agent edited the same file within
    `window` seconds; the text says who and which files. Not severe: the text names an agent in the same checkout."""
    for r in rows:
        r["clash"] = []

    def recent(r):
        return {f for f, ts in (r.get("edits") or {}).items() if now - ts < window}
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            # one log for both: they are the two same-folder agents we cannot tell apart, not a conflict
            files = sorted(recent(a) & recent(b)) if not a.get("log") or a["log"] != b.get("log") else []
            if files:
                what = " also edited " + ", ".join(os.path.basename(f) for f in files[:4]) + (" …" if len(files) > 4 else "")
            elif a.get("repo") and a["repo"] == b.get("repo"):
                what = ""
            else:
                continue
            for x, y in ((a, b), (b, a)):
                x["clash"].append((bool(files), f"{y.get('sub') or y['name']} ({y['where'] or 'pid ' + str(y['pid'])}){what}"))
    return rows


SUB_STARTS = {}  # subagent log -> (start time, prompt): its first line, read once


def subagents(parent, tokens, now, quiet=1800, linger=300):
    """Rows for a Claude session's subagents: the running ones, and for `linger` seconds the finished ones.
    Claude Code keeps them in <session>/subagents/agent-<id>.jsonl, each with a .meta.json beside it.
    One that is neither finished nor wrote anything for `quiet` seconds was interrupted and is left out."""
    rows, log = [], parent["log"]
    if parent["name"] != "claude" or not log:
        return rows
    for sublog in sorted((log.parent / log.stem / "subagents").rglob("agent-*.jsonl")):
        try:
            act = sublog.stat().st_mtime
        except OSError:
            continue
        if now - act > quiet:
            continue  # checked first: an old session can hold hundreds of these
        meta = load_json(sublog.with_suffix(".meta.json"), {})
        if meta.get("finished") and now - act > linger:
            continue
        if str(sublog) not in SUB_STARTS:
            try:
                with open(sublog, "rb") as f:
                    first = json.loads(f.readline())
                prompt = first["message"]["content"]
                SUB_STARTS[str(sublog)] = (datetime.fromisoformat(first["timestamp"].replace("Z", "+00:00")).timestamp(),
                                           prompt if isinstance(prompt, str) else None)
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                SUB_STARTS[str(sublog)] = (act, None)
        started, prompt = SUB_STARTS[str(sublog)]
        st = tokens.get("claude", {}).get(str(sublog), {})
        own = {"ctx": st.get("sctx"), "model": st.get("smodel") or meta.get("model")}
        rows.append({**parent, **own, "id": sublog.stem, "sub": str(meta.get("agentType") or "subagent"), "cpu": 0, "mem": 0,
                     "started": started, "act": act, "state": "done" if meta.get("finished") else "working",
                     "title": str(meta.get("description") or ""), "log": sublog, "hook": None, "prompt": prompt,
                     "win": context_window(own), "repo": None, "edits": st.get("edits"),
                     "tok": totals({"": st}) if st else None})
    return rows


ORDER = {"needs": 0, "working": 1, "done": 2, "idle": 3}


def ours(p):
    """True for a helper plexonator started itself (a reviewer, the namer)."""
    try:
        return ONESHOT in p.environ()
    except psutil.Error:
        return False


def find_agents(names, procs, mux, tokens):
    """procs: pid -> Process, kept between calls so cpu_percent has a baseline."""
    found = {}
    for p in psutil.process_iter(["pid", "ppid", "name", "cmdline", "create_time"]):
        hit = agent_name(p.info["name"] or "", p.info["cmdline"] or [], names)
        if hit and "--no-session-persistence" not in (p.info["cmdline"] or []) and not ours(p):  # not our own helpers
            rec = load_json(CLAUDE_SESSIONS / f"{p.info['pid']}.json", None) if hit == "claude" else None
            if rec and rec.get("startedAt", 0) / 1000 < (p.info["create_time"] or 0) - 5:
                rec = None  # left by an earlier process with the same pid
            found[p.info["pid"]] = (hit, p, rec)
    # with Claude's records, a Claude process without one is its daemon or a spare, never an agent;
    # a background job runs in a process under other Claude processes, so the record decides, not the parent
    records = any(rec for _, _, rec in found.values())
    rows, now, labels = [], time.time(), load_json(names_file(), {})
    news, trees = load_json(digests_file(), {}), worktree_records()
    for pid, (name, p, rec) in found.items():
        if name == "claude" and records:
            if not rec:
                continue
        elif p.info["ppid"] in found:
            continue  # wrapper + child process: show one row
        q = procs.setdefault(pid, p)
        try:
            with q.oneshot():
                cpu, mem, cwd, started = q.cpu_percent(None), q.memory_info().rss, q.cwd(), q.create_time()
            # q itself: `tmux new-window claude`. WezTerm panes are keyed by tty instead of pid.
            pane = next((mux[a.pid] for a in [q, *q.parents()] if a.pid in mux), None) or mux.get(q.terminal(), {})
            if (rec or {}).get("kind") == "bg":
                pane = {}  # a background job has no pane: the one above it shows another session, never type there
        except psutil.Error:
            continue
        log = session_log(name, cwd, rec.get("sessionId") if rec else pane.get("sid"), tokens)
        st = tokens.get(name, {}).get(str(log), {}) if log else {}
        try:
            act = log.stat().st_mtime if log else None
        except OSError:
            act = None
        hook = load_json(config.STATE / f"{log.stem}.json", None) if log and name == "claude" else None
        label = labels.get(log.stem, {}) if log else {}
        state = agent_state(cpu, act, hook, now, BUSY.get((rec or {}).get("status")))
        win = context_window(st)
        rows.append({"id": pid, "name": name, "pid": pid, "cpu": cpu, "mem": mem, "cwd": cwd, "started": started,
                     "act": act, "state": state, "key": log.stem if log else None,
                     "stuck": stuck(state, st.get("calls"), act, cpu, 100 * st["ctx"] / win if st.get("ctx") else None, now),
                     "news": news.get(log.stem, []) if log else [],
                     "tree": next(({"path": path, **t} for path, t in trees.items() if cwd == path or cwd.startswith(path + "/")), None),
                     "where": pane.get("where", "") or ("background job" if (rec or {}).get("kind") == "bg" else ""),
                     "title": label.get("manual") or label.get("auto") or pane.get("title") or st.get("title")
                     or (rec or {}).get("name", ""), "named": bool(label.get("manual")), "target": pane.get("target"),
                     "log": log, "hook": hook, "model": st.get("model"), "ctx": st.get("ctx"),
                     "win": win, "repo": checkout(cwd), "edits": st.get("edits"),
                     # shortcut: a subagent's tokens show on its own row and are not added to its parent's
                     "tok": totals({"": st}) if st else None})
    for pid in set(procs) - set(found):
        del procs[pid]
    rows.sort(key=lambda r: (ORDER[r["state"]], -(r["act"] or 0)))
    return [row for r in rows for row in (r, *subagents(r, tokens, now))]  # each subagent right under its session


# ── names: set by the person, else what Haiku makes of their latest requests ──
def names_file():
    return config.CACHE.parent / "names.json"


def rename(r, name):
    """Name an agent's session by hand; an empty name goes back to the automatic one. False without a session log."""
    if not r.get("log"):
        return False
    names = load_json(names_file(), {})
    entry = {k: v for k, v in names.get(r["log"].stem, {}).items() if k != "manual"}
    names[r["log"].stem] = {**entry, **({"manual": name} if name else {})}
    save_json(names_file(), names)
    return True


def autoname(r, ask=None, every=600):
    """Give a Claude session a short name for what it works on now. Asks again only after the person wrote
    something new, at most every `every` seconds. ask(text) -> name; Haiku by default."""
    if r.get("sub") or r["name"] != "claude" or not r.get("log"):
        return
    key, now = r["log"].stem, time.time()
    entry = load_json(names_file(), {}).get(key, {})
    if entry.get("manual") or (entry.get("auto") and now - entry.get("at", 0) < every):
        return
    chat = read_chat(r["log"], r["name"], keep=400)  # a long run of tool steps can follow the last request
    asks = [m["text"][:400] for m in chat if m["role"] == "you"][-6:]
    if not asks or asks[-1] == entry.get("last"):
        return
    reply = next((m["text"][:400] for m in reversed(chat) if m["role"] == "agent"), "")
    text = ("A person works with a coding agent. Their requests, oldest first:\n" + "\n".join("- " + a for a in asks) +
            (f"\nThe agent's latest reply begins: {reply}" if reply else "") +
            "\n\nName what the agent works on now, in 2 to 5 words, so the person tells it apart from their other agents. "
            "Weigh the latest request most. Reply with the name only: no quotes, no full stop.")
    name = " ".join((ask or haiku)(text).split()).strip("\"'.")[:48]
    if name:
        names = load_json(names_file(), {})  # read again: a rename may have come in meanwhile
        if not names.get(key, {}).get("manual"):
            names[key] = {**names.get(key, {}), "auto": name, "at": now, "last": asks[-1]}
            save_json(names_file(), names)


ONESHOT = "PLEXONATOR_ONESHOT"  # set for the helpers we run ourselves, so they are never listed as agents


def oneshot(cmd, text, cwd=None, timeout=60):
    """Run a helper that answers once on standard output (the namer, a reviewer). "" when it fails."""
    try:
        r = subprocess.run(cmd, input=text, capture_output=True, text=True, errors="replace", timeout=timeout,
                           cwd=cwd or (str(config.CACHE.parent) if config.CACHE.parent.is_dir() else None),
                           env={**os.environ, ONESHOT: "1"})
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def haiku(text, lines=1):
    """Ask Claude Haiku one thing through the person's own Claude login: no tools, hooks, MCP or saved session."""
    exe = shutil.which("claude")
    if not exe:
        return ""
    out = oneshot([exe, "-p", "--model", "haiku", "--no-session-persistence", "--tools", "", "--strict-mcp-config",
                   "--setting-sources", ""], text)
    return "\n".join(out.splitlines()[-lines:]) if out else ""


# ── agent detail ────────────────────────────────────────────────────────────
def tool_line(name, args):
    """One line for a tool call: its name and the most telling argument."""
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            return f"{name} {args}"
    if isinstance(args, dict):
        args = next((args[k] for k in ("file_path", "command", "cmd", "pattern", "url", "query", "description", "prompt")
                     if args.get(k)), "")
    return f"{name} {args}".strip()


def claude_detail(d, out, side=False):
    if d.get("type") == "last-prompt":
        out.setdefault("prompt", d.get("lastPrompt"))
    elif d.get("type") == "assistant" and bool(d.get("isSidechain")) == side:
        out.setdefault("branch", d.get("gitBranch"))
        for block in reversed(d["message"].get("content") or []):
            if block.get("type") == "text" and block.get("text", "").strip():
                out.setdefault("reply", block["text"])
            elif block.get("type") == "tool_use":
                out.setdefault("tool", tool_line(block.get("name"), block.get("input")))


def codex_detail(d, out):
    p = d.get("payload") or {}
    kind = p.get("type")
    if kind == "message":
        text = " ".join(c.get("text", "") for c in p.get("content") or [] if isinstance(c, dict)).strip()
        if p.get("role") == "assistant" and text:
            out.setdefault("reply", text)
        elif p.get("role") == "user" and text and not text.startswith("<"):  # skip injected context blocks
            out.setdefault("prompt", text)
    elif kind == "user_message":
        out.setdefault("prompt", p.get("message"))
    elif kind in ("function_call", "custom_tool_call"):
        out.setdefault("tool", tool_line(p.get("name"), p.get("arguments", p.get("input"))))


def _tail(log, size):
    """The whole lines in the last `size` bytes of a log."""
    try:
        with open(log, "rb") as f:
            start = max(0, os.path.getsize(log) - size)
            f.seek(start)
            return f.read().split(b"\n")[1 if start else 0:]
    except OSError:
        return []


def claude_chat(d, side=False):
    if bool(d.get("isSidechain")) != side or d.get("isMeta") or d.get("type") not in ("user", "assistant"):
        return []
    content = d["message"].get("content")
    blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content or []
    out = []
    for b in blocks:
        text = (b.get("text") or "").strip()
        if b.get("type") == "text" and text and not text.startswith("<"):  # "<": commands, hook and system notes
            out.append({"role": "you" if d["type"] == "user" else "agent", "text": text})
        elif b.get("type") == "tool_use":
            out.append({"role": "tool", "text": tool_line(b.get("name"), b.get("input"))})
    return out


def codex_chat(d, side=False):
    p = d.get("payload") or {} if d.get("type") == "response_item" else {}
    if p.get("type") == "message" and p.get("role") in ("user", "assistant"):
        text = " ".join(c.get("text", "") for c in p.get("content") or [] if isinstance(c, dict)).strip()
        return [{"role": "you" if p["role"] == "user" else "agent", "text": text}] if text and not text.startswith("<") else []
    if p.get("type") in ("function_call", "custom_tool_call"):
        return [{"role": "tool", "text": tool_line(p.get("name"), p.get("arguments", p.get("input")))}]
    return []


def read_chat(log, name, side=False, keep=80, tails=(8_000_000, 64_000_000)):
    """The conversation at the end of a session log: [{role: you | agent | tool, text}], oldest first.
    Reads further back when the end holds few messages, as when screenshots fill it."""
    parse = claude_chat if name == "claude" else codex_chat
    for tail in tails:
        out = []
        for line in _tail(log, tail):
            # Claude's request copies and tool results with images are big and never a message
            if len(line) > 300_000 or b'"type":"api-request' in line[:200]:
                continue
            try:
                out += parse(json.loads(line), side)
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
        try:
            if len(out) >= keep or os.path.getsize(log) <= tail:
                break
        except OSError:
            break
    return out[-keep:]


def read_detail(log, name, tail=400_000, side=False):
    """Last prompt, reply and tool call from the end of a session log. Missing parts stay absent.
    side: the log is a Claude subagent's, where every line is marked as a sidechain."""
    out = {}
    lines = _tail(log, tail)
    parse = claude_detail if name == "claude" else codex_detail
    for line in reversed(lines):
        try:
            parse(json.loads(line), out, side) if side else parse(json.loads(line), out)
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        if all(out.get(k) for k in ("prompt", "reply", "tool")):
            break
    return out


# ── shared by the dashboard and the server ──────────────────────────────────
def press(r, key):
    """Press a key in an agent's pane. For an agent that waits on a question, enter takes the highlighted
    "Yes" and escape cancels. True when the pane took the key."""
    ok = send(r["target"], key=key)
    if ok and r["state"] == "needs" and r["log"]:
        state = config.STATE / f"{r['log'].stem}.json"  # no hook fires on an answer: record it ourselves
        hook = load_json(state, {})
        if key in ("up", "down"):
            save_json(state, {**hook, "moved": True})  # another option is highlighted now: enter is no plain yes
        else:
            if not hook.get("moved"):
                answered(hook.get("ask"), key == "enter")
            save_json(state, {"state": "working", "ts": time.time()}) if key == "enter" else state.unlink(missing_ok=True)
    return ok


class Watcher:
    """The agent rows, and the slow readers behind them: multiplexer layout and token logs."""

    def __init__(self, demo=None):
        self.demo = demo  # None, or a DEMO scenario name
        cached = load_json(config.CACHE, {})  # "v" bumps when the per-file fields change, forcing a rescan
        self.tokens = demo_tokens() if demo else cached if cached.get("v") == 2 else {"v": 2}
        self.status = "demo data" if demo else "scanning…"
        self.mux, self.procs = {}, {}

    def start(self):
        if not self.demo:
            threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        """Background thread: multiplexer layout and token logs change slowly and cost more to read."""
        cmux_pids = {}
        while True:
            self.mux = mux_map(cmux_pids)
            for prov, (root, feed) in SOURCES.items():
                files = self.tokens.setdefault(prov, {})
                paths = list(root.rglob("*.jsonl")) if root.is_dir() else []
                for i, p in enumerate(paths):
                    st = files.setdefault(str(p), {"off": 0, "days": {}})
                    before = st["off"]
                    scan_file(p, st, feed)
                    if st["off"] != before:
                        self.status = f"scanning {prov} {i + 1}/{len(paths)}"
                        if i % 25 == 0:
                            save_json(config.CACHE, self.tokens)  # first scan can be GBs: keep progress
            save_json(config.CACHE, self.tokens)
            self.status = "live"
            time.sleep(10)

    def rows(self, names):
        """names: the comma separated process names from the settings."""
        names = [n.strip() for n in names.split(",") if n.strip()]
        return conflicts(demo_agents(self.demo) if self.demo
                         else find_agents(names, self.procs, self.mux, self.tokens), time.time())

    def detail(self, r, lines=12):
        """(log details, the last lines on its pane) for one row."""
        if self.demo:
            return {**DEMO_DETAIL, "chat": DEMO_CHAT, "branch": r.get("branch"), **({"prompt": r["prompt"]} if r.get("sub") else {})}, \
                DEMO_PEEK if r["state"] == "needs" else ""
        d = read_detail(r["log"], r["name"], side=bool(r.get("sub"))) if r["log"] else {}
        d["chat"] = read_chat(r["log"], r["name"], side=bool(r.get("sub"))) if r["log"] else []
        if r.get("sub"):
            d["prompt"] = r.get("prompt")  # a subagent gets one prompt, at the start of its log
        return d, peek(r["target"], lines)
