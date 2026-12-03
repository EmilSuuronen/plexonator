"""The Textual app: dashboard, settings dialog and agent detail panel."""
import os
import shutil
import socket
import threading
import time
from datetime import date, datetime, timedelta

import psutil
from rich.text import Text
from textual.app import App
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.content import Content
from textual.screen import ModalScreen
from textual.widgets import DataTable, Footer, Input, Label, Static

from . import board, config, learn, work
from .agents import Watcher, press, rename
from .brain import Brain, fix, start_agent, tell
from .config import DEFAULTS, HOME, load_json, save_json
from .demo import DEMO_CHANGES, DEMO_REVIEW, DEMO_SUGGESTIONS, DEMO_TASKS, demo_system
from .health import FIXES
from .fmt import STATES, bar, ctx_pct, detail_text, dur, human, spark
from .mux import jump, send, spawn, stop
from .tokens import SOURCES, codex_limits, totals

PHONE = 64  # columns below which the layout is the one for a phone over SSH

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
        text = ("on" if v else "off") if isinstance(v, bool) else f"{v}s" if self.id == "set-refresh" else str(v)
        return f"{'▸' if self.has_focus else ' '} {self.label:<10}[dim]◀[/] [b]{text}[/] [dim]▶[/]"

    def on_focus(self):
        self.refresh()

    def on_blur(self):
        self.refresh()

    def on_click(self):
        self.action_step(1)  # a tap steps forward: on a phone there may be no arrow keys

    def action_step(self, delta):
        self.index = (self.index + delta) % len(self.options)
        self.refresh()
        self.screen.changed(self)


class Settings(ModalScreen):
    """Changes apply and are saved as you make them."""
    BINDINGS = [("escape", "close", "Close"), ("up", "app.focus_previous"), ("down", "app.focus_next")]

    def compose(self):
        cfg = self.app.cfg
        with Vertical(id="dialog"):
            yield Label("[b]SETTINGS[/]")
            yield Choice("Refresh", [1, 2, 5, 10], cfg["refresh"], id="set-refresh")
            yield Choice("Theme", sorted(self.app.available_themes), self.app.theme, id="set-theme")
            yield Choice("Logo", [True, False], cfg["logo"], id="set-logo")
            yield Choice("Replies", [False, True], cfg["replies"], id="set-replies")  # lets y, n and r type into panes
            yield Choice("Phone", [False, True], cfg["phone"], id="set-phone")  # serve the phone page from here
            yield Choice("Worktrees", [True, False], cfg["worktrees"], id="set-worktrees")  # a new agent works on a branch of its own
            yield Choice("Review", ["auto", "off", *board.REVIEWERS], cfg["review"], id="set-review")  # who gives the second opinion
            yield Choice("Parallel", [1, 2, 3, 4, 5], cfg["parallel"], id="set-parallel")  # queued tasks running at once
            yield Label("  Agent process names (comma separated)")
            yield Input(cfg["agents"], id="set-agents")
            yield Label("[dim]↑↓ move · ←→, enter or tap to change · esc close and save[/]")
        yield Footer()  # tappable keys: with the phone keyboard hidden they are the only way out

    def changed(self, choice):
        self.app.cfg[choice.id.removeprefix("set-")] = choice.value  # ids are prefixed: the dashboard has #logo and #agents
        self.app.apply_config()  # live preview: theme, logo and refresh rate take effect at once
        self.save()  # at once: quitting or tapping away must not lose it

    def save(self):
        self.app.cfg["agents"] = self.query_one("#set-agents", Input).value
        # only the dialog's own keys: the rest of the file may have changed under us (--set)
        save_json(config.CONFIG, {**load_json(config.CONFIG, {}),
                                  **{k: self.app.cfg[k] for k in ("refresh", "theme", "logo", "replies", "phone", "agents")}})

    def action_close(self):
        self.save()
        self.dismiss()


class Reply(ModalScreen):
    """One line to type into an agent's pane. Dismisses with the text, or None."""
    BINDINGS = [("escape", "dismiss", "Cancel")]

    def __init__(self, where, title="REPLY TO", value="", hint="enter send · esc cancel"):
        super().__init__()
        self.where, self.title, self.value, self.hint = where, title, value, hint

    def compose(self):
        with Vertical(id="dialog"):
            yield Label(Content.from_markup(f"[b]{self.title}[/] $where", where=self.where))
            yield Input(self.value, id="reply")
            yield Label(f"[dim]{self.hint}[/]")
            yield Label("[dim]No keyboard in Termux? Swipe in from the left edge and tap KEYBOARD.[/]")
        yield Footer()

    def on_input_submitted(self, event):
        self.dismiss(event.value)


