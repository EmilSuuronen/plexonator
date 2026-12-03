"""The task board: prompts queued for agents, started when their turn comes, and the second opinion
another model gives on finished work. One process runs the board at a time; any may add to it."""
import fcntl
import os
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from . import config
from .config import load_json, save_json

OPEN = ("queued", "starting", "running", "checking")
STATE_WORD = {"queued": "Queued", "starting": "Starting", "running": "Running", "checking": "Checking",
              "done": "Done", "failed": "Failed", "canceled": "Canceled"}


def tasks_file():
    return config.CACHE.parent / "tasks.json"


@contextmanager
def locked():
    """One writer of the board at a time, across the server and the dashboard."""
    config.CACHE.parent.mkdir(parents=True, exist_ok=True)
    with open(config.CACHE.parent / "tasks.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def tasks():
    return load_json(tasks_file(), {}).get("tasks", [])


def update(change):
    """Run change(list of tasks) under the lock and save. Returns what change returned."""
    with locked():
        data = tasks()
        out = change(data)
        save_json(tasks_file(), {"tasks": data})
        return out


def add(prompt, folder, agent, after=(), check="", worktree=True, to="", title=""):
    """Queue one task. after: ids of tasks that must be done first. check: a command that must pass before the
    task counts as done. to: the session of a running agent to give it to, instead of starting a new one."""
    prompt = prompt.strip()
    task = {"id": secrets.token_hex(3), "title": (title or " ".join(prompt.split()))[:80], "prompt": prompt, "folder": folder,
            "agent": agent, "after": list(after), "check": check.strip(), "worktree": bool(worktree), "to": to,
            "state": "queued", "made": time.time(), "note": "", "tries": 0}
    update(lambda data: data.append(task))
    return task


def act(task_id, action):
    """cancel, retry or delete one task. Canceling never stops the agent: stop that from its own page."""
    def change(data):
        t = next((t for t in data if t["id"] == task_id), None)
        if not t:
            return False
        if action == "delete":
            data.remove(t)
            for other in data:
                other["after"] = [i for i in other.get("after", []) if i != task_id]
        elif action == "cancel" and t["state"] in OPEN:
            t.update(state="canceled", ended=time.time(), note="")
        elif action == "retry" and t["state"] in ("failed", "canceled", "done"):
            for k in ("cwd", "branch", "pid", "born", "key", "started", "ended", "seen"):
                t.pop(k, None)
            t.update(state="queued", note="", tries=0)
        else:
            return False
        return True
    return update(change)


def claim(now=None):
    """True when this process runs the board: the first to ask, until it stops asking for 20 seconds."""
    now, path, me = now or time.time(), config.CACHE.parent / "board.owner", os.getpid()
    with locked():
        owner = load_json(path, {})
        alive = owner.get("pid") and os.path.exists(f"/proc/{owner['pid']}") and now - owner.get("t", 0) < 20
        if alive and owner["pid"] != me:
            return False
        save_json(path, {"pid": me, "t": now})
        return True


def row_of(task, rows):
    """The agent row that works on a task: by process, checked against when that process started."""
    return next((r for r in rows if not r.get("sub") and r["pid"] == task.get("pid") and abs(r["started"] - task.get("born", 0)) < 2), None)


def tick(rows, start, tell, check, parallel=3, now=None):
    """Move every task one step. rows: the agents now. start(task) -> (cwd, branch, error); tell(row, text) -> typed;
    check(task): run its check in the background and report with checked(). Returns [(task, event)] for notices."""
    now, events = now or time.time(), []

    def change(data):
        by_id = {t["id"]: t for t in data}
        taken = {t.get("pid") for t in data if t["state"] in ("running", "checking")}
        busy = sum(t["state"] in ("starting", "running", "checking") and not t.get("to") for t in data)
        for t in data:
            if t["state"] == "queued":
                deps = [by_id[i] for i in t.get("after", []) if i in by_id]
                bad = next((d for d in deps if d["state"] in ("failed", "canceled")), None)
                waiting = next((d for d in deps if d["state"] != "done"), None)
                if bad:
                    t["note"] = f"Blocked: “{bad['title'][:40]}” {STATE_WORD[bad['state']].lower()}"
                elif waiting:
                    t["note"] = f"After “{waiting['title'][:40]}”"
                elif t.get("to"):
                    r = next((r for r in rows if not r.get("sub") and r.get("key") == t["to"]), None)
                    if not r:
                        t.update(state="failed", ended=now, note="That agent is no longer running")
                        events.append((t, "failed"))
                    elif r["state"] in ("done", "idle") and r["pid"] not in taken:
                        if tell(r, t["prompt"]):
                            t.update(state="running", started=now, pid=r["pid"], born=r["started"], cwd=r["cwd"], seen=False, note="")
                            taken.add(r["pid"])
                        else:
                            t["note"] = "Could not type into that agent"
                    else:
                        t["note"] = "Waits for that agent to be free"
                elif busy < parallel:
                    base = next((d for d in deps if d.get("branch") and d.get("cwd")), None)
                    cwd, branch, error = start(t, base)
                    if error:
                        t.update(state="failed", ended=now, note=error)
                        events.append((t, "failed"))
                    else:
                        t.update(state="starting", started=now, cwd=cwd, branch=branch, note="")
                        busy += 1
                else:
                    t["note"] = "Waits for a free slot"
            elif t["state"] == "starting":
                r = next((r for r in sorted(rows, key=lambda r: r["started"]) if not r.get("sub") and r["name"] == t["agent"]
                          and os.path.realpath(r["cwd"]) == os.path.realpath(t["cwd"]) and r["started"] >= t["started"] - 5
                          and r["pid"] not in taken), None)
                if r:
                    t.update(state="running", pid=r["pid"], born=r["started"], seen=r["state"] == "working")
                    taken.add(r["pid"])
                elif now - t["started"] > 120:
                    t.update(state="failed", ended=now, note="The agent did not start")
                    events.append((t, "failed"))
            elif t["state"] == "running":
                r = row_of(t, rows)
                if not r:
                    t.update(state="done" if t.get("seen") else "failed", ended=now, note="" if t.get("seen") else "The agent stopped before it finished")
                    events.append((t, t["state"]))
                    continue
                t["key"] = r.get("key") or t.get("key")
                if r["state"] == "working":
                    t.update(seen=True, note="")
                elif r["state"] == "needs":
                    t["note"] = "Needs you"
                elif (t.get("seen") or now - t["started"] > 90) and now - (r.get("act") or 0) > 4:
                    if t.get("check"):
                        t.update(state="checking", note=f"Running {t['check']}")
                        check(t)
                    else:
                        t.update(state="done", ended=now, note="")
                        events.append((t, "done"))
    update(change)
    return events


def checked(task_id, passed, output, rows, tell, now=None):
    """The result of a task's check. A failed check goes back to the agent twice; after that the task fails."""
    events = []

    def change(data):
        t = next((t for t in data if t["id"] == task_id and t["state"] == "checking"), None)
        if not t:
            return
        if passed:
            t.update(state="done", ended=now or time.time(), note=f"{t['check']} passed")
            events.append((t, "done"))
            return
        t["tries"] = t.get("tries", 0) + 1
        r = row_of(t, rows)
        tail = "\n".join(output.strip().splitlines()[-25:])[-2500:]
        if r and t["tries"] <= 2 and tell(r, f"The check `{t['check']}` failed. Fix it. Its last lines: {' '.join(tail.split())[:1500]}"):
            t.update(state="running", seen=False, note=f"{t['check']} failed: sent back to the agent ({t['tries']} of 2)")
        else:
            t.update(state="failed", ended=now or time.time(), note=f"{t['check']} failed")
            events.append((t, "failed"))
    update(change)
    return events


def run_check(task, done):
    """Run a task's check command in its folder, off the main thread; done(passed, output) when it ends."""
    def run():
        try:
            r = subprocess.run(["sh", "-c", task["check"]], cwd=task["cwd"], capture_output=True, text=True, errors="replace",
                               timeout=1200, stdin=subprocess.DEVNULL)
            done(r.returncode == 0, r.stdout + r.stderr)
        except (OSError, subprocess.SubprocessError) as e:
            done(False, str(e))
    threading.Thread(target=run, daemon=True).start()


def public(task, by_id):
    """A task as a device sees it."""
    return {"id": task["id"], "title": task["title"], "prompt": task["prompt"][:4000], "state": task["state"], "note": task.get("note", ""),
            "agent": task["agent"], "project": os.path.basename(task["folder"].rstrip("/")) or task["folder"], "folder": task["folder"],
            "after": [{"id": i, "title": by_id[i]["title"], "state": by_id[i]["state"]} for i in task.get("after", []) if i in by_id],
            "check": task.get("check", ""), "branch": task.get("branch", ""), "made": task["made"], "started": task.get("started"),
            "ended": task.get("ended"), "to": task.get("to", ""), "pid": task.get("pid") if task["state"] in ("running", "checking") else None}


def suggest_checks(folder):
    """Checks worth offering for a folder, from what its project files say."""
    out = []
    try:
        names = set(os.listdir(folder))
    except OSError:
        return out
    if "package.json" in names:
        scripts = load_json(Path(folder) / "package.json", {}).get("scripts") or {}
        run = "pnpm" if "pnpm-lock.yaml" in names else "yarn" if "yarn.lock" in names else "bun" if "bun.lockb" in names else "npm"
        out += [f"{run} {'run ' if run == 'npm' and s != 'test' else ''}{s}" for s in ("test", "typecheck", "lint", "build") if s in scripts]
    if "pyproject.toml" in names or "pytest.ini" in names or "setup.py" in names:
        out.append("pytest -q")
    if "Cargo.toml" in names:
        out.append("cargo test")
    if "go.mod" in names:
        out.append("go test ./...")
    if "Makefile" in names:
        out.append("make test")
    return out[:4]


# ── the second opinion ──────────────────────────────────────────────────────
REVIEWERS = ("codex", "gemini", "claude")
ASK = ("You are the second opinion on another coding agent's work. {asked}Below is its diff.\n"
       "Report only real problems: bugs, broken behaviour, security holes, missing pieces the task needs. No style notes, "
       "no praise. At most 6 findings, most serious first, one per line as: `file:line` problem. Then how to fix it, in a few words.\n"
       "If you find nothing that must change, answer exactly: No problems found.\n\n{diff}")


def reviewer(setting, agent):
    """Which installed tool reviews an agent's work: the one named in the settings, or with "auto" the first
    of codex, gemini and claude that is not the agent itself. None when reviews are off or nothing fits."""
    setting = str(setting or "off").lower()
    if setting == "off":
        return None
    if setting != "auto":
        return setting if setting in REVIEWERS and shutil.which(setting) else None
    return next((name for name in REVIEWERS if name != agent and shutil.which(name)), None)


def reviews_file():
    return config.CACHE.parent / "reviews.json"


def review(by, cwd, diff, asked, run):
    """Ask `by` for its opinion on a diff. run(cmd, text, cwd, timeout) -> output. Returns the findings or ""."""
    text = ASK.format(asked=f"The task was: {asked}\n" if asked else "", diff=diff[:60_000])
    if by == "codex":
        fd, out = tempfile.mkstemp(suffix=".txt")
        os.close(fd)
        try:
            run(["codex", "exec", "-s", "read-only", "--ephemeral", "--skip-git-repo-check", "-C", cwd, "-o", out, "-"], text, cwd, 420)
            with open(out, errors="replace") as f:
                return f.read().strip()[:6000]
        except OSError:
            return ""
        finally:
            try:
                os.unlink(out)
            except OSError:
                pass
    if by == "gemini":
        return run(["gemini", "-p", "Follow the instructions given on standard input."], text, cwd, 420)[:6000]
    return run(["claude", "-p", "--model", "sonnet", "--no-session-persistence", "--tools", "", "--strict-mcp-config",
                "--setting-sources", ""], text, cwd, 420)[:6000]


def note_review(top, entry):
    with locked():
        data = {k: v for k, v in load_json(reviews_file(), {}).items() if time.time() - v.get("at", 0) < 14 * 86400}
        data[top] = entry
        save_json(reviews_file(), data)
