"""An agent's own copy of a repository (a git worktree on its own branch), what it changed there,
and bringing that work back: merge, pull request or throw away. Standard library and git only."""
import hashlib
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

from . import config
from .config import load_json, save_json
from .learn import main_repo

LIMIT = 3000  # diff lines sent to a device; the rest is counted, not shown


def git(cwd, *args, timeout=30):
    """(exit code, output) of one git command; (1, "") when git is missing or it took too long."""
    try:
        r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, errors="replace", timeout=timeout,
                           env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0"})
        return r.returncode, (r.stdout if r.returncode == 0 else r.stderr or r.stdout).strip("\n")
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def root(cwd):
    """The top folder of the checkout `cwd` is in, or "" outside git."""
    rc, out = git(cwd, "rev-parse", "--show-toplevel", timeout=5) if os.path.isdir(cwd) else (1, "")
    return out if rc == 0 else ""


def records():
    return load_json(config.CACHE.parent / "worktrees.json", {})


def worktree_of(cwd):
    """The record of the plexonator worktree `cwd` is in: {path, repo, base, branch}, or None."""
    cwd = os.path.realpath(cwd)
    for path, rec in records().items():
        if (cwd == path or cwd.startswith(path + "/")) and os.path.isdir(path):
            return {"path": path, **rec}
    return None


def target(wt):
    """(the branch a worktree's work goes back into, the checkout that has it checked out or "").
    That is the branch it started from; once that one is gone (merged and removed), the trunk before it."""
    branch = wt["base"] if git(wt["repo"], "rev-parse", "--verify", "-q", f"refs/heads/{wt['base']}")[0] == 0 else wt.get("trunk") or wt["base"]
    here = ""
    for block in git(wt["repo"], "worktree", "list", "--porcelain")[1].split("\n\n"):
        lines = block.splitlines()
        if f"branch refs/heads/{branch}" in lines and lines and lines[0].startswith("worktree "):
            here = lines[0][9:]
    return branch, here


def slug(text, fallback="work"):
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:32].strip("-") or fallback


def make(folder, name):
    """Give a new agent its own worktree of the repository `folder` is in, on branch plex/<name>, starting from
    what is checked out there now. Returns (folder to start the agent in, branch) or (None, why not)."""
    top = root(folder)
    if not top:
        return None, "That folder is not in a git repository."
    if git(top, "rev-parse", "--verify", "-q", "HEAD")[0] != 0:
        return None, "That repository has no commit yet."
    main = main_repo(top) or top
    base = git(top, "symbolic-ref", "--short", "-q", "HEAD")[1] or git(top, "rev-parse", "--short", "HEAD")[1]
    wanted, n = slug(name), 1
    name = wanted
    while os.path.exists(Path(main) / ".plexonator" / "worktrees" / name) or git(main, "rev-parse", "--verify", "-q", f"plex/{name}")[0] == 0:
        n += 1
        name = f"{wanted}-{n}"
    path = str(Path(main) / ".plexonator" / "worktrees" / name)
    rc, out = git(top, "worktree", "add", "-b", f"plex/{name}", path, "HEAD", timeout=120)
    if rc != 0:
        return None, f"git could not make the worktree: {out.splitlines()[-1] if out else 'no reason given'}"
    try:  # keep it out of the main checkout's status, without touching a tracked file
        exclude = Path(git(main, "rev-parse", "--git-common-dir")[1])
        exclude = (exclude if exclude.is_absolute() else Path(main) / exclude) / "info" / "exclude"
        if ".plexonator/" not in (exclude.read_text() if exclude.exists() else ""):
            exclude.parent.mkdir(parents=True, exist_ok=True)
            with open(exclude, "a") as f:
                f.write("\n.plexonator/\n")
        local = Path(main) / ".claude" / "settings.local.json"  # your allow rules are not committed: bring them along
        if local.exists() and not (Path(path) / ".claude" / "settings.local.json").exists():
            (Path(path) / ".claude").mkdir(exist_ok=True)
            shutil.copy2(local, Path(path) / ".claude" / "settings.local.json")
    except OSError:
        pass
    parent = worktree_of(top)  # started from another agent's worktree: its work goes back there, or to that one's trunk
    save_json(config.CACHE.parent / "worktrees.json", {**records(), path: {
        "repo": main, "base": base, "trunk": (parent or {}).get("trunk") or base, "branch": f"plex/{name}", "made": time.time()}})
    sub = os.path.relpath(os.path.realpath(folder), top)
    start = os.path.join(path, sub) if sub != "." and os.path.isdir(os.path.join(path, sub)) else path
    return start, f"plex/{name}"


