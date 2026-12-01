"""The Textual app: dashboard, settings dialog and agent detail panel."""
import os
import socket
import threading
import time
from datetime import date, datetime, timedelta

import psutil
from rich.text import Text
from textual.app import App
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.content import Content
from textual.screen import ModalScreen
from textual.widgets import DataTable, Footer, Input, Label, Static

from . import config
from .agents import conflicts, find_agents, read_detail
from .config import DEFAULTS, HOME, load_json, save_json
from .demo import DEMO_DETAIL, DEMO_PEEK, demo_agents, demo_system, demo_tokens
from .fmt import STATES, bar, ctx_pct, detail_text, dur, human, spark
from .mux import jump, mux_map, peek, send
from .tokens import SOURCES, codex_limits, scan_file, totals

LOGO = """\
██████╗ ██╗     ███████╗██╗  ██╗ ██████╗ ███╗   ██╗ █████╗ ████████╗ ██████╗ ██████╗
██╔══██╗██║     ██╔════╝╚██╗██╔╝██╔═══██╗████╗  ██║██╔══██╗╚══██╔══╝██╔═══██╗██╔══██╗
██████╔╝██║     █████╗   ╚███╔╝ ██║   ██║██╔██╗ ██║███████║   ██║   ██║   ██║██████╔╝
██╔═══╝ ██║     ██╔══╝   ██╔██╗ ██║   ██║██║╚██╗██║██╔══██║   ██║   ██║   ██║██╔══██╗
██║     ███████╗███████╗██╔╝ ██╗╚██████╔╝██║ ╚████║██║  ██║   ██║   ╚██████╔╝██║  ██║
╚═╝     ╚══════╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═══╝╚═╝  ╚═╝   ╚═╝    ╚═════╝ ╚═╝  ╚═╝"""


class Choice(Static, can_focus=True):
    """One settings row: left/right (or enter) steps through the options."""
    BINDINGS = [("left", "step(-1)"), ("right", "step(1)"), ("enter", "step(1)")]

    def __init__(self, label, options, value, **kw):
        super().__init__(**kw)
        self.label, self.options = label, options
        self.index = options.index(value) if value in options else 0

    @property
    def value(self):
        return self.options[self.index]

    def render(self):
        v = self.value
        text = ("on" if v else "off") if isinstance(v, bool) else f"{v}s" if isinstance(v, int) else v
        return f"{'▸' if self.has_focus else ' '} {self.label:<10}[dim]◀[/] [b]{text}[/] [dim]▶[/]"

    def on_focus(self):
        self.refresh()

    def on_blur(self):
        self.refresh()

    def action_step(self, delta):
        self.index = (self.index + delta) % len(self.options)
        self.refresh()
        self.screen.changed(self)


class Settings(ModalScreen):
    """Changes apply as you make them and are saved when the dialog closes."""
    BINDINGS = [("escape", "close", "Close"), ("up", "app.focus_previous"), ("down", "app.focus_next")]

    def compose(self):
        cfg = self.app.cfg
        with Vertical(id="dialog"):
            yield Label("[b]SETTINGS[/]")
            yield Choice("Refresh", [1, 2, 5, 10], cfg["refresh"], id="set-refresh")
            yield Choice("Theme", sorted(self.app.available_themes), self.app.theme, id="set-theme")
            yield Choice("Logo", [True, False], cfg["logo"], id="set-logo")
            yield Choice("Replies", [False, True], cfg["replies"], id="set-replies")  # lets y, n and r type into panes
            yield Label("  Agent process names (comma separated)")
            yield Input(cfg["agents"], id="set-agents")
            yield Label("[dim]↑↓ move · ←→ or enter change · esc close and save[/]")

    def changed(self, choice):
        self.app.cfg[choice.id.removeprefix("set-")] = choice.value  # ids are prefixed: the dashboard has #logo and #agents
        self.app.apply_config()  # live preview: theme, logo and refresh rate take effect at once

    def action_close(self):
        self.app.cfg["agents"] = self.query_one("#set-agents", Input).value
        save_json(config.CONFIG, self.app.cfg)
        self.dismiss()


class Reply(ModalScreen):
    """One line to type into an agent's pane. Dismisses with the text, or None."""
    BINDINGS = [("escape", "dismiss", "Cancel")]

    def __init__(self, where):
        super().__init__()
        self.where = where

    def compose(self):
        with Vertical(id="dialog"):
            yield Label(Content.from_markup("[b]REPLY TO[/] $where", where=self.where))
            yield Input(id="reply")
            yield Label("[dim]enter send · esc cancel[/]")

    def on_input_submitted(self, event):
        self.dismiss(event.value)


