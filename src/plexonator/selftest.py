"""--selftest: parsers, hooks, status rules and the UI, all on temp files and demo data."""
import asyncio
import io
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from textual import events
from textual.widgets import DataTable

from . import config
from .agents import agent_name, agent_state, checkout, conflicts, read_detail
from .config import DEFAULTS, load_json
from .fmt import STATES, ctx_pct, detail_text, dur, human
from .hooks import HOOK_EVENTS, hook, install_hooks
from .mux import kitty_panes, peek, send, wezterm_panes, zellij_panes
from .tokens import _day, codex_limits, feed_claude, feed_codex, totals
from .ui import Detail, Plexonator, Reply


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
    selftest_conflicts()
    selftest_panes()
    asyncio.run(selftest_settings())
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


def selftest_panes():
    """Type into a real tmux pane and read it back, on a private tmux server. Skipped without tmux."""
    assert peek(None) == "" and not send(None, "x") and not send(["zellij", "s", "0", 1], "x", "enter")
    if not shutil.which("tmux"):
        return
    real = {k: os.environ.get(k) for k in ("TMUX", "TMUX_TMPDIR")}
    os.environ.pop("TMUX", None)
    os.environ["TMUX_TMPDIR"] = tempfile.mkdtemp()
    try:
        pane = subprocess.run(["tmux", "new-session", "-d", "-x", "80", "-y", "24", "-P", "-F", "#{pane_id}", "cat"],
                              capture_output=True, text=True).stdout.strip()
        text = "it's -l \\n [b] $HOME; ok"  # must arrive as typed: no shell, no tmux key names
        assert send(["tmux", pane], text, "enter") and not send(["tmux", "%999"], "x")
        deadline = time.time() + 5
        while peek(["tmux", pane]).count(text) < 2 and time.time() < deadline:  # typed once, echoed by cat once
            time.sleep(0.05)
        assert peek(["tmux", pane]).count(text) == 2, peek(["tmux", pane])
    finally:
        subprocess.run(["tmux", "kill-server"], capture_output=True)
        for k, v in real.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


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
            got = []
            app.push_screen(Reply("claude · tmux dev:1.0"), got.append)
            await pilot.pause()
            await pilot.press("y", "e", "s", "enter")  # y is text here, not "approve"
            assert got == ["yes"] and isinstance(app.screen, Detail), (got, app.screen)
            await pilot.press("escape")
            assert not isinstance(app.screen, Detail)
    finally:
        config.CONFIG = real
