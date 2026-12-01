"""Turn numbers and agent rows into the text the panels show."""
import time

from textual.content import Content

from .config import HOME

BLOCKS = " ▁▂▃▄▅▆▇█"


def human(n, unit=""):
    for suffix in ("", "K", "M", "G", "T"):
        if abs(n) < 1000:
            return (f"{n:.0f}" if suffix == "" or n >= 100 else f"{n:.1f}") + suffix + unit
        n /= 1000
    return f"{n:.1f}P{unit}"


def dur(sec):
    sec = int(max(0, sec))
    if sec < 60:
        return f"{sec}s"
    if sec < 3600:
        return f"{sec // 60}m"
    if sec < 86400:
        return f"{sec // 3600}h{sec % 3600 // 60:02d}m"
    return f"{sec // 86400}d{sec % 86400 // 3600}h"


def level(pct):
    return "$success" if pct < 60 else "$warning" if pct < 85 else "$error"


def bar(pct, width):
    full = round(max(0, min(100, pct)) / 100 * width)
    return f"[{level(pct)}]{'█' * full}[/][dim]{'░' * (width - full)}[/]"


# state -> symbol, label, Rich style (table cells), theme colour (markup)
STATES = {"needs": ("◆", "needs you", "bold red", "$error"), "working": ("●", "working", "green", "$success"),
          "done": ("✔", "done", "dodger_blue1", "$primary"), "idle": ("○", "idle", "grey50", "dim")}


def ctx_pct(r):
    return 100 * r["ctx"] / r["win"] if r.get("ctx") and r.get("win") else None


def detail_text(r, d, screen="", replies=False):
    """The body of the detail panel for one agent row `r` and its log details `d`.

    Text from logs goes in as $variables or plain Content, never as markup: escape() is not enough
    for arbitrary text once lines are joined (a stray "[" can swallow the next line's tag).
    """
    now = time.time()
    sym, word, _, colour = STATES[r["state"]]
    message = (r.get("hook") or {}).get("message") if r["state"] == "needs" else None
    pct, tok, clash = ctx_pct(r), r.get("tok"), r.get("clash") or []
    shared = [text for severe, text in clash if not severe]

    def field(label, markup, **values):
        return Content.from_markup(f"[b $accent]{label:<8}[/]" + markup, **values)
    lines = [
        field("STATE", f"[b {colour}]{sym} {word}[/]  $message", message=str(message or "")),
        field("TASK", "$v", v=r["title"] or "—"),
        field("MODEL", "$v   [b $accent]BRANCH[/] $branch", v=str(r.get("model") or "—"), branch=str(d.get("branch") or "—")),
        field("PANE", "$v   [dim]pid $pid · up $up · active $active[/]", v=r["where"] or "not in a known pane",
              pid=str(r["pid"]), up=dur(now - r["started"]), active=dur(now - r["act"]) + " ago" if r["act"] else "unknown"),
        field("FOLDER", "$v", v=r["cwd"].replace(str(HOME), "~", 1)),
        *(field("CLASH", "[$error]$v[/]", v=text) for severe, text in clash if severe),
        *([field("SHARED", "[$warning]checkout with $v[/]", v=", ".join(shared))] if shared else []),
        field("CONTEXT", f"{bar(pct, 30)} {pct:.0f}%  [dim]{human(r['ctx'])} of {human(r['win'])}[/]"
              if pct is not None else "[dim]not available for this agent[/]"),
        field("TOKENS", f"[b]{human(sum(tok))}[/] this session  [dim]in {human(tok[0])} · out {human(tok[1])} · "
              f"cache read {human(tok[2])} · cache write {human(tok[3])}[/]" if tok else "[dim]not available for this agent[/]"),
    ]
    for label, key, limit in (("LAST PROMPT", "prompt", 500), ("LAST TOOL CALL", "tool", 200), ("LAST REPLY", "reply", 900)):
        text = " ".join(str(d.get(key) or "").split())
        lines += [Content(""), Content.from_markup(f"[b $accent]{label}[/]"),
                  Content(text[:limit] + ("…" if len(text) > limit else "") if text else "—")]
    if screen:
        lines += [Content(""), Content.from_markup("[b $accent]LIVE PANE[/]"), *(Content(row[:88]) for row in screen.split("\n"))]
    keys = "y approve · n deny · r reply · " if replies else ""
    return Content("\n").join(lines + [Content(""), Content.from_markup(f"[dim]{keys}g go to pane · esc close[/]")])


def spark(values):
    return "".join(f"[{level(v)}]{BLOCKS[min(8, round(v / 100 * 8))]}[/]" for v in values)