class Detail(ModalScreen):
    """Everything we know about one agent. Follows the agent by pid while open."""
    BINDINGS = [("escape", "close", "Close"), ("enter", "close", "Close"), ("g", "jump", "Go to pane"),
                ("y", "answer(True)", "Approve"), ("n", "answer(False)", "Deny"), ("r", "reply", "Reply")]

    def __init__(self, pid):
        super().__init__()
        self.pid = pid

    def compose(self):
        with VerticalScroll(id="detail"):
            yield Static(id="detail-body")

    def on_mount(self):
        self.show()
        self.set_interval(2, self.show)

    def row(self):
        return next((r for r in self.app.rows if r["pid"] == self.pid), None)

    def show(self):
        r = self.row()
        if not r:
            return self.query_one("#detail-body", Static).update("[dim]This agent has exited. esc to close.[/]")
        if self.app.demo:
            d = {**DEMO_DETAIL, "branch": r.get("branch")}
        else:
            d = read_detail(r["log"], r["name"]) if r["log"] else {}
        self.query_one("#detail").border_title = Content(f"{r['name']} · {os.path.basename(r['cwd']) or r['cwd']}")
        # shortcut: reads the pane on the UI thread every 2s while open (a few ms in tmux); move it
        # to a worker if a multiplexer turns out slow
        screen = (DEMO_PEEK if r["state"] == "needs" else "") if self.app.demo else peek(r["target"])
        self.query_one("#detail-body", Static).update(detail_text(r, d, screen, self.app.cfg["replies"]))

    def action_jump(self):
        self.app.jump_to(self.row())

    def sendable(self):
        """The agent's row when we may type into its pane; otherwise says why not."""
        r = self.row()
        if not self.app.cfg["replies"]:
            self.notify("Replies are off. Turn them on in settings: esc, then s.", severity="warning")
        elif not r or not r.get("target"):
            self.notify("No pane is known for this agent.", severity="warning")
        else:
            return r

    def sent(self, r, ok, done):
        self.notify(f"{done} in {r['where']}." if ok else f"Could not type into {r['where']}.",
                    severity="information" if ok else "error")
        return ok

    def action_answer(self, yes):
        r = self.sendable()
        if not r:
            return
        if r["state"] != "needs":  # only known exactly with the Claude Code hooks installed
            return self.notify("This agent is not waiting on a question.", severity="warning")
        # enter takes the highlighted "Yes"; escape cancels the dialog
        if self.sent(r, send(r["target"], key="enter" if yes else "escape"), "Approved" if yes else "Denied") and r["log"]:
            state = config.STATE / f"{r['log'].stem}.json"  # no hook fires on an answer: record it ourselves
            save_json(state, {"state": "working", "ts": time.time()}) if yes else state.unlink(missing_ok=True)

    def action_reply(self):
        r = self.sendable()
        if r:
            self.app.push_screen(Reply(f"{r['name']} · {r['where']}"),
                                 lambda text: text and self.sent(r, send(r["target"], text, "enter"), "Sent"))

    def action_close(self):
        self.dismiss()