class Confirm(ModalScreen):
    """A yes/no question. Dismisses with True or False."""
    BINDINGS = [("y", "answer(True)", "Yes"), ("n", "answer(False)", "No"), ("escape", "answer(False)", "Cancel")]

    def __init__(self, question, detail):
        super().__init__()
        self.question, self.detail = question, detail

    def compose(self):
        with Vertical(id="dialog"):
            yield Label(Content.from_markup("[b]$q[/]", q=self.question))
            yield Label(Content(self.detail))
            yield Label("[dim]y yes · n or esc no[/]")
        yield Footer()

    def action_answer(self, yes):
        self.dismiss(yes)


class PairPhone(ModalScreen):
    """A QR code that opens the phone page and pairs the phone that scans it."""
    BINDINGS = [("escape", "dismiss", "Close")]

    def __init__(self, url, code, qr):
        super().__init__()
        self.url, self.code, self.qr = url, code, qr

    def compose(self):
        with Vertical(id="pair"):
            yield Label("[b]PAIR YOUR PHONE[/]")
            yield Static(self.qr, markup=False, id="qr")
            yield Label(Content.from_markup("Scan with the phone's camera (Tailscale on), or open\n$url and enter "
                                            "[b]$code[/].\nWorks once, for 10 minutes. The phone can then answer, "
                                            "prompt and start agents.", url=self.url, code=f"{self.code[:3]} {self.code[3:]}"))
        yield Footer()


class NewAgent(ModalScreen):
    """Agent, folder and prompt for a new agent, or for a task on the queue (task=True: also what it follows and the
    command that must pass). Dismisses with {folder, agent, prompt, worktree, check, after}, or None."""
    BINDINGS = [("escape", "dismiss", "Cancel")]

    def __init__(self, folder, agents, task=False, after=()):
        super().__init__()
        self.folder, self.agents, self.queue = folder, agents, task
        self.after = [("", "nothing"), *after]  # (task id, title)

    def compose(self):
        with Vertical(id="dialog"):
            yield Label("[b]NEW TASK[/]  [dim]starts when its turn comes[/]" if self.queue else
                        "[b]NEW AGENT[/]  [dim]opens in a new cmux tab or tmux window[/]")
            yield Choice("Agent", self.agents, self.agents[0], id="new-agent")
            yield Choice("Worktree", [True, False], bool(self.app.cfg["worktrees"]), id="new-worktree")
            if self.queue:
                yield Choice("After", [title[:40] for _, title in self.after], self.after[0][1], id="new-after")
                yield Label("  Done when this command passes [dim](optional)[/]")
                yield Input(id="new-check", placeholder="npm test")
            yield Label("  Folder")
            yield Input(self.folder, id="new-folder")
            yield Label("  What to do" if self.queue else "  First prompt [dim](optional)[/]")
            yield Input(id="new-prompt")
            yield Label(f"[dim]enter {'add' if self.queue else 'start'} · esc cancel[/]")
        yield Footer()

    def on_mount(self):
        self.query_one("#new-prompt", Input).focus()  # the folder defaults to the selected agent's: most often only the prompt is typed

    def changed(self, choice):
        pass  # Choice reports each step; nothing to preview here

    def on_input_submitted(self, event):
        if event.input.id != "new-prompt":
            return self.query_one("#new-prompt", Input).focus()
        if self.queue and not event.value.strip():
            return self.notify("Say what the task is.", severity="warning")
        self.dismiss({"folder": self.query_one("#new-folder", Input).value, "agent": self.query_one("#new-agent", Choice).value,
                      "prompt": event.value, "worktree": self.query_one("#new-worktree", Choice).value,
                      "check": self.query_one("#new-check", Input).value if self.queue else "",
                      "after": self.after[self.query_one("#new-after", Choice).index][0] if self.queue else ""})


class Pick(ModalScreen):
    """A short list to choose from with the number keys. Dismisses with the chosen key, or None."""
    BINDINGS = [("escape", "dismiss", "Cancel")]

    def __init__(self, title, options):
        super().__init__()
        self.title, self.options = title, options  # [(key, label)]

    def compose(self):
        with Vertical(id="dialog"):
            yield Label(Content.from_markup("[b]$t[/]", t=self.title))
            for n, (_, label) in enumerate(self.options, 1):
                yield Label(f"[b $accent]{n}[/]  {label}")
            yield Label("[dim]press its number · esc cancel[/]")
        yield Footer()

    def on_key(self, event):
        if event.key.isdigit() and 0 < int(event.key) <= len(self.options):
            self.dismiss(self.options[int(event.key) - 1][0])


