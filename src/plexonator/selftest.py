"""--selftest: parsers, hooks, status rules and the UI, all on temp files and demo data."""
import asyncio
import contextlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import psutil
from textual import events
from textual.widgets import DataTable, Input

from . import config
from .agents import press
from .agents import agent_name, agent_state, autoname, checkout, conflicts, names_file, read_chat, read_detail, rename, subagents
from .cli import newer
from .config import DEFAULTS, load_json, save_json
from .fmt import STATES, ctx_pct, detail_text, dur, human
from .board import act, add, checked, claim, public, review, reviewer, suggest_checks, tasks, tick
from .digest import digests_file, make as make_digest, note as note_digest
from .health import nudge, stuck, tests
from .hooks import HOOK_EVENTS, hook, install_hooks
from .learn import NEED, accept, answered, answers_file, describe, main_repo, prefix, risk, rule, suggestions
from .work import changes, make, merge, parse, remove, worktree_of
from .mux import kitty_panes, peek, send, spawn, stop, wezterm_panes, zellij_panes
from .tokens import _day, codex_limits, feed_claude, feed_codex, totals
from .server import make_server, new_pairing, pair
from .demo import DEMO_CHANGES, DEMO_REVIEW, DEMO_SUGGESTIONS, DEMO_TASKS
from .ui import Changes, Choice, Detail, NewAgent, PairPhone, Plexonator, Reply, Rules, Tasks


def selftest():
    ts = "2026-01-02T12:00:00Z"
    day = _day(ts)
    st = {"off": 0, "days": {}}
    msg = lambda mid, out: json.dumps({"timestamp": ts, "message": {"id": mid, "usage": {
        "input_tokens": 1, "output_tokens": out, "cache_read_input_tokens": 10,
        "cache_creation_input_tokens": 100}}}).encode()
    for line in (msg("a", 5), msg("a", 7), msg("b", 2), b'{"usage" broken', b'{"text": "usage"}'):
        feed_claude(line, st)
    assert st["days"][day] == [2, 9, 20, 200], st  # repeated id "a" counted once, at its last value

    st = {"off": 0, "days": {}}
    ev = lambda i, c, o: json.dumps({"timestamp": ts, "payload": {"type": "token_count", "info": {
        "total_token_usage": {"input_tokens": i, "cached_input_tokens": c, "output_tokens": o}}}}).encode()
    for line in (ev(100, 60, 5), ev(100, 60, 5), ev(300, 200, 9), b'{"token_count": null}'):
        feed_codex(line, st)
    assert st["days"][day] == [100, 9, 200, 0], st  # repeated event adds nothing
    assert totals({"f": st}, "2027") == [0, 0, 0, 0]

    names = ["claude", "codex"]
    assert agent_name("claude", ["/x/claude"], names) == "claude"
    assert agent_name("node", ["node", "/x/bin/codex"], names) == "codex"
    assert agent_name("vim", ["vim", "codex"], names) is None
    assert agent_name("2.1.334", ["claude bg-spare", "--bg-spare", "/tmp/x.sock"], names) == "claude"  # a background job
    assert (human(999), human(1500), human(2_500_000), dur(59), dur(3700)) == ("999", "1.5K", "2.5M", "59s", "1h01m")
    listing = [{"id": 0, "is_plugin": True}, {"id": 0, "tab_position": 1, "tab_id": 3, "title": "claude"}]
    z = zellij_panes([(7, {"ZELLIJ_SESSION_NAME": "s", "ZELLIJ_PANE_ID": "0"}), (8, {"PATH": "x"})], lambda s: listing)
    assert z == {7: {"where": "zellij s:2", "title": "claude", "sid": None, "target": ["zellij", "s", "0", 3]}}, z
    w = wezterm_panes([{"tty_name": "/dev/pts/3", "tab_id": 4, "pane_id": 5, "title": "t"}, {"pane_id": 6}, "junk"])
    assert w == {"/dev/pts/3": {"where": "wezterm 4.5", "title": "t", "sid": None, "target": ["wezterm", 5, 4]}}, w
    k = kitty_panes([{"tabs": [{"id": 2, "windows": [{"id": 9, "pid": 11, "title": "t"}, {"id": 10}]}]}])
    assert k == {11: {"where": "kitty 2.9", "title": "t", "sid": None, "target": ["kitty", 9]}}, k
    assert wezterm_panes(None) == {} and kitty_panes(None) == {} and zellij_panes([], None) == {}
    selftest_agents()
    selftest_chat()
    selftest_conflicts()
    selftest_panes()
    selftest_names()
    selftest_health()
    real = config.CACHE, config.STATE
    tmp = Path(tempfile.mkdtemp())
    config.CACHE, config.STATE = tmp / "cache" / "tokens.json", tmp / "cache" / "state"  # none of this touches your own files
    try:
        selftest_learn(tmp)
        selftest_work(tmp)
        selftest_board(tmp)
    finally:
        config.CACHE, config.STATE = real
    selftest_server()
    real, config.CONFIG = config.CONFIG, Path(tempfile.mkdtemp()) / "config.json"  # the UI tests save settings: never the user's
    try:
        asyncio.run(selftest_settings())
        asyncio.run(selftest_phone())
        asyncio.run(selftest_phone_page())
    finally:
        config.CONFIG = real
    print("selftest ok")


