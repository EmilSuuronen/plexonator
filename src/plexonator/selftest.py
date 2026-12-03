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
from .hooks import HOOK_EVENTS, hook, install_hooks
from .mux import kitty_panes, peek, send, spawn, stop, wezterm_panes, zellij_panes
from .tokens import _day, codex_limits, feed_claude, feed_codex, totals
from .server import make_server, new_pairing, pair
from .ui import Detail, NewAgent, PairPhone, Plexonator, Reply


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
                assert listing == {"path": str(tmp), "parent": str(tmp.parent), "dirs": ["c", "sub dir"]}, listing
                assert call("/api/folders", {"path": "/nonexistent"}, starter)[0] == 404
                assert call("/api/folders", {"path": str(tmp)}, replier)[0] == 403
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
        assert list(keys) == ["escape", "g", "y", "n", "r"], keys  # tappable: the phone keyboard may be hidden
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