class Changes(ModalScreen):
    """What one agent changed, the second opinion on it, and what to do with the work."""
    BINDINGS = [("escape", "dismiss", "Close"), ("m", "finish('merge')", "Merge"), ("f", "finish('finish')", "Merge and finish"),
                ("p", "finish('pr')", "Pull request"), ("o", "opinion", "Second opinion"), ("s", "send", "Send it to the agent"),
                ("x", "finish('discard')", "Throw away")]

    def __init__(self, row_id):
        super().__init__()
        self.row_id, self.found, self.review = row_id, None, None

    def compose(self):
        with VerticalScroll(id="detail"):
            yield Static(id="detail-body")
        yield Footer()

    def on_mount(self):
        self.query_one("#detail").border_title = "CHANGES"
        self.load()
        self.set_interval(5, self.load)

    def row(self):
        return next((r for r in self.app.rows if r["id"] == self.row_id), None)

    def load(self):
        r = self.row()
        if not r:
            return

        def read():  # git can take a moment on a large checkout: not on the UI thread
            if self.app.demo:
                found, review = (DEMO_CHANGES, DEMO_REVIEW) if r.get("tree") else ({"files": []}, None)
            else:
                found = work.changes(r["cwd"]) or {"files": [], "none": "This folder is not in a git repository."}
                review = load_json(board.reviews_file(), {}).get(work.root(r["cwd"]))
            self.app.call_from_thread(self.show, found, review)
        threading.Thread(target=read, daemon=True).start()

    def show(self, found, review):
        self.found, self.review = found, review
        out = Text()
        if not found["files"]:
            out.append(found.get("none") or "No changes.", "dim")
        else:
            out.append(f"{found['branch']} → {found['base']}" if found.get("worktree") else f"Uncommitted changes on {found.get('branch') or '?'}", "bold")
            out.append(f"   +{found['add']}", "green")
            out.append(f" -{found['del']}\n", "red")
        if review:
            stale = " (before the latest changes)" if review.get("hash") != found.get("hash") else ""
            out.append(f"\nSECOND OPINION · {review['by']}{stale}\n", "bold magenta")
            out.append({"running": "Reading the diff…", "failed": "No answer."}.get(review.get("state"), review.get("text", "")) + "\n")
        for f in found["files"]:
            out.append(f"\n{f['path']}", "bold")
            out.append(f"  {'' if f['status'] == 'changed' else f['status'] + ' '}+{f['add']} -{f['del']}\n", "dim")
            for h in f["hunks"]:
                if h["head"]:
                    out.append(f"      {h['head']}\n", "dim")
                for kind, old, new, text in h["lines"]:
                    out.append(f"{new or old:>5} {kind} {text}\n", {"+": "green", "-": "red"}.get(kind, ""))
        if found.get("cut"):
            out.append("\nThe diff is long: the rest is left out here.\n", "dim")
        self.query_one("#detail-body", Static).update(out)

    def allowed(self, r):
        if not self.app.cfg["replies"]:
            self.notify("This needs Replies on: esc, esc, then s.", severity="warning")
        elif self.app.demo:
            self.notify("Not in the demo.", severity="warning")
        else:
            return r

    def background(self, job):
        def run():
            ok, message = job()
            self.app.call_from_thread(self.app.notify, message, severity="information" if ok else "error", timeout=8)
            self.app.call_from_thread(self.load)
        threading.Thread(target=run, daemon=True).start()

    def action_finish(self, how):
        r = self.allowed(self.row())
        if not r:
            return
        if how != "pr" and not (self.found or {}).get("worktree"):
            return self.notify("This agent has no worktree of its own: commit and merge its work by hand.", severity="warning")
        title, f = r["title"] or os.path.basename(r["cwd"]), self.found or {}

        def merge(close):
            ok, message = work.merge(r["cwd"], title)
            if ok and close:
                stop(r)
                work.remove(r["cwd"])
                message += " The agent is stopped and its worktree removed."
            return ok, message

        def discard():
            ok = stop(r) and work.remove(r["cwd"])
            return ok, "Its work is thrown away." if ok else "Could not remove it."
        job, question, detail = {
            "merge": (lambda: merge(False), f"Merge into {f.get('base')}?", "The agent keeps running in its worktree."),
            "finish": (lambda: merge(True), f"Merge into {f.get('base')} and finish?", "The agent is stopped and its worktree removed."),
            "pr": (lambda: work.pull_request(r["cwd"], title), "Open a pull request?", f"Pushes {f.get('branch')} and opens it on GitHub."),
            "discard": (discard, "Throw this work away?", f"Every change on {f.get('branch')} is deleted and the agent stopped. This cannot be undone."),
        }[how]
        self.app.push_screen(Confirm(question, detail), lambda yes: yes and (self.background(job), how in ("finish", "discard") and self.dismiss()))

    def action_opinion(self):
        r = self.allowed(self.row())
        if r:
            cfg = {**self.app.cfg, "review": self.app.cfg["review"] if self.app.cfg["review"] != "off" else "auto"}
            self.notify("Asked for a second opinion.")
            self.background(lambda: (True, "The second opinion is in.") if self.app.brain.second_opinion(r, cfg, "", True)
                            else (False, "No reviewer is installed, or there is nothing to review."))

    def action_send(self):
        r, review = self.allowed(self.row()), self.review or {}
        if r and review.get("state") == "done" and review.get("text"):
            ok = tell(r, f"A second opinion ({review['by']}) on your changes found these. Fix the ones that are real and say which you skipped: {review['text']}")
            self.notify("Sent to the agent." if ok else "Could not type into its pane.", severity="information" if ok else "error")
        elif r:
            self.notify("There is no second opinion to send yet: press o.", severity="warning")