def selftest_agents():
    """Hook events, the hook installer, state rules, and the detail reader, all on temp files."""
    tmp = Path(tempfile.mkdtemp())
    real, config.STATE = config.STATE, tmp / "state"
    try:
        send = lambda **d: hook(io.StringIO(json.dumps({"session_id": "s/1", **d})))
        send(hook_event_name="PermissionRequest", tool_name="Bash")
        assert load_json(config.STATE / "s1.json", {})["state"] == "needs"
        send(hook_event_name="Notification", message="Claude is waiting for your input")  # says nothing new
        assert load_json(config.STATE / "s1.json", {})["state"] == "needs"
        send(hook_event_name="Stop")
        assert load_json(config.STATE / "s1.json", {})["state"] == "done"
        send(hook_event_name="SessionEnd")
        assert not (config.STATE / "s1.json").exists()
        hook(io.StringIO("not json"))  # must not raise
    finally:
        config.STATE = real

    settings = tmp / "settings.json"
    other = {"hooks": [{"type": "command", "command": "echo hi"}]}
    settings.write_text(json.dumps({"model": "x", "hooks": {"Stop": [other]}}))
    install_hooks(settings)
    install_hooks(settings)  # twice: must not duplicate
    data = json.loads(settings.read_text())
    assert data["hooks"]["Stop"][0] == other and len(data["hooks"]["Stop"]) == 2, data["hooks"]["Stop"]
    assert set(data["hooks"]) == set(HOOK_EVENTS) and data["model"] == "x"
    install_hooks(settings, remove=True)
    assert json.loads(settings.read_text()) == {"model": "x", "hooks": {"Stop": [other]}}
    assert json.loads((tmp / "settings.json.plexonator-backup").read_text())["hooks"] == {"Stop": [other]}

    now = 1000.0
    assert agent_state(0, 900, {"state": "needs", "ts": 950}, now) == "needs"
    assert agent_state(0, 990, {"state": "needs", "ts": 950}, now) == "working"  # it moved on since asking
    assert agent_state(0, 900, {"state": "done", "ts": 950}, now) == "done"
    assert agent_state(0, 900, {"state": "working", "ts": 950}, now) == "working"  # quiet, but mid-turn
    assert agent_state(0, 100, {"state": "working", "ts": 100}, now) == "idle"  # stale: interrupted
    assert agent_state(0, 100, None, now) == "idle" and agent_state(50, None, None, now) == "working"
    # Claude's own process record: busy beats a stale log, idle beats CPU, a fresh question still wins
    assert agent_state(0, 100, {"state": "done", "ts": 100}, now, busy=True) == "working"
    assert agent_state(50, 990, None, now, busy=False) == "idle"
    assert agent_state(0, 900, {"state": "needs", "ts": 950}, now, busy=True) == "needs"

    log = tmp / "session.jsonl"
    log.write_text("\n".join(json.dumps(d) for d in (
        {"type": "assistant", "gitBranch": "main", "message": {"content": [{"type": "text", "text": "old reply"}]}},
        {"type": "last-prompt", "lastPrompt": "fix the bug"},
        {"type": "assistant", "gitBranch": "dev", "message": {"content": [
            {"type": "text", "text": "new reply"}, {"type": "tool_use", "name": "Edit", "input": {"file_path": "a.py"}}]}},
    )) + "\nbroken line\n")
    assert read_detail(log, "claude") == {"branch": "dev", "tool": "Edit a.py", "reply": "new reply", "prompt": "fix the bug"}
    log.write_text(json.dumps({"payload": {"type": "function_call", "name": "shell", "arguments": '{"cmd": "ls"}'}}) + "\n")
    assert read_detail(log, "codex") == {"tool": "shell ls"}
    assert read_detail(tmp / "missing", "claude") == {}
    selftest_subagents(tmp)

    hostile = "[/] [bold] $accent \\[x] print(a[\nb] end\\ ["  # log text must never be read as markup
    for state in STATES:  # with and without the optional fields
        for extra in ({}, {"ctx": 5000, "tok": [1, 2, 3, 4], "hook": {"message": hostile}, "model": hostile}):
            r = {"state": state, "title": hostile, "where": hostile, "pid": 1, "started": 0, "act": None,
                 "cwd": hostile, "win": 200_000, "clash": [(True, hostile), (False, hostile)], **extra}
            body = detail_text(r, {"prompt": hostile, "tool": hostile, "reply": hostile, "branch": hostile}, hostile, True)
            assert body.plain.count("[/] [bold] $accent") >= 9 and "LAST REPLY" in body.plain, body.plain
            assert "CLASH" in body.plain and "SHARED" in body.plain and "LIVE PANE" in body.plain and "y approve" in body.plain, body.plain

    files = {"a": {"limits_ts": "1", "limits": {"primary": {"used_percent": 5, "window_minutes": 300, "resets_at": 2000}}},
             "b": {"limits_ts": "2", "limits": {"primary": {"used_percent": 22, "window_minutes": 300, "resets_at": 2000},
                                                "secondary": {"used_percent": 9, "window_minutes": 10080, "resets_at": 500}}}}
    assert codex_limits(files, now) == [("5h", 22.0)]  # newest reading; the reset window is dropped
    assert ctx_pct({"ctx": 50_000, "win": 200_000}) == 25 and ctx_pct({"ctx": None, "win": 200_000}) is None


def selftest_subagents(tmp):
    """Running subagents and just-finished ones become rows under their session; old and dead ones do not."""
    now = time.time()
    session, folder = tmp / "proj" / "sid.jsonl", tmp / "proj" / "sid" / "subagents"
    (folder / "workflows").mkdir(parents=True)
    line = lambda **d: json.dumps({"timestamp": "2026-01-02T12:00:00Z", "isSidechain": True, **d})

    def make(name, age, **meta):
        log = folder / (name.replace("@", "agent-") + ".jsonl")
        log.write_text(line(type="user", message={"role": "user", "content": "find the bug"}) + "\n" + line(
            type="assistant", message={"content": [{"type": "text", "text": "found it"}]}) + "\n")
        os.utime(log, (now - age, now - age))
        log.with_suffix(".meta.json").write_text(json.dumps({"agentType": "Explore", "description": "Bug hunt", **meta}))
        return log
    running = make("@run", 5)
    make("workflows/@nested", 5, finished=True)
    make("@stale", 4000)  # never finished and silent: interrupted
    make("@old", 400, finished=True)
    st = {"off": 0, "days": {}}
    feed_claude(json.dumps({"timestamp": "2026-01-02T12:00:00Z", "isSidechain": True, "message": {
        "id": "a", "model": "m", "usage": {"input_tokens": 7, "output_tokens": 1}}}).encode(), st)
    assert st["sctx"] == 7 and st["smodel"] == "m" and "ctx" not in st, st
    parent = {"id": 1, "name": "claude", "pid": 1, "log": session, "where": "tmux a:1.0", "target": ["tmux", "%1"],
              "cwd": "/r", "repo": "/r", "cpu": 50, "mem": 9, "state": "needs", "hook": {"state": "needs"}}
    rows = subagents(parent, {"claude": {str(running): st}}, now)
    assert [(r["id"], r["state"]) for r in rows] == [("agent-run", "working"), ("agent-nested", "done")], rows
    r = rows[0]
    assert (r["sub"], r["title"], r["prompt"], r["ctx"], r["model"], r["target"], r["cpu"], r["repo"], r["hook"]) == \
        ("Explore", "Bug hunt", "find the bug", 7, "m", ["tmux", "%1"], 0, None, None), r
    assert r["tok"] == [7, 1, 0, 0] and r["started"] < now - 86400 and rows[1]["tok"] is None
    assert read_detail(running, "claude", side=True).get("reply") == "found it" and read_detail(running, "claude") == {}
    assert subagents({**parent, "name": "codex"}, {}, now) == [] and subagents({**parent, "log": None}, {}, now) == []


