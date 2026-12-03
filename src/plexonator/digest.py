"""What an agent did in the turn it just finished, kept for when you look next. Standard library and git only."""
import os
import time

from . import config
from .config import load_json, save_json
from .health import tests
from .work import git

KEEP, AGE = 5, 14 * 86400


def digests_file():
    return config.CACHE.parent / "digests.json"


def first_sentences(text, limit=220):
    text = " ".join(str(text or "").split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    return cut[:end + 1] if end > 60 else cut.rstrip() + "…"


def make(r, st, since, detail, ask=None):
    """One finished turn: what was asked, what it says it did, the files it edited, the commits it made and
    how its last test run ended. ask(text) -> two sentences; without it the agent's own last words are used."""
    reply = (r.get("hook") or {}).get("reply") or detail.get("reply") or ""
    asked = " ".join(str(detail.get("prompt") or "").split())[:400]
    files = sorted({os.path.basename(p) for p, ts in (st.get("edits") or {}).items() if ts >= since})
    rc, log = git(r["cwd"], "log", f"--since=@{int(since)}", "--format=%s", "-n", "8", timeout=5) if os.path.isdir(r["cwd"]) else (1, "")
    commits = log.splitlines() if rc == 0 and log else []
    result = tests(st.get("calls"), since)
    text = ""
    if ask and reply:
        text = ask("A coding agent just finished a turn.\nThe person asked: " + (asked or "(not known)") +
                   "\nThe agent's final message:\n" + reply[:2500] +
                   (f"\nFiles it edited: {', '.join(files[:12])}" if files else "") +
                   (f"\nIts last test or check run {result}." if result else "") +
                   "\n\nWrite at most two short sentences for a phone notification: what it did, and what it needs from the "
                   "person if anything. Plain words, no preamble, no markdown.")
    return {"at": time.time(), "text": " ".join(text.split())[:400] or first_sentences(reply), "asked": asked[:160], "files": files[:20],
            "commits": commits, "tests": result}


def note(key, entry):
    data = {k: v for k, v in load_json(digests_file(), {}).items() if v and time.time() - v[-1].get("at", 0) < AGE}
    data[key] = (data.get(key) or [])[-(KEEP - 1):] + [entry]
    save_json(digests_file(), data)