class Tasks(ModalScreen):
    """The task board: what is queued, running and finished."""
    BINDINGS = [("escape", "dismiss", "Close"), ("a", "add", "Add task"), ("c", "act('cancel')", "Cancel task"),
                ("r", "act('retry')", "Run again"), ("d", "act('delete')", "Delete")]

    def compose(self):
        with Vertical(id="board"):
            yield DataTable(id="tasks", cursor_type="row", zebra_stripes=True)
        yield Footer()

    def on_mount(self):
        self.query_one("#board").border_title = "TASKS"
        self.query_one("#tasks", DataTable).add_columns("STATE", "TASK", "AGENT", "PROJECT", "NOTE")
        self.show()
        self.set_interval(2, self.show)

    def show(self):
        self.tasks = self.app.tasks()
        table = self.query_one("#tasks", DataTable)
        cursor = table.cursor_row
        table.clear()
        order = {"starting": 0, "running": 0, "checking": 0, "queued": 1}
        self.tasks.sort(key=lambda t: (order.get(t["state"], 2), -(t.get("ended") or 0)))
        style = {"running": "green", "starting": "green", "checking": "green", "failed": "red", "done": "blue", "canceled": "dim"}
        for t in self.tasks:
            table.add_row(Text(board.STATE_WORD[t["state"]], style=style.get(t["state"], "")), Text(t["title"][:50]), t["agent"], t["project"][:16],
                          Text((t["note"] or (f"check: {t['check']}" if t["check"] else ""))[:36], style="dim"))
        table.move_cursor(row=cursor)
        self.query_one("#board").border_subtitle = "a add · c cancel · r run again · d delete · esc close" if self.tasks else "No tasks yet: press a to queue one"

    def action_add(self):
        self.app.action_new(task=True)

    def action_act(self, action):
        row = self.query_one("#tasks", DataTable).cursor_row
        if self.app.demo or row >= len(self.tasks):
            return
        if not board.act(self.tasks[row]["id"], action):
            self.notify("That task can no longer be changed that way.", severity="warning")
        self.show()


class Rules(ModalScreen):
    """Permission rules worth adding: what you approved many times in a row."""
    BINDINGS = [("escape", "dismiss", "Close"), ("y", "decide(True)", "Always allow"), ("n", "decide(False)", "Not now")]

    def compose(self):
        with Vertical(id="board"):
            yield DataTable(id="rules", cursor_type="row", zebra_stripes=True)
        yield Footer()

    def on_mount(self):
        self.query_one("#board").border_title = "RULES WORTH ADDING"
        self.query_one("#rules", DataTable).add_columns("YOU APPROVED", "TIMES IN A ROW", "IN")
        self.show()

    def show(self):
        self.found = DEMO_SUGGESTIONS if self.app.demo else learn.suggestions()
        self.app.rules_at = 0
        table = self.query_one("#rules", DataTable)
        table.clear()
        for x in self.found:
            table.add_row(Text(x["label"], style="bold"), str(x["count"]), x["repo"].replace(str(HOME), "~", 1))
        self.query_one("#board").border_subtitle = "y stop asking for it there · n not now · esc close" if self.found else \
            "Nothing yet: approve the same harmless command five times in a row and it shows up here"

    def action_decide(self, yes):
        row = self.query_one("#rules", DataTable).cursor_row
        if self.app.demo or row >= len(self.found):
            return
        x = self.found[row]
        if not yes:
            learn.dismiss(x["repo"], x["rule"])
        elif learn.accept(x["repo"], x["rule"]):
            self.notify(f"{x['label']} is now always allowed in {x['project']}.")
        else:
            self.notify("That repository's Claude settings file is not valid JSON, so it was left alone.", severity="error")
        self.show()