def selftest_chat():
    """The phone's chat: what was said and done, without commands, notes, tool output or subagent lines."""
    log = Path(tempfile.mkdtemp()) / "s.jsonl"
    say = lambda kind, content, **kw: json.dumps({"type": kind, "message": {"content": content}, **kw})
    log.write_text("\n".join([
        say("user", "fix the bug"), say("user", "<command-name>/clear</command-name>"), say("user", "noted", isMeta=True),
        say("assistant", [{"type": "thinking", "thinking": "hm"}, {"type": "text", "text": "On it."}]),
        say("assistant", [{"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]),
        say("user", [{"type": "tool_result", "content": "a.py"}]), say("assistant", [{"type": "text", "text": "side"}], isSidechain=True),
        '{"broken', json.dumps({"type": "api-request", "message": {"content": "x"}})]))
    assert read_chat(log, "claude") == [{"role": "you", "text": "fix the bug"}, {"role": "agent", "text": "On it."},
                                        {"role": "tool", "text": "Bash ls"}], read_chat(log, "claude")
    assert read_chat(log, "claude", side=True) == [{"role": "agent", "text": "side"}]
    # screenshots fill the end of the log: read further back, and skip the big lines unparsed
    image = say("user", [{"type": "tool_result", "content": [{"type": "image", "data": "A" * 400_000}]}])
    log.write_text("\n".join([say("user", "earlier")] + [image] * 3))
    assert read_chat(log, "claude", tails=(500_000, 2_000_000)) == [{"role": "you", "text": "earlier"}], read_chat(log, "claude")
    item =lambda p: json.dumps({"type": "response_item", "payload": p})
    log.write_text("\n".join([
        item({"type": "message", "role": "user", "content": [{"type": "input_text", "text": "<environment_context>"}]}),
        item({"type": "message", "role": "user", "content": [{"type": "input_text", "text": "go"}]}),
        item({"type": "function_call", "name": "shell", "arguments": '{"command": "make"}'}),
        item({"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "Done."}]}),
        json.dumps({"type": "event_msg", "payload": {"type": "user_message", "message": "go"}})]))
    assert read_chat(log, "codex") == [{"role": "you", "text": "go"}, {"role": "tool", "text": "shell make"},
                                       {"role": "agent", "text": "Done."}], read_chat(log, "codex")


def selftest_conflicts():
    """Edits are read from both log formats, and only a shared recent file is a severe clash."""
    now = time.time()
    stamp = lambda t: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))
    edit = lambda name, key, ts: json.dumps({"timestamp": stamp(ts), "message": {"id": name + key, "usage": {}, "content": [
        {"type": "text", "text": "x"}, {"type": "tool_use", "name": name, "input": {key: "/r/a.py"}}]}}).encode()
    a = {"off": 0, "days": {}}
    for line in (edit("Edit", "file_path", now), edit("Read", "file_path", now), edit("Write", "file_path", now - 9000),
                 json.dumps({"timestamp": stamp(now), "message": {"usage": {}, "content": "text"}}).encode()):
        feed_claude(line, a)
    assert list(a["edits"]) == ["/r/a.py"] and now - a["edits"]["/r/a.py"] < 2, a  # reads and old edits do not count
    b = {"off": 0, "days": {}, "cwd": "/r"}
    feed_codex(json.dumps({"timestamp": stamp(now), "payload": {"type": "custom_tool_call", "name": "apply_patch", "input":
               "*** Begin Patch\n*** Update File: a.py\n@@\n-x\n+y\n*** Add File: /r/new.py\n+z\n*** End Patch"}}).encode(), b)
    assert set(b["edits"]) == {"/r/a.py", "/r/new.py"}, b

    row = lambda pid, repo, st, log: {"name": "claude", "pid": pid, "where": "", "repo": repo, "edits": st.get("edits"), "log": log}
    rows = conflicts([row(1, "/r", a, "l1"), row(2, "/r", b, "l2"), row(3, "/r", {}, None), row(4, "/other", a, "l1")], now)
    assert rows[0]["clash"] == [(True, "claude (pid 2) also edited a.py"), (False, "claude (pid 3)")], rows[0]
    assert rows[3]["clash"] == [(True, "claude (pid 2) also edited a.py")], rows[3]  # pid 1 shares its log: not a clash
    assert not any(s for s, _ in conflicts(rows, now + 7200)[0]["clash"])  # edits age out, the shared checkout stays
    tmp = Path(tempfile.mkdtemp())
    (tmp / ".git").mkdir()
    (tmp / "src" / "pkg").mkdir(parents=True)
    assert checkout(str(tmp / "src" / "pkg")) == str(tmp) and checkout("/proc") == "/proc"


@contextlib.contextmanager
def private_tmux():
    """A tmux server of our own with one pane running cat; yields that pane's id."""
    real = {k: os.environ.get(k) for k in ("TMUX", "TMUX_TMPDIR", "CMUX_TUI_SOCKET")}
    os.environ.pop("TMUX", None)
    os.environ.pop("CMUX_TUI_SOCKET", None)  # starting agents must go to this tmux, not to a cmux we run in
    os.environ["TMUX_TMPDIR"] = tempfile.mkdtemp()
    try:
        yield subprocess.run(["tmux", "new-session", "-d", "-x", "80", "-y", "24", "-P", "-F", "#{pane_id}", "cat"],
                             capture_output=True, text=True).stdout.strip()
    finally:
        subprocess.run(["tmux", "kill-server"], capture_output=True)
        for k, v in real.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def wait_for(check, seconds=5):
    deadline = time.time() + seconds
    while not check() and time.time() < deadline:
        time.sleep(0.05)
    return check()


def selftest_panes():
    """Type into a real tmux pane and read it back, on a private tmux server. Skipped without tmux."""
    assert peek(None) == "" and not send(None, "x") and not send(["zellij", "s", "0", 1], "x", "enter")
    if not shutil.which("tmux"):
        return
    with private_tmux() as pane:
        text = "it's -l \\n [b] $HOME; ok"  # must arrive as typed: no shell, no tmux key names
        assert send(["tmux", pane], text, "enter") and not send(["tmux", "%999"], "x")
        # typed once, echoed by cat once
        assert wait_for(lambda: peek(["tmux", pane]).count(text) == 2), peek(["tmux", pane])
        # stop closes the agent's pane and ends its process; the other pane stays
        other = subprocess.run(["tmux", "split-window", "-d", "-P", "-F", "#{pane_id} #{pane_pid}", "-t", pane, "sleep", "300"],
                               capture_output=True, text=True).stdout.split()
        q = psutil.Process(int(other[1]))
        assert stop({"pid": q.pid, "started": q.create_time(), "target": ["tmux", other[0]]})
        assert not q.is_running() and other[0] not in subprocess.run(["tmux", "list-panes", "-a", "-F", "#{pane_id}"],
                                                                     capture_output=True, text=True).stdout
    loose = subprocess.Popen(["sleep", "300"])  # no pane known: the process alone
    q = psutil.Process(loose.pid)
    assert stop({"pid": q.pid, "started": q.create_time(), "target": None}) and loose.wait(5) is not None
    assert stop({"pid": q.pid, "started": q.create_time() - 100, "target": None})  # a reused pid is never touched


def selftest_names():
    """A name given by hand wins; otherwise Haiku names the session again after each new request, at most so often."""
    real, config.CACHE = config.CACHE, Path(tempfile.mkdtemp()) / "tokens.json"
    try:
        log = Path(tempfile.mkdtemp()) / "abc.jsonl"
        say = lambda kind, text: json.dumps({"type": kind, "message": {"content": text}})
        log.write_text("\n".join([say("user", "fix login"), say("assistant", [{"type": "text", "text": "Done."}])]))
        r, asked = {"name": "claude", "log": log}, []
        ask = lambda text: asked.append(text) or "\"Login Fix.\""
        autoname(r, ask)
        assert load_json(names_file(), {})["abc"]["auto"] == "Login Fix" and "fix login" in asked[0] and "Done." in asked[0]
        autoname(r, ask, every=0)
        assert len(asked) == 1  # nothing new asked: no new question
        with open(log, "a") as f:
            f.write("\n" + say("user", "now the signup page"))
        autoname(r, ask)
        assert len(asked) == 1  # new request, but named a moment ago
        autoname(r, ask, every=0)
        assert len(asked) == 2 and "now the signup page" in asked[1]
        assert rename(r, "Auth work") and not rename({"log": None}, "x")
        autoname(r, ask, every=0)
        assert len(asked) == 2 and load_json(names_file(), {})["abc"]["manual"] == "Auth work"
        rename(r, "")
        assert load_json(names_file(), {})["abc"] == {"auto": "Login Fix", "at": load_json(names_file(), {})["abc"]["at"],
                                                      "last": "now the signup page"}
        autoname({"name": "claude", "log": log, "sub": "x"}, ask, every=0)  # a subagent: never
        assert len(asked) == 2
    finally:
        config.CACHE = real


def selftest_learn(tmp):
    """Permission questions become rules only for plain, harmless commands, after enough yeses in a row."""
    assert prefix("npm run test -- --watch 2>&1 | tail -5") == ["npm", "run", "test"] and prefix("git status") == ["git", "status"]
    assert prefix("cd x && npm test") is None and prefix("npm test > out.txt") is None and prefix("FOO=1 npm test") is None
    assert prefix("npm test | sh") is None and prefix("python -m pytest -q") == ["python", "-m", "pytest"]
    assert rule("Bash", {"command": "npm test"}) == ("Bash(npm test:*)", "npm test")
    assert rule("Bash", {"command": "git push origin main"}) is None and rule("Bash", {"command": "rm -rf build"}) is None
    assert rule("Bash", {"command": "python deploy.py"}) is None and rule("Bash", {"command": "git"}) is None
    assert rule("Edit", {"file_path": "a"}) == ("Edit", "file edits") and rule("Read", {"file_path": "a"}) is None
    assert rule("WebFetch", {"url": "https://docs.python.org/3/"}) == ("WebFetch(domain:docs.python.org)", "fetching docs.python.org")
    assert (risk("Bash", {"command": "git status"}), risk("Bash", {"command": "npm install left-pad"}),
            risk("Bash", {"command": "ls; rm -rf /"}), risk("Read", {}), risk("Bash", {"command": "git push --force"})) == \
        ("low", "normal", "high", "low", "high")
    repo = tmp / "repo"
    (repo / ".git").mkdir(parents=True)
    (repo / ".plexonator" / "worktrees" / "w1").mkdir(parents=True)
    (repo / ".plexonator" / "worktrees" / "w1" / ".git").write_text(f"gitdir: {repo}/.git/worktrees/w1\n")
    assert main_repo(str(repo / ".plexonator" / "worktrees" / "w1" / "src")) == str(repo) == main_repo(str(repo)) and main_repo("/proc") == ""
    ask = describe("Bash", {"command": "npm test", "description": "Run tests"}, str(repo))
    assert ask["rule"] == "Bash(npm test:*)" and ask["risk"] == "low" and ask["repo"] == str(repo) and ask["note"] == "Run tests"
    for _ in range(NEED - 1):
        answered(ask, True)
    assert suggestions() == []
    answered(ask, False)  # a no starts the count again
    for _ in range(NEED):
        answered(ask, True)
    answered(describe("Bash", {"command": "rm x"}, str(repo)), True)  # no rule: nothing is kept
    found = suggestions()
    assert [(x["rule"], x["count"], x["project"]) for x in found] == [("Bash(npm test:*)", NEED, "repo")], found
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.local.json").write_text('{"permissions": {"allow": ["Bash(ls:*)"]}, "env": {"A": "1"}}')
    assert accept(str(repo), "Bash(npm test:*)") and suggestions() == []
    saved = json.loads((repo / ".claude" / "settings.local.json").read_text())
    assert saved == {"permissions": {"allow": ["Bash(ls:*)", "Bash(npm test:*)"]}, "env": {"A": "1"}}, saved
    assert json.loads((repo / ".plexonator" / "worktrees" / "w1" / ".claude" / "settings.local.json").read_text())["permissions"]["allow"] == ["Bash(npm test:*)"]
    (repo / ".claude" / "settings.local.json").write_text("{broken")
    assert not accept(str(repo), "Edit") and (repo / ".claude" / "settings.local.json").read_text() == "{broken"
    # the hook: a question is kept with what was asked; the tool running next is a yes, a new prompt a no
    event = lambda name, **kw: hook(io.StringIO(json.dumps({"session_id": "s1", "hook_event_name": name, "cwd": str(repo), **kw})))
    state = lambda: load_json(config.STATE / "s1.json", {})
    before = len(answers_file().read_text().splitlines())
    event("PermissionRequest", tool_name="Bash", tool_input={"command": "git status"})
    asked = state()["ts"]
    event("Notification", message="Claude needs your permission", notification_type="permission_prompt")
    assert state()["ask"]["label"] == "git status" and state()["ts"] == asked and state()["message"] == "Claude needs your permission"
    event("PostToolUse", tool_name="Bash", tool_input={"command": "git status"})
    assert "ask" not in state() and state()["state"] == "working"
    event("PermissionRequest", tool_name="Bash", tool_input={"command": "git status"})
    event("UserPromptSubmit", prompt="no")
    event("Stop", last_assistant_message="All done.")
    lines = [json.loads(l) for l in answers_file().read_text().splitlines()[before:]]
    assert [(l["rule"], l["ok"]) for l in lines] == [("Bash(git status:*)", True), ("Bash(git status:*)", False)], lines
    assert state()["reply"] == "All done." and state()["state"] == "done"


def selftest_health():
    """Tool results from the log say when an agent goes in circles; a call you turned down is no failure."""
    st, ts = {"off": 0, "days": {}}, datetime.now(timezone.utc).isoformat()
    use = lambda i, cmd: json.dumps({"timestamp": ts, "message": {"id": f"m{i}", "usage": {}, "content": [
        {"type": "tool_use", "id": f"t{i}", "name": "Bash", "input": {"command": cmd}}]}}).encode()
    result = lambda i, err, text="boom": json.dumps({"type": "user", "timestamp": ts, "message": {"content": [
        {"type": "tool_result", "tool_use_id": f"t{i}", "is_error": err, "content": text}]}}).encode()
    for i in range(4):
        feed_claude(use(i, "npm test"), st)
        feed_claude(result(i, i != 1, "The user doesn't want to proceed" if i == 0 else "boom"), st)
    assert [(c[0], c[1]) for c in st["calls"]] == [("Bash npm test", 0), ("Bash npm test", 1), ("Bash npm test", 1)] and not st["pend"], st
    now = st["calls"][-1][2]
    assert stuck("working", st["calls"], now, 0, 40, now) is None and tests(st["calls"], 0) == "failed" and tests(st["calls"], now + 1) is None
    feed_claude(use(9, "npm test"), st)
    feed_claude(result(9, True), st)
    found = stuck("working", st["calls"], now, 0, 40, now)
    assert found["kind"] == "loop" and "npm test" in found["text"] and "3 times" in found["text"] and "npm test" in nudge(found), found
    assert stuck("done", st["calls"], now, 0, 40, now) is None and stuck("done", [], now, 0, 93, now)["kind"] == "context"
    assert stuck("working", [], now - 1500, 0, 10, now)["kind"] == "quiet" and stuck("working", [], now - 1500, 50, 10, now) is None
    assert stuck("needs", [], now, 0, 95, now) is None
    many = [[f"Bash step{i}", 1, now] for i in range(5)]
    assert stuck("working", many, now, 0, 10, now)["kind"] == "errors" and stuck("working", many, now + 2000, 0, 10, now + 2000) is None


def selftest_work(tmp):
    """A worktree per agent, what changed in it, and merging it back: on a real git repository."""
    if not shutil.which("git"):
        return
    repo = tmp / "proj"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "a.py").write_text("a = 1\n")
    run = lambda *args, cwd=repo: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=cwd,
                                                 capture_output=True, text=True)
    run("init", "-q", "-b", "main")
    run("config", "user.name", "t")
    run("config", "user.email", "t@example.com")
    run("add", "-A")
    run("commit", "-qm", "init")
    assert make(str(tmp), "x") == (None, "That folder is not in a git repository.") and changes(str(tmp)) is None
    start, branch = make(str(repo / "src"), "Fix the Login!")
    assert start == str(repo / ".plexonator" / "worktrees" / "fix-the-login" / "src") and branch == "plex/fix-the-login", (start, branch)
    assert make(str(repo), "Fix the login")[1] == "plex/fix-the-login-2" and run("status", "--short").stdout == ""
    assert worktree_of(start)["base"] == "main" and worktree_of(str(repo)) is None and main_repo(start) == str(repo)
    (Path(start) / "a.py").write_text("a = 2\nb = 3\n")
    (Path(start) / "new.txt").write_text("hello\n")
    found = changes(start)
    assert (found["worktree"], found["base"], found["branch"], found["add"], found["del"]) == (True, "main", "plex/fix-the-login", 3, 1), found
    assert [(f["path"], f["status"]) for f in found["files"]] == [("src/a.py", "changed"), ("src/new.txt", "new")]
    assert found["files"][0]["hunks"][0]["lines"] == [["-", 1, 0, "a = 1"], ["+", 0, 1, "a = 2"], ["+", 0, 2, "b = 3"]]
    assert changes(str(repo))["files"] == [] and changes(str(repo))["hash"] == ""
    files, cut = parse("diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -1,3 +1,3 @@ def f():\n a\n-b\n+c\n d\n", limit=2)
    assert cut and files[0]["add"] == 1 and files[0]["del"] == 1 and len(files[0]["hunks"][0]["lines"]) == 2 and files[0]["hunks"][0]["head"] == "def f():"
    # a second task starts from the first one's work and merges back into it; then the first into main
    second, _ = make(start, "follow up")
    assert worktree_of(second)["base"] == "plex/fix-the-login" and worktree_of(second)["trunk"] == "main"
    (Path(second) / "c.txt").write_text("c\n")
    assert merge(second, "Follow up") == (True, "Merged 1 commit into plex/fix-the-login.") and (Path(start) / "c.txt").exists()
    assert merge(start, "Fix the login")[0] and (repo / "src" / "a.py").read_text() == "a = 2\nb = 3\n" and (repo / "src" / "c.txt").exists()
    assert merge(start, "again") == (False, "There is nothing to merge: it changed no file.")
    assert merge(str(repo), "x")[0] is False
    # a conflict is reported, and the main checkout is left as it was
    other, _ = make(str(repo), "clash")
    (Path(other) / "src" / "a.py").write_text("a = 9\n")
    (repo / "src" / "a.py").write_text("a = 7\n")
    run("commit", "-qam", "main moves")
    done, why = merge(other, "Clash")
    assert not done and "conflicts with main in src/a.py" in why and run("status", "--short").stdout == "", why
    assert remove(other) and remove(second) and remove(start) and not remove(start)
    assert sorted(run("branch", "--format=%(refname:short)").stdout.split()) == ["main", "plex/fix-the-login-2"]


def selftest_board(tmp):
    """Tasks start when their turn comes, follow each other, and a failing check goes back to the agent."""
    started, told, checks = [], [], []
    start = lambda t, base: (started.append((t["title"], base and base["title"])) or (str(tmp), "plex/" + t["id"], ""))
    tell = lambda r, text: told.append((r["pid"], text)) or True
    step = lambda rows, now: tick(rows, start, tell, lambda t: checks.append(t["id"]), parallel=1, now=now)
    row = lambda pid, state, started_at, **kw: {"pid": pid, "name": "claude", "cwd": str(tmp), "started": started_at, "state": state,
                                               "act": started_at, "key": f"k{pid}", **kw}
    a = add("Build the thing", str(tmp), "claude", check="make test")
    b = add("Document it", str(tmp), "claude", after=[a["id"]])
    c = add("Unrelated", str(tmp), "claude")
    state = lambda t: next(x for x in tasks() if x["id"] == t["id"])
    step([], 100)
    assert started == [("Build the thing", None)] and state(a)["state"] == "starting" and state(c)["note"] == "Waits for a free slot"
    assert state(b)["note"] == "After “Build the thing”"
    step([row(7, "working", 50)], 101)  # an agent from before the task is not it
    assert state(a)["state"] == "starting"
    step([row(8, "working", 101)], 102)
    assert state(a)["state"] == "running" and state(a)["pid"] == 8
    step([row(8, "working", 101)], 110)
    assert step([row(8, "done", 101)], 120) == [] and state(a)["state"] == "checking" and checks == [a["id"]]
    checked(a["id"], False, "FAIL test_x\nline 2", [row(8, "done", 101, target=["tmux", "%1"])], tell, now=121)
    assert state(a)["state"] == "running" and "make test" in told[0][1] and "FAIL test_x" in told[0][1] and state(a)["tries"] == 1
    step([row(8, "working", 101)], 130)
    step([row(8, "done", 101)], 140)
    events = checked(a["id"], True, "", [row(8, "done", 101)], tell, now=141)
    assert [(t["title"], e) for t, e in events] == [("Build the thing", "done")] and state(a)["note"] == "make test passed"
    step([row(8, "done", 101)], 150)  # b follows a, from a's work; c still waits for the one slot
    assert started[1] == ("Document it", "Build the thing") and state(b)["state"] == "starting" and state(c)["state"] == "queued"
    assert step([], 300)[0][1] == "failed" and state(b)["note"] == "The agent did not start"
    step([], 301)
    assert state(c)["state"] == "starting"
    step([row(9, "working", 301)], 302)
    events = step([], 303)  # the agent is gone after it worked: that is done
    assert state(c)["state"] == "done" and events[0][1] == "done"
    # a task for an agent that already runs: typed into it once it is free
    d = add("Also fix the typo", str(tmp), "claude", to="k8")
    step([row(8, "working", 101)], 310)
    assert state(d)["note"] == "Waits for that agent to be free" and len(told) == 1
    step([row(8, "idle", 101)], 311)
    assert state(d)["state"] == "running" and told[1] == (8, "Also fix the typo")
    assert act(d["id"], "cancel") and state(d)["state"] == "canceled" and act(d["id"], "retry") and state(d)["state"] == "queued"
    assert act(a["id"], "delete") and not act("nope", "cancel") and state(b)["after"] == []
    listed = public(state(b), {t["id"]: t for t in tasks()})
    assert listed["project"] == tmp.name and listed["state"] == "failed" and listed["after"] == []
    (tmp / "package.json").write_text('{"scripts": {"test": "x", "lint": "y"}}')
    assert suggest_checks(str(tmp)) == ["npm test", "npm run lint"] and suggest_checks("/nonexistent") == []
    assert claim() and reviewer("off", "claude") is None and reviewer("nope", "claude") is None
    said = []
    assert review("claude", str(tmp), "diff --git a/x b/x", "Fix x", lambda cmd, text, cwd, timeout: said.append(text) or "x.py:1 bug") == "x.py:1 bug"
    assert "The task was: Fix x" in said[0] and "diff --git a/x b/x" in said[0]
    # the digest of a finished turn: the agent's last words when Haiku is not asked
    entry = make_digest({"cwd": str(tmp), "hook": {"reply": "Done. " + "x" * 300}}, {"edits": {"/r/a.py": 500, "/r/old.py": 5},
                        "calls": [["Bash npm test", 0, 450]]}, 400, {"prompt": "Fix  it"})
    assert entry["files"] == ["a.py"] and entry["tests"] == "passed" and entry["asked"] == "Fix it" and entry["text"].startswith("Done.") and len(entry["text"]) < 240
    note_digest("k1", entry)
    assert load_json(digests_file(), {})["k1"][0]["files"] == ["a.py"]


def selftest_server():
    """--serve over real HTTP: pairing, what each level may do, and typing into a real tmux pane."""
    assert newer("0.10.0", "0.9.9") and not newer("0.3.0", "0.3.0") and not newer("0.2.9", "0.3.0")
    tmp = Path(tempfile.mkdtemp())
    real = config.REMOTE, config.CONFIG, config.CACHE, config.STATE
    config.REMOTE, config.CONFIG, config.CACHE, config.STATE = tmp / "remote.json", tmp / "config.json", tmp / "c" / "t.json", tmp / "state"
    httpd = make_server(0, demo="busy")
    remote, base = httpd.remote, f"http://127.0.0.1:{httpd.server_address[1]}"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    def call(path, body=None, token=None, origin=None):
        headers = {"Cookie": f"plexonator={token}"} if token else {}
        request = urllib.request.Request(base + path, None if body is None else json.dumps(body).encode(),
                                         {**headers, **({"Origin": origin} if origin else {})})
        try:
            with urllib.request.urlopen(request, timeout=10) as r:
                return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def device(level):
        """Pair a device over HTTP and return its token."""
        status, _, headers = call("/api/pair", {"code": new_pairing(level), "name": "phone\x1b[31m"}, origin=base)
        assert status == 200 and "HttpOnly; SameSite=Strict" in headers["Set-Cookie"], (status, headers)
        return headers["Set-Cookie"].split(";")[0].split("=", 1)[1]
    try:
        remote.refresh()
        status, body, headers = call("/")
        assert status == 200 and b"<main>" in body and "script-src 'self'" in headers["Content-Security-Policy"]
        assert call("/api/agents")[0] == 401 and call("/api/agents", token="guess")[0] == 401 and call("/../etc/passwd")[0] == 404

        code = new_pairing("view")
        assert all(pair("000000", "x") is None for _ in range(5)) and pair(code, "x") is None  # five wrong tries end the code
        assert oct(config.REMOTE.stat().st_mode & 0o777) == "0o600"
        viewer = device("view")
        saved = load_json(config.REMOTE, {})
        assert list(saved["devices"]) == ["phone [31m"] and "pair" not in saved and viewer not in config.REMOTE.read_text(), saved
        seen = json.loads(call("/api/agents", token=viewer)[1])
        assert seen["level"] == "view" and seen["launch"] is None and len(seen["agents"]) == 11 and seen["agents"][3]["sub"], seen
        row = seen["agents"][0]
        one = json.loads(call(f"/api/agents/{row['id']}", token=viewer)[1])
        assert one["state"] == "needs" and one["asked"] == row["asked"] and "Do you want to proceed?" in one["screen"], one
        assert call(f"/api/agents/{row['id']}/key", {"key": "enter"}, viewer)[0] == 403  # view only
        assert call("/api/launch", {}, viewer)[0] == 403 and call("/api/agents/nope", token=viewer)[0] == 404

        replier = device("reply")
        assert call(f"/api/agents/{row['id']}/reply", {"text": "x"}, replier, origin="https://evil.example")[0] == 403
        assert call(f"/api/agents/{row['id']}/reply", {"text": "x"}, replier)[0] == 409  # demo agents have no pane
        assert call(f"/api/agents/{row['id']}/reply", [1], replier)[0] == 400
        if shutil.which("tmux"):
            with private_tmux() as pane:
                agent = {**remote.watch.rows("")[0], "id": 7, "target": ["tmux", pane], "log": None, "hook": {"ts": 5.5}}
                remote.rows = [agent, {**agent, "id": "agent-x", "sub": "Explore"}]
                key = lambda asked, key="enter", who=7: call(f"/api/agents/{who}/key", {"key": key, "asked": asked}, replier)[0]
                assert key(1.0) == 409 and key(5.5, "f1") == 400 and key(5.5, who="agent-x") == 409  # a new question; no such key; a subagent
                assert call("/api/agents/7/reply", {"text": " one\ntwo\x1b[2J "}, replier)[0] == 200  # control characters never reach the pane
                assert wait_for(lambda: peek(["tmux", pane]).count("one two [2J") == 2), peek(["tmux", pane])
                assert key(5.5) == 200 and press({**agent, "target": ["tmux", "%999"]}, "enter") is False
                assert call("/api/agents/7/stop", {}, replier)[0] == 403  # stopping needs the launch level
                assert call("/api/agents/7/name", {"name": "x"}, viewer)[0] == 403 and call("/api/agents/7/name", {"name": "x"}, replier)[0] == 409
                assert call("/api/agents/agent-x/name", {"name": "x"}, replier)[0] == 400  # no log: nowhere to keep it; a subagent
                log = (config.CACHE.parent / "remote.log").read_text()
                assert log.count("phone [31m 2\treply\tclaude") == 1 and log.count("\tenter\t") == 1 and "two" not in log, log

                starter = device("launch")
                save_json(config.CONFIG, {"folders": f"{tmp}, /nonexistent", "agents": "cat,no-such-agent"})
                remote.refresh()
                options = json.loads(call("/api/agents", token=starter)[1])["launch"]
                assert options["agents"] == ["cat"] and options["recent"] == [str(tmp)], options
                (tmp / "sub dir").mkdir()
                (tmp / ".hidden").mkdir()
                listing = json.loads(call("/api/folders", {"path": str(tmp)}, starter)[1])
                assert listing == {"path": str(tmp), "parent": str(tmp.parent), "dirs": ["c", "sub dir"], "repo": False, "checks": []}, listing
                assert call("/api/folders", {"path": "/nonexistent"}, starter)[0] == 404
                assert call("/api/folders", {"path": str(tmp)}, replier)[0] == 403
                # the board, the rules and the settings over HTTP: only a device that may start agents changes them
                seen = json.loads(call("/api/agents", token=starter)[1])
                assert len(seen["tasks"]) == len(DEMO_TASKS) and seen["suggestions"] == DEMO_SUGGESTIONS and seen["settings"]["parallel"] == 3
                asking = next(x for x in seen["agents"] if x["state"] == "needs")
                assert asking["ask"]["tool"] == "Bash" and asking["ask"]["text"] and "rule" not in asking["ask"], asking["ask"]
                assert any(x["stuck"] and x["stuck"]["fixes"][0]["label"] for x in seen["agents"]) and any(x["news"] for x in seen["agents"])
                assert json.loads(call("/api/agents", token=replier)[1])["suggestions"] == []
                queue = lambda who=starter, **body: call("/api/tasks", {"prompt": "Do it", "folder": str(tmp), "agent": "cat", **body}, who)
                assert queue(replier)[0] == 403 and queue(prompt=" ")[0] == 400 and queue(agent="sh")[0] == 400 and queue(to="gone")[0] == 400
                status, body, _ = queue(check="true", after=["nope"])
                made = tasks()[-1]
                assert status == 200 and made["id"] == json.loads(body)["id"] and made["after"] == [] and made["check"] == "true", made
                act_on = lambda what: call(f"/api/tasks/{made['id']}/{what}", {}, starter)[0]
                assert (act_on("cancel"), act_on("cancel"), act_on("retry"), act_on("delete"), act_on("delete")) == (200, 409, 200, 200, 409)
                assert call("/api/settings", {"parallel": 2, "review": "off", "worktrees": False}, starter)[0] == 200
                assert load_json(config.CONFIG, {})["parallel"] == 2 and remote.cfg["review"] == "off" and remote.cfg["agents"] == "cat,no-such-agent"
                assert call("/api/settings", {"parallel": 99}, starter)[0] == 400 and call("/api/settings", {"parallel": 1}, replier)[0] == 403
                assert call("/api/suggestions/nope", {"accept": True}, starter)[0] == 404
                assert "files" in json.loads(call(f"/api/agents/{asking['id']}/changes", token=viewer)[1])
                assert call(f"/api/agents/{asking['id']}/merge", {}, replier)[0] == 403 and call(f"/api/agents/{asking['id']}/always", {}, replier)[0] == 403
                assert call(f"/api/agents/{asking['id']}/fix", {"kind": "nudge"}, viewer)[0] == 403
                assert call(f"/api/agents/{asking['id']}/always", {"asked": 1}, starter)[0] == 409  # not the question on screen
                start = lambda **body: call("/api/launch", {"folder": str(tmp / "sub dir"), "agent": "cat", **body}, starter)
                assert start(folder="/nonexistent")[0] == 400 and start(agent="sh")[0] == 400  # sh: not in the settings
                assert start(prompt="--help")[0] == 502  # tmux passes the prompt as an argument
                status, body, _ = start()  # no prompt: cat would take it as a file name and exit
                assert status == 200 and "sub-dir-" in json.loads(body)["message"], body
                assert call("/api/launch", {"folder": str(tmp), "agent": "cat"}, replier)[0] == 403
                windows = subprocess.run(["tmux", "list-windows", "-a", "-F", "#{window_name} #{pane_current_path}"],
                                         capture_output=True, text=True).stdout.splitlines()
                assert len(windows) == 2 and windows[1].startswith("sub-dir-") and windows[1].endswith(f" {tmp}/sub dir"), windows
            assert spawn(str(tmp), "no-such-agent")[0] is False and spawn("/nonexistent", "cat")[0] is False
        assert call("/api/unpair", {}, viewer)[0] == 200 and call("/api/agents", token=viewer)[0] == 401
        assert call("/api/agents", token=replier)[0] == 200
    finally:
        httpd.shutdown()
        config.REMOTE, config.CONFIG, config.CACHE, config.STATE = real


async def selftest_phone_page():
    """The Phone setting serves the page from the dashboard and offers a QR code; off frees the port."""
    from . import server
    tmp = Path(tempfile.mkdtemp())
    real = config.REMOTE, config.CONFIG, server.tailscale_ip, server.secure_url
    config.REMOTE, config.CONFIG = tmp / "remote.json", tmp / "config.json"
    server.tailscale_ip = lambda: "127.0.0.2"  # never touch the real Tailscale; 127.0.0.2 stands in for its address
    server.secure_url = lambda port, setup=True: None
    try:
        app = Plexonator(demo="calm")
        app.cfg = {**DEFAULTS, "phone": True, "port": 0}
        async with app.run_test(size=(120, 45)) as pilot:
            for _ in range(50):  # Tailscale is asked on a thread
                await pilot.pause(0.05)
                if isinstance(app.screen, PairPhone):
                    break
            assert isinstance(app.screen, PairPhone), app.screen  # nothing paired yet: the QR comes up by itself
            assert "▀" in app.screen.qr or "█" in app.screen.qr
            port = app.phone[0].server_address[1]
            with urllib.request.urlopen(f"http://127.0.0.2:{port}/", timeout=5) as r:
                assert b"<main>" in r.read()
            remote = app.phone[0].remote
            assert remote.handle("POST", ["handoff"], {}, "phone", "reply")[0] == 409  # no https yet
            remote.https = "https://pc.example.ts.net"
            status, out = remote.handle("POST", ["handoff"], {}, "phone", "reply")
            code = out["url"].split("#pair=")[1]
            assert status == 200 and out["url"].startswith("https://pc.example.ts.net/#pair=") and pair(code, "app"), out
            await pilot.press("escape")
            app.cfg["phone"] = False
            app.apply_config()
            assert app.phone is None
            app.cfg.update(phone=True, port=port)  # straight back on: the same port must be free again
            app.apply_config()
            assert app.phone, "port still taken after Phone off"
            second = Plexonator(demo="calm")  # a second dashboard leaves the page to the first, quietly
            second.cfg = {**DEFAULTS, "phone": True, "port": port}
            async with second.run_test(size=(120, 45)):
                assert second.phone == [] and second.phone_url == f"http://127.0.0.2:{port}", second.phone
            app.cfg["phone"] = False
            app.apply_config()
    finally:
        config.REMOTE, config.CONFIG, server.tailscale_ip, server.secure_url = real


async def selftest_phone():
    """At a phone's width the table drops to four columns and the system panels step aside."""
    app = Plexonator(demo="busy")
    app.cfg = dict(DEFAULTS)
    async with app.run_test(size=(46, 30)) as pilot:
        await pilot.pause()
        table = app.main.query_one("#agents", DataTable)
        assert [str(c.label) for c in table.columns.values()] == ["", "AGENT", "TASK", "CTX"], table.columns
        assert not app.main.query_one("#top").display and table.size.width <= 46 and table.virtual_size.width <= 46, table.virtual_size
        await pilot.click("#agents", offset=(10, 4))  # one tap opens an agent
        await pilot.pause()
        assert isinstance(app.screen, Detail) and app.screen.query_one("#detail").size.width <= 46, app.screen
        keys = {k.key: k for k in app.screen.query("FooterKey")}
        assert list(keys) == ["escape", "g", "y", "n", "r", "d"], keys  # tappable: the phone keyboard may be hidden
        await pilot.click(keys["escape"])
        await pilot.pause()
        assert app.screen is app.main
        await pilot.press("s")
        before = app.cfg["refresh"]
        await pilot.click("#set-refresh")
        assert app.cfg["refresh"] != before
        assert load_json(config.CONFIG, {})["refresh"] == app.cfg["refresh"]  # saved at once, before the dialog closes
        await pilot.click(next(k for k in app.screen.query("FooterKey") if k.key == "escape"))
        await pilot.pause()
        assert app.screen is app.main
        app.cfg.update(replies=True, agents="sh")  # an agent every machine has: CI has no claude or codex
        await pilot.press("a")  # new agent: next to the selected one, Cancel by tap
        assert isinstance(app.screen, NewAgent) and app.screen.query_one("#new-folder", Input).value.startswith("~/code/")
        app.screen.query_one("#new-folder", Input).value = "/nonexistent"
        assert app.focused.id == "new-prompt"
        app.screen.query_one("#new-folder", Input).focus()
        await pilot.press("enter")  # folder -> prompt
        assert app.focused.id == "new-prompt"
        await pilot.press("h", "i", "enter")  # spawn refuses a missing folder: nothing starts
        await pilot.pause(0.3)
        assert app.screen is app.main
        # the board, the rules and an agent's changes each open, show the demo's data and close again
        await pilot.press("t")
        await pilot.pause(0.2)
        assert isinstance(app.screen, Tasks) and app.screen.query_one("#tasks", DataTable).row_count == len(DEMO_TASKS)
        await pilot.press("a")
        assert isinstance(app.screen, NewAgent) and app.screen.queue and app.screen.query_one("#new-after", Choice).options[0] == "nothing"
        await pilot.press("enter")  # a task needs a prompt
        assert isinstance(app.screen, NewAgent)
        await pilot.press("escape", "escape", "l")
        await pilot.pause(0.2)
        assert isinstance(app.screen, Rules) and app.screen.query_one("#rules", DataTable).row_count == len(DEMO_SUGGESTIONS)
        await pilot.press("y", "escape")  # the demo changes nothing
        app.main.query_one("#agents", DataTable).move_cursor(row=0)
        await pilot.press("enter", "d")
        await pilot.pause(0.6)
        assert isinstance(app.screen, Changes) and app.screen.found is DEMO_CHANGES and app.screen.review is DEMO_REVIEW
        await pilot.press("m")  # asks nothing in the demo
        assert isinstance(app.screen, Changes)
        await pilot.press("escape", "escape")
        assert app.screen is app.main and "ϟ 1 stuck" in str(app.main.query_one("#agents").border_title)


async def selftest_settings():
    """Arrow keys drive the dialog, the theme previews live, and closing saves."""
    real, config.CONFIG = config.CONFIG, Path(tempfile.mkdtemp()) / "config.json"  # never touch the user's config
    try:
        app = Plexonator(demo="calm")
        app.cfg = dict(DEFAULTS)
        async with app.run_test(size=(130, 40)) as pilot:
            await pilot.press("s", "down")  # first row is Refresh, second is Theme
            before = app.theme
            await pilot.press("right")
            assert app.theme != before and app.cfg["theme"] == app.theme, "theme should preview live"
            await pilot.press("up", "left")  # back to Refresh: 2s -> 1s
            assert app.cfg["refresh"] == 1, app.cfg
            app.tick()  # the dashboard must keep drawing underneath the dialog
            await pilot.press("escape")
            assert load_json(config.CONFIG, {})["theme"] == app.theme
            app.post_message(events.AppBlur())  # the pane loses terminal focus...
            await pilot.pause()
            await pilot.click("#sys")  # ...and is clicked back into without a focus-in event
            await pilot.pause()
            assert isinstance(app.focused, DataTable), app.focused
            await pilot.press("enter")  # the table row opens the detail panel
            assert isinstance(app.screen, Detail), app.screen
            app.tick()
            await pilot.press("g")  # demo rows have no pane: must warn, not crash
            await pilot.press("y", "r")  # replies are off by default: must warn, not type or open a dialog
            assert isinstance(app.screen, Detail), app.screen
            app.cfg["replies"] = True
            await pilot.press("n", "r")  # on, but still no pane
            assert isinstance(app.screen, Detail), app.screen
            await pilot.press("escape")
            app.demo = app.watch.demo = "busy"  # the scenario with subagents
            app.tick()
            sub_row = next(i for i, r in enumerate(app.rows) if r.get("sub"))
            app.main.query_one("#agents", DataTable).move_cursor(row=sub_row)
            await pilot.press("enter")  # a subagent row opens its own details, not its session's
            assert app.screen.row()["sub"] == "general-purpose", app.screen.row()
            assert "Convert the particle shaders" in app.screen.query_one("#detail-body").render().plain
            got = []
            app.push_screen(Reply("claude · tmux dev:1.0"), got.append)
            await pilot.pause()
            await pilot.press("y", "e", "s", "enter")  # y is text here, not "approve"
            assert got == ["yes"] and isinstance(app.screen, Detail), (got, app.screen)
            await pilot.press("escape")
            assert not isinstance(app.screen, Detail)
    finally:
        config.CONFIG = real
