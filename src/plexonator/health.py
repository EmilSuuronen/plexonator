"""Is an agent stuck? Read from how its last tool calls ended, how long it has been quiet and how full its context is."""
import re
from collections import Counter

TESTS = re.compile(r"\b(pytest|jest|vitest|unittest|rspec|phpunit|tsc|(npm|pnpm|yarn|bun)( run)? (test|typecheck|lint|check)"
                   r"|cargo (test|check|clippy)|go (test|vet)|make (test|check|lint)|mvn test|gradle test|--selftest)\b")
FIXES = {"interrupt": "Interrupt", "nudge": "Tell it to step back", "compact": "Compact its context",
         "restart": "Restart from a summary"}


def short(sig, width=60):
    """A tool call for a sentence: the command without its tool name, shortened."""
    text = sig.split(" ", 1)[1] if sig.startswith("Bash ") and " " in sig else sig
    text = " ".join(text.split())
    return text if len(text) <= width else text[:width - 1] + "…"


def stuck(state, calls, act, cpu, pct, now):
    """None, or {kind, text, fixes} for an agent that needs a hand. calls: [[what, failed, when]], newest last.
    kind: loop (the same step keeps failing), errors (every recent step failed), quiet (nothing for a long
    while), context (about to run out)."""
    recent = [c for c in calls or [] if now - c[2] < 900]
    if state == "working":
        fails = Counter(sig for sig, failed, _ in recent[-8:] if failed)
        sig, n = fails.most_common(1)[0] if fails else ("", 0)
        if n >= 3:
            return {"kind": "loop", "text": f"Ran “{short(sig)}” {n} times and it keeps failing", "what": short(sig, 160),
                    "fixes": ["nudge", "interrupt", "restart"]}
        if len(recent) >= 5 and all(failed for _, failed, _ in recent[-5:]):
            return {"kind": "errors", "text": "Its last 5 steps all failed", "what": "", "fixes": ["nudge", "interrupt", "restart"]}
        if act and now - act > 1200 and cpu < 3:
            return {"kind": "quiet", "text": f"Working, but nothing has happened for {int((now - act) / 60)} minutes", "what": "",
                    "fixes": ["interrupt", "nudge"]}
    if pct is not None and pct >= 90 and state != "needs":
        return {"kind": "context", "text": f"Context is {pct:.0f}% full", "what": "", "fixes": ["compact", "restart"]}
    return None


def tests(calls, since):
    """"passed" or "failed" for the last test or check the session ran after `since`, else None."""
    for sig, failed, when in reversed(calls or []):
        if when >= since and TESTS.search(sig):
            return "failed" if failed else "passed"
    return None


def nudge(found):
    """What to tell a stuck agent."""
    if found["kind"] == "loop":
        return (f"Stop and step back. You ran `{found['what']}` several times and it keeps failing. Do not run it again yet: "
                "say in two sentences what the root cause could be, then try a different approach.")
    if found["kind"] == "errors":
        return ("Stop and step back. Your last steps all failed. Say in two sentences what is going wrong, "
                "then try a different approach.")
    return "Are you still making progress? Say in one sentence where you are, then continue or tell me what blocks you."