class Detail(ModalScreen):
    """Everything we know about one agent or subagent. Follows it by row id while open."""
    BINDINGS = [("escape", "close", "Close"), Binding("enter", "close", "Close", show=False), ("g", "jump", "Go to pane"),
                ("y", "answer(True)", "Approve"), ("n", "answer(False)", "Deny"), ("r", "reply", "Reply"),
                ("d", "changes", "Changes"), Binding("f", "fix", "Fix", show=False), Binding("A", "always", "Always allow", show=False)]

    def __init__(self, row_id):
        super().__init__()
        self.row_id = row_id

    def compose(self):
        with VerticalScroll(id="detail"):
            yield Static(id="detail-body")
        yield Footer()

    def action_changes(self):
        r = self.row()
        if r and not r.get("sub"):
            self.app.push_screen(Changes(self.row_id))

    def action_fix(self):
        r = self.sendable()
        if not r:
            return
        if not r.get("stuck"):
            return self.notify("This agent does not look stuck.", severity="warning")

        def done(kind):
            if kind:  # a restart writes a summary first: seconds, so not on the UI thread
                threading.Thread(target=lambda: self.app.call_from_thread(self.notify, fix(r, kind)[1]), daemon=True).start()
        self.app.push_screen(Pick(r["stuck"]["text"], [(k, FIXES[k]) for k in r["stuck"]["fixes"]]), done)

    def action_always(self):
        r = self.sendable()
        ask = (r or {}).get("hook", {}).get("ask") or {}
        if not r:
            return
        if r["state"] != "needs" or not ask.get("rule"):
            return self.notify("There is no question here that a rule could cover.", severity="warning")

        def done(yes):
            if not yes:
                return
            if not learn.accept(ask["repo"], ask["rule"]):
                return self.notify("That repository's Claude settings file is not valid JSON, so it was left alone.", severity="error")
            self.sent(r, press(r, "enter"), f"{ask['label']} is now always allowed, and approved")
        self.app.push_screen(Confirm(f"Always allow {ask['label']}?", f"Claude Code stops asking before it runs {ask['label']} in "
                                     f"{ask['repo'].replace(str(HOME), '~', 1)}. The rule goes into that project's own settings."), done)

    def on_mount(self):
        self.show()
        self.set_interval(2, self.show)

    def row(self):
        return next((r for r in self.app.rows if r["id"] == self.row_id), None)

    def show(self):
        r = self.row()
        if not r:
            return self.query_one("#detail-body", Static).update("[dim]This agent has exited. esc to close.[/]")
        # shortcut: reads the pane on the UI thread every 2s while open (a few ms in tmux); move it
        # to a worker if a multiplexer turns out slow
        d, screen = self.app.watch.detail(r)
        name = f"{r['name']} › {r['sub']}" if r.get("sub") else r["name"]
        self.query_one("#detail").border_title = Content(f"{name} · {os.path.basename(r['cwd']) or r['cwd']}")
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
        self.sent(r, press(r, "enter" if yes else "escape"), "Approved" if yes else "Denied")

    def action_reply(self):
        r = self.sendable()
        if r:
            self.app.push_screen(Reply(f"{r['name']} · {r['where']}"),
                                 lambda text: text and self.sent(r, send(r["target"], text, "enter"), "Sent"))

    def action_close(self):
        self.dismiss()


class Agents(DataTable):
    """The agent table, where one tap on a row opens it: the table's own rule (tap to move the cursor,
    tap again to open) reads as a dead tap on a phone."""

    async def _on_click(self, event):
        await super()._on_click(event)
        if event.style.meta.get("row", -1) >= 0:
            self.app.call_after_refresh(lambda: self.app.open_row(self.cursor_row))