def parse(diff, limit=LIMIT):
    """A unified diff as [{path, status, add, del, hunks: [{head, lines: [[kind, old, new, text]]}]}] with at most
    `limit` lines in all; kind is "+", "-" or " ". Returns (files, True when lines were left out)."""
    files, cur, hunk, shown, cut = [], None, None, 0, False
    old = new = 0
    for line in diff.split("\n"):
        if line.startswith("diff --git "):
            m = re.match(r"diff --git a/(.*) b/(.*)$", line)
            cur = {"path": m.group(2) if m else line[11:], "status": "changed", "add": 0, "del": 0, "hunks": []}
            files.append(cur)
            hunk = None
        elif cur is None:
            continue
        elif hunk is None and line.startswith(("new file", "deleted file", "rename to ", "Binary files", "GIT binary")):
            cur["status"] = {"new": "new", "del": "deleted", "ren": "renamed"}.get(line[:3], "binary")
            if line.startswith("rename to "):
                cur["path"] = line[10:]
        elif line.startswith("@@"):
            m = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@(.*)", line)
            old, new = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
            hunk = {"head": (m.group(3).strip() if m else "")[:80], "lines": []}
            cur["hunks"].append(hunk)
        elif hunk is not None and line[:1] in ("+", "-", " "):
            kind = line[0]
            cur["add"] += kind == "+"
            cur["del"] += kind == "-"
            if shown < limit:
                hunk["lines"].append([kind, old if kind != "+" else 0, new if kind != "-" else 0, line[1:][:400]])
                shown += 1
            else:
                cut = True
            old += kind != "+"
            new += kind != "-"
    return files, cut


def changes(cwd):
    """What the agent in `cwd` changed: against the branch its worktree started from, or, in a checkout it
    shares, everything not committed. None outside git."""
    top = root(cwd)
    if not top:
        return None
    wt = worktree_of(cwd)
    base = target(wt)[0] if wt else ""
    since = git(top, "merge-base", base, "HEAD")[1] if wt else ""
    since = since or "HEAD"
    rc, diff = git(top, "diff", "--no-color", "--no-ext-diff", "-M", since, timeout=60)
    diff = diff if rc == 0 else ""
    for name in git(top, "ls-files", "--others", "--exclude-standard")[1].splitlines()[:60]:
        path = Path(top) / name
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 300_000:
                diff += f"\ndiff --git a/{name} b/{name}\nnew file mode 100644\nBinary files /dev/null and b/{name} differ"
                continue
            text = path.read_bytes()
            if b"\0" in text[:8000]:
                diff += f"\ndiff --git a/{name} b/{name}\nnew file mode 100644\nBinary files /dev/null and b/{name} differ"
                continue
            lines = text.decode(errors="replace").split("\n")
            lines = lines[:-1] if lines and lines[-1] == "" else lines
            diff += (f"\ndiff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n"
                     + "\n".join("+" + l for l in lines))
        except OSError:
            continue
    files, cut = parse(diff)
    commits = git(top, "log", "--format=%s", "-n", "30", f"{base}..HEAD")[1].splitlines() if wt else []
    return {"worktree": bool(wt), "base": base, "repo": os.path.basename(main_repo(top) or top),
            "branch": git(top, "symbolic-ref", "--short", "-q", "HEAD")[1], "files": files, "cut": cut,
            "add": sum(f["add"] for f in files), "del": sum(f["del"] for f in files), "commits": commits,
            "hash": hashlib.sha1(diff.encode()).hexdigest()[:12] if diff.strip() else "", "text": diff}


