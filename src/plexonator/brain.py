"""The work plexonator does on its own, in whichever process claims it (the phone service, else a dashboard):
naming sessions, digests of finished turns, second opinions, the task board, and notices about all of it."""
import os
import shutil
import threading
import time
import urllib.request

from . import board, config, work
from .agents import autoname, haiku, oneshot, read_chat, read_detail
from .config import load_json
from .digest import digests_file, make, note
from .health import nudge
from .mux import send, spawn, stop


def push(url, text):
    """Post one line to the notification address from the settings (ntfy and the like)."""
    if not str(url).startswith(("https://", "http://")):
        return
    try:
        request = urllib.request.Request(url, data=text.encode(), headers={"Title": "plexonator", "User-Agent": "plexonator"})
        urllib.request.urlopen(request, timeout=5).close()
    except (OSError, ValueError):
        pass


def tell(r, text):
    """Type one prompt into an agent's pane and send it."""
    return bool(r.get("target")) and send(r["target"], " ".join(str(text).split())[:4000], "enter")


def start_agent(folder, agent, prompt="", worktree=False, name=""):
    """Start an agent, in a worktree of its own when asked and the folder is in a git repository.
    Returns (started, what to tell the person, the folder it runs in, its branch or "")."""
    cwd, branch = folder, ""
    if worktree and work.root(folder):
        made, info = work.make(folder, name or prompt[:40] or os.path.basename(folder.rstrip("/")))
        if not made:
            return False, info, folder, ""
        cwd, branch = made, info
    ok, message = spawn(cwd, agent, " ".join(prompt.split()))
    if not ok and branch:
        work.remove(cwd)
    return ok, message + (f" Its own branch: {branch}." if ok and branch else ""), cwd, branch


def fix(r, kind):
    """Help a stuck agent: interrupt it, tell it to step back, compact its context, or start it again from a
    summary of its session. Returns (done, what to tell the person)."""
    found = r.get("stuck") or {"kind": "", "what": ""}
    if kind == "interrupt":
        return send(r.get("target"), key="escape"), "Interrupted."
    if kind in ("nudge", "compact"):
        if r["state"] == "working":
            send(r.get("target"), key="escape")
            time.sleep(1.2)
        ok = tell(r, nudge(found)) if kind == "nudge" else send(r.get("target"), "/compact", "enter")
        return ok, "Told it to step back." if kind == "nudge" else "Compacting its context."
    if kind == "restart":
        chat = read_chat(r["log"], r["name"], keep=120) if r.get("log") else []
        lines = "\n".join(f"{'Person' if m['role'] == 'you' else 'Agent'}: {m['text'][:700]}" for m in chat if m["role"] != "tool")[-14000:]
        summary = haiku("Summarise this coding session so a fresh agent can continue it: the goal, what is done, what is left, "
                        "what was tried and failed, and the files that matter. At most 12 short lines, plain text.\n\n" + lines,
                        lines=14) if lines else ""
        if not summary:
            return False, "Could not write a summary of this session, so it was left running."
        if not stop(r):
            return False, "It did not stop."
        ok, message = spawn(r["cwd"], r["name"], "Continue this work where the previous session stopped. Its summary: " + " ".join(summary.split()))
        return ok, "Started again from a summary." if ok else message
    return False, "Unknown fix."