class Plexonator(App):
    TITLE = "plexonator"
    BINDINGS = [("a", "new", "New agent"), ("n", "rename", "Rename"), ("x", "stop", "Stop agent"), ("p", "pair", "Pair phone"),
                ("t", "tasks", "Tasks"), ("l", "rules", "Rules"), ("s", "settings", "Settings"), ("g", "jump", "Go to pane"), ("q", "quit", "Quit")]
    CSS = """
    #logo { width: 100%; height: auto; content-align: center middle; color: $accent; text-style: bold; }
    #top { height: 10; }
    #top.narrow { layout: vertical; height: 20; }
    #top.narrow Static { height: 10; }
    #sys, #tok { width: 1fr; height: 100%; border: round $primary; padding: 0 1; border-title-color: $accent; }
    #agents { height: 1fr; border: round $primary; border-title-color: $accent; }
    Settings, Detail, Reply, NewAgent, PairPhone, Confirm, Pick, Changes, Tasks, Rules { align: center middle; }
    #board { width: 120; max-width: 96%; height: auto; max-height: 80%; border: round $accent; border-title-color: $accent;
             background: $surface; padding: 0 1; }
    #board DataTable { height: auto; max-height: 100%; }
    #pair { width: auto; height: auto; max-width: 96%; border: round $accent; background: $surface; padding: 0 2; }
    #qr { width: auto; color: $text; }
    #detail { width: 96; max-width: 96%; height: auto; max-height: 92%; border: round $accent;
              border-title-color: $accent; background: $surface; padding: 1 2; }
    #top.phone { display: none; }
    #dialog { width: 64; max-width: 96%; height: auto; border: round $accent; background: $surface; padding: 1 2; }
    #dialog Label { margin-top: 1; }
    Choice { height: 1; margin-top: 1; }
    Choice:focus { background: $boost; color: $accent; }
    """

    def __init__(self, demo=None):
        super().__init__()
        self.demo = demo  # None, or a DEMO scenario name
        self.main = None  # the dashboard screen, set on mount
        self.cfg = {**DEFAULTS, **load_json(config.CONFIG, {})}
        self.watch = Watcher(demo)
        self.phone = self.phone_url = None  # the phone page's servers ([] when another plexonator serves it), its address
        self.rows = []
        self.brain, self.thinking, self.rules_at, self.rules_n = Brain(), False, 0, 0
        self.cpu_hist, self.net_prev = [], None
        if demo:  # a history to draw from the first frame
            self.cpu_hist = [sum(c := demo_system(demo)["cores"]) / len(c) for _ in range(200)]

    def compose(self):
        yield Static(LOGO, id="logo", markup=False)
        with Horizontal(id="top"):
            yield Static(id="sys")
            yield Static(id="tok")
        yield Agents(id="agents", cursor_type="row", zebra_stripes=True)
        yield Footer()

    def on_mount(self):
        self.main = self.screen
        self.main.query_one("#sys").border_title = "SYSTEM"
        self.main.query_one("#tok").border_title = "TOKENS"
        psutil.cpu_percent(None)
        self.timer = None
        self.apply_config()
        self.watch.start()

    def apply_config(self):
        if self.cfg["theme"] in self.available_themes:
            self.theme = self.cfg["theme"]
        if self.timer:
            self.timer.stop()
        self.timer = self.set_interval(self.cfg["refresh"], self.tick)
        self.on_resize()
        if self.cfg["phone"] != (self.phone is not None):
            self.start_phone() if self.cfg["phone"] else self.stop_phone()

    # ── the phone page, served from the dashboard ──
    def start_phone(self):
        from .server import address, listen, load_remote, pairing_link, serving_elsewhere  # only for those who turn it on
        port = int(self.cfg["port"])
        try:
            self.phone = listen(port, self.demo, self.watch)
        except OSError:
            if not serving_elsewhere(port):
                self.cfg["phone"] = False
                return self.notify(f"Port {port} is taken by another program. Pick another: plexonator --set port=7434",
                                   severity="error", timeout=15)
            self.phone = []  # plexonator --serve has it: pairing goes through the shared device file
        else:
            self.phone[0].remote.start()
            for httpd in self.phone:
                threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.phone_url = address(port)
        if not self.phone_url:
            return self.notify("Install Tailscale on this computer and your phone, signed in to the same account, "
                               "then turn Phone on again.", severity="warning", timeout=30)
        if self.phone and not load_remote()["devices"]:
            self.push_screen(PairPhone(self.phone_url, *pairing_link(self.phone_url)[1:]))

    def stop_phone(self):
        for httpd in self.phone or []:
            httpd.remote.running = False
            httpd.shutdown()  # at most half a second; the port is free again only once both are done
            httpd.server_close()
        self.phone = self.phone_url = None

    def action_pair(self):
        if self.phone is None:
            return self.notify("Turn Phone on first: press s.", severity="warning")
        if not self.phone_url:
            return self.notify("Tailscale is not signed in on this computer.", severity="warning")
        from .server import address, pairing_link
        self.phone_url = address(int(self.cfg["port"]))  # https may have arrived since
        self.push_screen(PairPhone(self.phone_url, *pairing_link(self.phone_url)[1:]))

    def on_resize(self, event=None):
        if not self.main:
            return  # a resize can arrive before mount
        size = event.size if event else self.size  # self.size is still the old size during a resize
        self.main.query_one("#logo").display = self.cfg["logo"] and size.width >= 88 and size.height >= 30
        self.main.query_one("#top").set_class(size.width < 124, "narrow")  # side-pane widths: stack the boxes
        self.main.query_one("#top").set_class(size.width < PHONE, "phone")  # phone widths: the agents get the whole screen
        self.call_after_refresh(self.tick)  # bars are sized from the laid-out panel width

    def action_settings(self):
        self.push_screen(Settings(), lambda _: self.apply_config())

    def on_data_table_row_selected(self, event):
        self.open_row(event.cursor_row)

    def open_row(self, row):
        if self.screen is self.main and row < len(self.rows):  # a tap can also select: open once
            self.push_screen(Detail(self.rows[row]["id"]))

    def tasks(self):
        """The board's tasks as the screens show them."""
        if self.demo:
            return list(DEMO_TASKS) if self.demo == "busy" else []
        data = board.tasks()
        by_id = {t["id"]: t for t in data}
        return [board.public(t, by_id) for t in data]

    def action_tasks(self):
        self.push_screen(Tasks())

    def action_rules(self):
        self.push_screen(Rules())

    def action_new(self, task=False):
        if not self.cfg["replies"]:
            return self.notify("Starting agents needs Replies on: press s.", severity="warning")
        agents = [n.strip() for n in self.cfg["agents"].split(",") if n.strip() and shutil.which(n.strip())]
        if not agents:
            return self.notify("None of the agents in the settings is installed.", severity="warning")
        row = self.main.query_one("#agents", DataTable).cursor_row
        folder = self.rows[row]["cwd"] if row < len(self.rows) else str(HOME)  # next to the selected agent
        after = [(t["id"], t["title"]) for t in self.tasks() if t["state"] in board.OPEN] if task else ()
        self.push_screen(NewAgent(folder.replace(str(HOME), "~", 1), agents, task, after), self.start_agent)

    def start_agent(self, choice):
        if not choice or self.demo:
            return
        folder, agent = os.path.realpath(os.path.expanduser(choice["folder"].strip())), choice["agent"]
        if not os.path.isdir(folder):
            return self.notify("That folder does not exist.", severity="error")
        if isinstance(self.screen, Tasks):  # asked from the board: onto the queue
            board.add(choice["prompt"], folder, agent, [choice["after"]] if choice["after"] else [], choice["check"], choice["worktree"])
            return self.screen.show()
        self.notify(f"Starting {agent} in {folder}…")

        def run():  # cmux waits until the agent is ready: up to a minute, so not on the UI thread
            ok, message, _, _ = start_agent(folder, agent, " ".join(choice["prompt"].split()), choice["worktree"])
            self.call_from_thread(self.notify, message, severity="information" if ok else "error")
        threading.Thread(target=run, daemon=True).start()

    def selected(self):
        """The agent row under the cursor, if the list is in front and that row is a session of its own."""
        row = self.main.query_one("#agents", DataTable).cursor_row
        r = self.rows[row] if self.screen is self.main and row < len(self.rows) else None
        if r and r.get("sub"):
            self.notify("That is a subagent: it belongs to the session above it.", severity="warning")
            return None
        return r

    def action_rename(self):
        r = self.selected()
        if not r:
            return

        def done(name):
            if name is not None and not rename(r, " ".join(name.split())[:60]):
                self.notify("This agent has no session to keep a name in.", severity="warning")
        self.push_screen(Reply(f"{r['name']} · {os.path.basename(r['cwd'])}", "RENAME", r["title"] if r.get("named") else "",
                               "enter save · empty enter names it automatically · esc cancel"), done)

    def action_stop(self):
        r = self.selected()
        if not r:
            return
        if not self.cfg["replies"]:
            return self.notify("Stopping agents needs Replies on: press s.", severity="warning")
        pane = " and close its tmux pane" if r["where"].startswith("tmux") else ""

        def done(yes):
            if yes:  # a stubborn process takes up to ten seconds: not on the UI thread
                threading.Thread(target=lambda: self.call_from_thread(
                    self.notify, "Stopped." if stop(r) else "It did not stop.", severity="information"), daemon=True).start()
        self.push_screen(Confirm(f"Stop {r['title'] or r['name']}?",
                                 f"This ends {r['name']} in {r['cwd'].replace(str(HOME), '~', 1)}{pane}. "
                                 "The conversation stays on disk, so it can be resumed later."), done)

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

    # ── rendering ──
    def keep_focus(self):
        """The table is the only thing to navigate; a click elsewhere must not leave nothing focused."""
        if self.main and self.screen is self.main and self.focused is None:
            self.main.query_one("#agents", DataTable).focus()

    def on_click(self):
        self.call_after_refresh(self.keep_focus)

    def on_app_focus(self):
        self.call_after_refresh(self.keep_focus)

    def think(self):
        """Names, digests, the task board and second opinions, unless the phone service does them already."""
        if self.demo or self.phone or self.thinking:
            return
        self.thinking = True

        def run():
            try:
                self.brain.step(self.rows, self.cfg)
            except Exception:
                pass
            finally:
                self.thinking = False
        threading.Thread(target=run, daemon=True).start()

    def tick(self):
        self.think()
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
            f"[b $accent]AGNT[/] {sum(not r.get('sub') for r in self.rows)} running · {sum(r['cpu'] for r in self.rows):.0f}% cpu · "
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
            files = self.watch.tokens.get(prov, {})
            for i, (label, since) in enumerate(spans):
                t = totals(files, since)
                name = f"[b $accent]{prov.upper():<7}[/]" if i == 0 else " " * 7
                lines.append(f"{name} [dim]{label:<7}[/]{human(t[0]):>8}{human(t[1]):>8}{human(t[2]):>9}"
                             f"{human(t[3]):>9}[b]{human(sum(t)):>8}[/]")
        limits = codex_limits(self.watch.tokens.get("codex", {}), time.time())
        if limits:
            lines.append("[b $accent]CODEX  [/] [dim]limits [/]" + "   ".join(
                f"[dim]{label}[/] {bar(used, 12)} {used:.0f}%" for label, used in limits))
        box = self.main.query_one("#tok")
        box.update("\n".join(lines))
        box.border_subtitle = self.watch.status

    def render_agents(self):
        self.rows = rows = self.watch.rows(self.cfg["agents"])
        phone, narrow = self.size.width < PHONE, self.size.width < 124
        # the task column takes the spare width
        task_w = max(12, self.size.width - 27) if phone else 20 if narrow else max(16, self.size.width - 117)
        table = self.main.query_one("#agents", DataTable)
        cursor = table.cursor_row
        table.clear(columns=True)  # columns too: their widths never shrink otherwise
        table.add_columns(*(("", "AGENT", "TASK", "CTX") if phone else ("", "AGENT", "PROJECT", "TASK", "STATE", "CTX") if narrow else
                            ("", "AGENT", "PROJECT", "TASK", "STATE", "CTX", "TOKENS", "CPU", "MEM", "ACTIVE", "WHERE")))
        now = time.time()
        for r in rows:
            cwd = r["cwd"].replace(str(HOME), "~", 1)
            sym, word, style, _ = STATES[r["state"]]
            pct = ctx_pct(r)
            ctx_style = "" if pct is None else "red" if pct >= 85 else "yellow" if pct >= 60 else "green"
            cells = [
                Text.assemble((sym, style), ("⚠", "bold yellow")) if any(s for s, _ in r["clash"]) else
                Text.assemble((sym, style), ("ϟ", "bold yellow")) if r.get("stuck") and r["state"] != "needs" else Text(sym, style=style),
                Text("└ " + r["sub"][:16]) if r.get("sub") else Text(r["name"], style="bold"),
                Text("" if r.get("sub") else os.path.basename(cwd)[:14] if narrow else cwd if len(cwd) < 25 else "…" + cwd[-24:]),
                Text(r["title"][:task_w].ljust(task_w)),
                Text(word, style=style),
            ]
            if phone:  # no room for project and state: the symbol is the state, the project stands in for a missing task
                cells = [cells[0], Text("└ " + r["sub"][:8]) if r.get("sub") else cells[1],
                         Text((r["title"] or os.path.basename(cwd))[:task_w].ljust(task_w))]
            if narrow:
                cells.append(Text("—" if pct is None else f"{pct:3.0f}%", style=ctx_style, justify="right"))
            else:
                cells += [
                    Text("—" if pct is None else f"{pct:3.0f}% {human(r['ctx']):>5}", style=ctx_style, justify="right"),
                    Text(human(sum(r["tok"])) if r.get("tok") else "—", justify="right"),
                    Text("—" if r.get("sub") else f"{r['cpu']:4.0f}%", justify="right"),  # a subagent has no process of its own
                    Text("—" if r.get("sub") else human(r["mem"], "B"), justify="right"),
                    Text(dur(now - r["act"]) + " ago" if r["act"] else "—", justify="right"),
                    Text(r["where"]),
                ]
            table.add_row(*cells)
        table.move_cursor(row=cursor)
        subs = sum(bool(r.get("sub")) for r in rows)
        count = {k: sum(r["state"] == k and not r.get("sub") for r in rows) for k in STATES}
        clashing = sum(any(s for s, _ in r["clash"]) for r in rows)
        stuck = sum(bool(r.get("stuck")) and r["state"] != "needs" for r in rows)
        if now - self.rules_at > 30:  # reads the answers file: not on every frame
            self.rules_at, self.rules_n = now, len(DEMO_SUGGESTIONS if self.demo == "busy" else [] if self.demo else learn.suggestions())
        queue = [t["state"] for t in self.tasks() if t["state"] in board.OPEN]
        extra = (f" · ϟ {stuck} stuck" if stuck else "") + (f" · {len(queue)} tasks open (t)" if queue else "") + \
            (f" · {self.rules_n} rules to add (l)" if self.rules_n else "")
        table.border_title = (f"AGENTS  {count['needs']} need you · " if count["needs"] else "AGENTS  ") + \
            f"{count['working']} working / {len(rows) - subs}" + (f" · {subs} subagents" if subs else "") + (f" · ⚠ {clashing} editing the same files" if clashing else "") + extra
        table.border_subtitle = "enter details · g go to pane · a new agent" + (" · phone on" if self.phone is not None else "")