def commit_all(top, message):
    """Commit whatever the agent left uncommitted. True when the worktree is clean afterwards."""
    git(top, "add", "-A")
    if git(top, "diff", "--cached", "--quiet")[0] != 0:
        rc, out = git(top, "commit", "-q", "-m", message[:200] or "Agent work", timeout=60)
        if rc != 0:
            return False, out.splitlines()[-1] if out else "git could not commit"
    return True, ""


def merge(cwd, message):
    """Merge the worktree's branch into the branch it started from, in the main checkout. Uncommitted work is
    committed first. Returns (done, what to tell the person)."""
    wt = worktree_of(cwd)
    if not wt:
        return False, "This agent works in a checkout it shares: there is no branch of its own to merge."
    ok, why = commit_all(wt["path"], message)
    if not ok:
        return False, f"Could not commit its work: {why}"
    base, here = target(wt)
    count = git(wt["path"], "rev-list", "--count", f"{base}..HEAD")[1]
    if count in ("", "0"):
        return False, "There is nothing to merge: it changed no file."
    if not here:
        now = git(wt["repo"], "symbolic-ref", "--short", "-q", "HEAD")[1]
        return False, f"{os.path.basename(wt['repo'])} has {now or 'no branch'} checked out, not {base}. Check out {base} there, then merge."
    rc, out = git(here, "merge", "--no-ff", "--no-edit", "-m", f"Merge {wt['branch']}: {message}"[:200], wt["branch"], timeout=120)
    if rc != 0:
        clash = git(here, "diff", "--name-only", "--diff-filter=U")[1].splitlines()
        git(here, "merge", "--abort")
        if clash:
            return False, "It conflicts with " + base + " in " + ", ".join(clash[:5]) + ". Ask the agent to merge " + base + " into its branch and resolve it."
        return False, (out.splitlines()[-1] if out else "git refused the merge")[:300]
    return True, f"Merged {count} commit{'s' if count != '1' else ''} into {base}."


def pull_request(cwd, title, body=""):
    """Push the worktree's branch and open a pull request with gh. Returns (done, the address or why not)."""
    wt = worktree_of(cwd)
    if not wt:
        return False, "This agent works in a checkout it shares: there is no branch of its own."
    if not shutil.which("gh"):
        return False, "Opening a pull request needs the GitHub command line tool, gh."
    ok, why = commit_all(wt["path"], title)
    if not ok:
        return False, f"Could not commit its work: {why}"
    rc, out = git(wt["path"], "push", "-u", "origin", wt["branch"], timeout=120)
    if rc != 0:
        return False, (out.splitlines()[-1] if out else "git could not push")[:300]
    try:
        r = subprocess.run(["gh", "pr", "create", "--head", wt["branch"], "--base", wt.get("trunk") or wt["base"], "--title", title[:120] or wt["branch"],
                            "--body", body or "Made by an agent, started from plexonator."], cwd=wt["path"], capture_output=True,
                           text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return False, "gh did not answer."
    text = (r.stdout or r.stderr).strip()
    url = re.search(r"https://\S+/pull/\d+", text)
    return (True, url.group(0)) if url else (False, (text.splitlines() or ["gh could not open it"])[-1][:300])


def remove(cwd, keep_branch=False):
    """Take the worktree away (after a merge, or to throw the work away). Its branch goes too unless kept."""
    wt = worktree_of(cwd)
    if not wt:
        return False
    git(wt["repo"], "worktree", "remove", "--force", wt["path"], timeout=60)
    shutil.rmtree(wt["path"], ignore_errors=True)
    git(wt["repo"], "worktree", "prune")
    if not keep_branch:
        git(wt["repo"], "branch", "-D", wt["branch"])
    save_json(config.CACHE.parent / "worktrees.json", {p: r for p, r in records().items() if p != wt["path"]})
    return True