class Brain:
    def __init__(self):
        self.states, self.stuck, self.named, self.working, self.checks = {}, {}, 0, set(), []

    def step(self, rows, cfg):
        """Called every couple of seconds with the fresh agent rows. Slow work goes to threads of its own."""
        if not board.claim():
            return
        now, url = time.time(), str(cfg.get("notify_url") or "")
        if now - self.named > 30:
            self.named = now
            self.run("names", lambda: [autoname(r) for r in rows])
        for r in rows:
            key = r.get("key")
            if r.get("sub") or not key:
                continue
            before, self.states[key] = self.states.get(key), r["state"]
            if before in ("working", "needs") and r["state"] in ("done", "idle"):
                self.run("turn " + key, lambda r=r: self.turn_done(r, cfg))
            kind = (r.get("stuck") or {}).get("kind")
            if kind and self.stuck.get(key) != kind and url:
                # the project name only: this line leaves the machine
                push(url, f"{r['name']} looks stuck in {os.path.basename(r['cwd']) or r['cwd']}")
            self.stuck[key] = kind
        self.settle(rows, url)
        events = board.tick(rows, self.start_task, tell, self.check_task, int(cfg.get("parallel") or 3))
        self.announce(events, url)

    def run(self, name, job):
        """One background job per name at a time; a failure there never reaches the caller."""
        if name in self.working:
            return

        def safe():
            try:
                job()
            except Exception:
                pass
            finally:
                self.working.discard(name)
        self.working.add(name)
        threading.Thread(target=safe, daemon=True).start()

    def announce(self, events, url):
        for task, event in events:
            if url:
                push(url, f"A task {'is done' if event == 'done' else 'failed'} in {os.path.basename(task['folder'].rstrip('/')) or task['folder']}")

    def turn_done(self, r, cfg):
        """An agent finished a turn: write its digest, tell the person, and ask for a second opinion on its changes."""
        time.sleep(1.5)  # let the Stop hook and the last log lines land
        entries = load_json(digests_file(), {}).get(r["key"], [])
        since = entries[-1]["at"] if entries else max(r["started"], time.time() - 3600)
        # the hook's state file holds the agent's last words
        hook = load_json(config.STATE / f"{r['key']}.json", {}) if r["name"] == "claude" else {}
        detail = read_detail(r["log"], r["name"]) if r.get("log") else {}
        st = load_json(config.CACHE, {}).get(r["name"], {}).get(str(r["log"]), {})
        entry = make({**r, "hook": hook}, st, since, detail, lambda text: haiku(text, lines=3))
        if not (entry["text"] or entry["files"] or entry["commits"]):
            return
        note(r["key"], entry)
        self.second_opinion(r, cfg, entry.get("asked", ""))

    def second_opinion(self, r, cfg, asked, force=False):
        by = board.reviewer(cfg.get("review"), r["name"])
        if not by:
            return False
        found = work.changes(r["cwd"])
        top = work.root(r["cwd"])
        if not found or not found["hash"]:
            return False
        last = load_json(board.reviews_file(), {}).get(top, {})
        if last.get("hash") == found["hash"] and not (force and last.get("state") != "running"):
            return False
        board.note_review(top, {"hash": found["hash"], "by": by, "at": time.time(), "state": "running", "text": ""})
        text = board.review(by, r["cwd"], found["text"], asked, oneshot)
        board.note_review(top, {"hash": found["hash"], "by": by, "at": time.time(), "state": "done" if text else "failed", "text": text})
        return True

    def start_task(self, task, base):
        """Start a queued task's agent. A task that follows another starts from that one's finished work."""
        folder = base["cwd"] if base else task["folder"]
        if not os.path.isdir(folder):
            return None, "", "Its folder is gone"
        if not shutil.which(task["agent"]):
            return None, "", f"{task['agent']} is not installed"
        if base:
            work.commit_all(work.root(base["cwd"]) or base["cwd"], base["title"])
        ok, message, cwd, branch = start_agent(folder, task["agent"], task["prompt"], task.get("worktree"), task["title"])
        return (cwd, branch, "") if ok else (None, "", message)

    def check_task(self, task):
        board.run_check(task, lambda passed, output: self.checks.append((task["id"], passed, output)))

    def settle(self, rows, url):
        """Hand finished checks to the board. Called with fresh rows, so a failed check can go back to its agent."""
        for task_id, passed, output in self.checks[:]:
            self.checks.remove((task_id, passed, output))
            self.announce(board.checked(task_id, passed, output, rows, tell), url)