class Plexonator(App):
    TITLE = "plexonator"
    BINDINGS = [("s", "settings", "Settings"), ("g", "jump", "Go to pane"), ("q", "quit", "Quit")]
    CSS = """
    #logo { width: 100%; height: auto; content-align: center middle; color: $accent; text-style: bold; }
    #top { height: 10; }
    #top.narrow { layout: vertical; height: 20; }
    #top.narrow Static { height: 10; }
    #sys, #tok { width: 1fr; height: 100%; border: round $primary; padding: 0 1; border-title-color: $accent; }
    #agents { height: 1fr; border: round $primary; border-title-color: $accent; }
    Settings, Detail, Reply { align: center middle; }
    #detail { width: 96; max-width: 96%; height: auto; max-height: 92%; border: round $accent;
              border-title-color: $accent; background: $surface; padding: 1 2; }
    #dialog { width: 64; height: auto; border: round $accent; background: $surface; padding: 1 2; }
    #dialog Label { margin-top: 1; }
    Choice { height: 1; margin-top: 1; }
    Choice:focus { background: $boost; color: $accent; }
    """

    def __init__(self, demo=None):
        super().__init__()
        self.demo = demo  # None, or a DEMO scenario name
        self.main = None  # the dashboard screen, set on mount
        self.cfg = {**DEFAULTS, **load_json(config.CONFIG, {})}
        cached = load_json(config.CACHE, {})  # "v" bumps when the per-file fields change, forcing a rescan
        self.tokens = demo_tokens() if demo else cached if cached.get("v") == 2 else {"v": 2}
        self.rows = []
        self.scan_status = "demo data" if demo else "scanning…"
        self.mux, self.procs, self.cpu_hist, self.net_prev = {}, {}, [], None
        if demo:  # a history to draw from the first frame
            self.cpu_hist = [sum(c := demo_system(demo)["cores"]) / len(c) for _ in range(200)]

    def compose(self):
        yield Static(LOGO, id="logo", markup=False)
        with Horizontal(id="top"):
            yield Static(id="sys")
            yield Static(id="tok")
        yield DataTable(id="agents", cursor_type="row", zebra_stripes=True)
        yield Footer()

    def on_mount(self):
        self.main = self.screen
        self.main.query_one("#sys").border_title = "SYSTEM"
        self.main.query_one("#tok").border_title = "TOKENS"
        psutil.cpu_percent(None)
        self.timer = None
        self.apply_config()
        if not self.demo:
            threading.Thread(target=self.slow_loop, daemon=True).start()

    def apply_config(self):
        if self.cfg["theme"] in self.available_themes:
            self.theme = self.cfg["theme"]
        if self.timer:
            self.timer.stop()
        self.timer = self.set_interval(self.cfg["refresh"], self.tick)
        self.on_resize()

    def on_resize(self, event=None):
        if not self.main:
            return  # a resize can arrive before mount
        size = event.size if event else self.size  # self.size is still the old size during a resize
        self.main.query_one("#logo").display = self.cfg["logo"] and size.width >= 88 and size.height >= 30
        self.main.query_one("#top").set_class(size.width < 124, "narrow")  # side-pane widths: stack the boxes
        self.call_after_refresh(self.tick)  # bars are sized from the laid-out panel width

    def action_settings(self):
        self.push_screen(Settings(), lambda _: self.apply_config())

    def on_data_table_row_selected(self, event):
        if event.cursor_row < len(self.rows):
            self.push_screen(Detail(self.rows[event.cursor_row]["pid"]))

    def action_jump(self):
        row = self.main.query_one("#agents", DataTable).cursor_row
        self.jump_to(self.rows[row] if row < len(self.rows) else None)

    def jump_to(self, r):
        if not r:
            return
        if not r.get("target"):
            self.notify("No tmux or cmux pane is known for this agent.", severity="warning")
        elif not jump(r["target"]):
            self.notify(f"Could not focus {r['where']}.", severity="error")

    def slow_loop(self):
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
                        self.scan_status = f"scanning {prov} {i + 1}/{len(paths)}"
                        if i % 25 == 0:
                            save_json(config.CACHE, self.tokens)  # first scan can be GBs: keep progress
            save_json(config.CACHE, self.tokens)
            self.scan_status = "live"
            time.sleep(10)

    # ── rendering ──
    def keep_focus(self):
        """The table is the only thing to navigate; a click elsewhere must not leave nothing focused."""
        if self.main and self.screen is self.main and self.focused is None:
            self.main.query_one("#agents", DataTable).focus()

    def on_click(self):
        self.call_after_refresh(self.keep_focus)

    def on_app_focus(self):
        self.call_after_refresh(self.keep_focus)

    def tick(self):
        self.keep_focus()
        self.render_system()
        self.render_tokens()
        self.render_agents()

    def read_system(self):
        mem, swap, disk = psutil.virtual_memory(), psutil.swap_memory(), psutil.disk_usage("/")
        net, now = psutil.net_io_counters(), time.time()
        down = up = 0.0
        if self.net_prev:
            dt = max(now - self.net_prev[0], 1e-6)
            down, up = (net.bytes_recv - self.net_prev[1]) / dt, (net.bytes_sent - self.net_prev[2]) / dt
        self.net_prev = (now, net.bytes_recv, net.bytes_sent)
        return {"cores": psutil.cpu_percent(None, percpu=True), "mem": (mem.percent, mem.used, mem.total),
                "swap": (swap.percent, swap.used, swap.total), "disk": (disk.percent, disk.used, disk.total),
                "down": down, "up": up, "load": os.getloadavg(), "host": socket.gethostname(),
                "uptime": now - psutil.boot_time()}

    def render_system(self):
        w = max(10, self.main.query_one("#sys").size.width - 24)
        s = demo_system(self.demo) if self.demo else self.read_system()
        cores, load, down, up = s["cores"], s["load"], s["down"], s["up"]
        cpu = sum(cores) / len(cores)
        self.cpu_hist = (self.cpu_hist + [cpu])[-300:]
        hist = self.cpu_hist[-w:]

        def row(label, pct, text):
            return f"[b $accent]{label}[/] {bar(pct, w)} {pct:3.0f}% [dim]{text}[/]"
        lines = [
            f"[b $accent]CPU [/] {spark(hist)}{' ' * (w - len(hist))} {cpu:3.0f}% [dim]{len(cores)} cores[/]",
            f"[b $accent]CORE[/] {spark(cores)}",
            *(row(f"{k.upper():<4}", s[k][0], f"{human(s[k][1], 'B')}/{human(s[k][2], 'B')}")
              for k in ("mem", "swap", "disk")),
            f"[b $accent]NET [/] [$success]↓[/] {human(down, 'B/s'):>9}  [$warning]↑[/] {human(up, 'B/s'):>9}"
            f"   [b $accent]LOAD[/] {load[0]:.2f} {load[1]:.2f} {load[2]:.2f}",
            f"[b $accent]AGNT[/] {len(self.rows)} running · {sum(r['cpu'] for r in self.rows):.0f}% cpu · "
            f"{human(sum(r['mem'] for r in self.rows), 'B')}",
        ]
        box = self.main.query_one("#sys")
        box.update("\n".join(lines))
        box.border_subtitle = f"{s['host']} · up {dur(s['uptime'])} · {datetime.now():%H:%M:%S}"

    def render_tokens(self):
        today = date.today()
        spans = (("today", today.isoformat()), ("7 days", (today - timedelta(days=6)).isoformat()), ("all", ""))
        lines = [f"[dim]{'':15}{'input':>8}{'output':>8}{'cache rd':>9}{'cache wr':>9}{'TOTAL':>8}[/]"]
        for prov in SOURCES:
            files = self.tokens.get(prov, {})
            for i, (label, since) in enumerate(spans):
                t = totals(files, since)
                name = f"[b $accent]{prov.upper():<7}[/]" if i == 0 else " " * 7
                lines.append(f"{name} [dim]{label:<7}[/]{human(t[0]):>8}{human(t[1]):>8}{human(t[2]):>9}"
                             f"{human(t[3]):>9}[b]{human(sum(t)):>8}[/]")
        limits = codex_limits(self.tokens.get("codex", {}), time.time())
        if limits:
            lines.append("[b $accent]CODEX  [/] [dim]limits [/]" + "   ".join(
                f"[dim]{label}[/] {bar(used, 12)} {used:.0f}%" for label, used in limits))
        box = self.main.query_one("#tok")
        box.update("\n".join(lines))
        box.border_subtitle = self.scan_status

    def render_agents(self):
        names = [n.strip() for n in self.cfg["agents"].split(",") if n.strip()]
        self.rows = rows = conflicts(demo_agents(self.demo) if self.demo
                                     else find_agents(names, self.procs, self.mux, self.tokens), time.time())
        narrow = self.size.width < 124
        task_w = 20 if narrow else max(16, self.size.width - 117)  # the task column takes the spare width
        table = self.main.query_one("#agents", DataTable)
        cursor = table.cursor_row
        table.clear(columns=True)  # columns too: their widths never shrink otherwise
        table.add_columns(*(("", "AGENT", "PROJECT", "TASK", "STATE", "CTX") if narrow else
                            ("", "AGENT", "PROJECT", "TASK", "STATE", "CTX", "TOKENS", "CPU", "MEM", "ACTIVE", "WHERE")))
        now = time.time()
        for r in rows:
            cwd = r["cwd"].replace(str(HOME), "~", 1)
            sym, word, style, _ = STATES[r["state"]]
            pct = ctx_pct(r)
            ctx_style = "" if pct is None else "red" if pct >= 85 else "yellow" if pct >= 60 else "green"
            cells = [
                Text.assemble((sym, style), ("⚠", "bold yellow")) if any(s for s, _ in r["clash"]) else Text(sym, style=style),
                Text(r["name"], style="bold"),
                Text(os.path.basename(cwd)[:14] if narrow else cwd if len(cwd) < 25 else "…" + cwd[-24:]),
                Text(r["title"][:task_w].ljust(task_w)),
                Text(word, style=style),
            ]
            if narrow:
                cells.append(Text("—" if pct is None else f"{pct:3.0f}%", style=ctx_style, justify="right"))
            else:
                cells += [
                    Text("—" if pct is None else f"{pct:3.0f}% {human(r['ctx']):>5}", style=ctx_style, justify="right"),
                    Text(human(sum(r["tok"])) if r.get("tok") else "—", justify="right"),
                    Text(f"{r['cpu']:4.0f}%", justify="right"),
                    Text(human(r["mem"], "B"), justify="right"),
                    Text(dur(now - r["act"]) + " ago" if r["act"] else "—", justify="right"),
                    Text(r["where"]),
                ]
            table.add_row(*cells)
        table.move_cursor(row=cursor)
        count = {k: sum(r["state"] == k for r in rows) for k in STATES}
        clashing = sum(any(s for s, _ in r["clash"]) for r in rows)
        table.border_title = (f"AGENTS  {count['needs']} need you · " if count["needs"] else "AGENTS  ") + \
            f"{count['working']} working / {len(rows)}" + (f" · ⚠ {clashing} editing the same files" if clashing else "")
        table.border_subtitle = "enter details · g go to pane"
