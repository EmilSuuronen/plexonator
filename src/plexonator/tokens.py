"""Token totals, read incrementally from the agents' own session logs."""
import json
import os
import re
import time
from datetime import datetime

from .config import HOME

# Per file we keep {"off": bytes read, "days": {iso day: [in, out, cache_read, cache_write]}}.
# Both formats are undocumented, so every parser skips lines it does not understand.
def _day(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().date().isoformat()


def _add(days, day, v, sign=1):
    cur = days.setdefault(day, [0, 0, 0, 0])
    for i in range(4):
        cur[i] += sign * v[i]


EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
RECENT = 3600  # seconds an edit counts towards a conflict between two agents


def _edited(st, path, ts):
    """Remember a file this session wrote to. Lines older than RECENT are skipped, so old logs add nothing."""
    when, cutoff = datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp(), time.time() - RECENT
    if path and when > cutoff:
        st["edits"] = {**{p: t for p, t in st.get("edits", {}).items() if t > cutoff}, str(path): when}


REFUSED = ("doesn't want to proceed", "user rejected", "Request interrupted", "was rejected", "denied this tool")


def _sig(name, args):
    """One tool call as a short line: its name and the argument that says what it did."""
    args = args if isinstance(args, dict) else {}
    arg = next((args[k] for k in ("command", "file_path", "pattern", "url", "query", "description") if args.get(k)), "")
    return f"{name} {arg}".strip()[:200]


def _results(d, st):
    """Remember how the session's last tool calls ended: st["calls"] = [[what, failed, when], ...], newest last.
    A call you turned down is not a failure and is left out."""
    when = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).timestamp()
    content = d["message"]["content"]
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict) or block.get("type") != "tool_result":
            continue
        sig = st.get("pend", {}).pop(block.get("tool_use_id"), None)
        if sig is None:
            continue
        failed = bool(block.get("is_error"))
        if failed and any(word in json.dumps(block.get("content"))[:2000] for word in REFUSED):
            continue
        st["calls"] = (st.get("calls") or [])[-11:] + [[sig, int(failed), when]]


def feed_claude(line, st):
    if b'"tool_result"' in line and len(line) < 400_000:
        try:
            d = json.loads(line)
            if d.get("type") == "user":
                if not d.get("isSidechain"):
                    _results(d, st)
                return
        except (ValueError, KeyError, TypeError, AttributeError):
            return
    if b'"ai-title"' in line:
        try:
            st["title"] = str(json.loads(line)["aiTitle"])[:80]
        except (ValueError, KeyError, TypeError):
            pass
        return
    if b'"usage"' not in line:
        return
    try:
        d = json.loads(line)
        m, u = d["message"], d["message"]["usage"]
        day = _day(d["timestamp"])
        v = [int(u.get(k) or 0) for k in ("input_tokens", "output_tokens",
                                          "cache_read_input_tokens", "cache_creation_input_tokens")]
    except (ValueError, KeyError, TypeError, AttributeError):
        return
    last = st.get("last")
    # shortcut: assumes repeats of one message id are adjacent among usage lines (they are
    # today: one line per streamed content block); upgrade to a full id set if totals drift.
    if last and last[0] == m.get("id"):
        _add(st["days"], last[1], last[2], -1)
    _add(st["days"], day, v)
    st["last"] = [m.get("id"), day, v]
    try:
        for block in m.get("content") or []:
            if block.get("type") != "tool_use":
                continue
            if not d.get("isSidechain") and block.get("id"):
                pend = st.setdefault("pend", {})
                pend[block["id"]] = _sig(block.get("name"), block.get("input"))
                for old in list(pend)[:-40]:
                    del pend[old]  # calls that never got a result
            if block.get("name") in EDIT_TOOLS:
                _edited(st, block["input"].get("file_path") or block["input"].get("notebook_path"), d["timestamp"])
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    # what the last request carried in; a subagent's requests are kept apart from its session's own
    side = "s" if d.get("isSidechain") else ""
    st[side + "ctx"], st[side + "model"] = v[0] + v[2] + v[3], m.get("model")


def feed_codex(line, st):
    try:
        if b'"session_meta"' in line and "cwd" not in st:
            st["cwd"] = json.loads(line)["payload"]["cwd"]  # lets us match the log to a process
        elif b'"turn_context"' in line:
            st["model"] = json.loads(line)["payload"]["model"]
        elif b'"apply_patch"' in line:  # shortcut: patches run through a shell command are not seen
            d = json.loads(line)
            for path in re.findall(r"^\*\*\* (?:Update|Add|Delete) File: (.+)$", d["payload"]["input"], re.M):
                _edited(st, os.path.join(st.get("cwd", ""), path), d["timestamp"])
    except (ValueError, KeyError, TypeError):
        pass
    if b'"token_count"' not in line:
        return
    try:
        d = json.loads(line)
        p = d["payload"]
        info = p["info"]
        u = info["total_token_usage"]
        cached = int(u.get("cached_input_tokens") or 0)
        tot = [int(u.get("input_tokens") or 0) - cached, int(u.get("output_tokens") or 0), cached, 0]
        day = _day(d["timestamp"])
    except (ValueError, KeyError, TypeError, AttributeError):
        return
    prev = st.get("tot", [0, 0, 0, 0])  # running totals: deltas ignore repeated events
    _add(st["days"], day, [max(0, a - b) for a, b in zip(tot, prev)])
    st["tot"] = tot
    st["ctx"] = int((info.get("last_token_usage") or {}).get("total_tokens") or 0)
    st["win"] = info.get("model_context_window")
    if p.get("rate_limits"):
        st["limits"], st["limits_ts"] = p["rate_limits"], d["timestamp"]


def codex_limits(files, now):
    """[(window label, used %)] from the newest Codex rate-limit reading that has not reset yet."""
    newest = max((st for st in list(files.values()) if st.get("limits")),
                 key=lambda st: st.get("limits_ts", ""), default=None)
    out = []
    for key in ("primary", "secondary"):
        w = (newest or {}).get("limits", {}).get(key) or {}
        try:
            if w["resets_at"] > now:
                minutes = int(w["window_minutes"])
                out.append((f"{minutes // 1440}d" if minutes >= 1440 else f"{minutes // 60}h", float(w["used_percent"])))
        except (KeyError, TypeError, ValueError):
            pass
    return out


SOURCES = {"claude": (HOME / ".claude" / "projects", feed_claude),
           "codex": (HOME / ".codex" / "sessions", feed_codex)}


def scan_file(path, st, feed):
    """Read only the bytes added since the last scan."""
    try:
        size = path.stat().st_size
        if size < st["off"]:  # file was rewritten: start over
            st.clear()
            st.update(off=0, days={})
        if size == st["off"]:
            return
        with open(path, "rb") as f:
            f.seek(st["off"])
            for line in f:
                if not line.endswith(b"\n"):
                    break  # half-written line: pick it up next scan
                feed(line, st)
                st["off"] += len(line)
    except OSError:
        pass


def totals(files, since=""):
    t = [0, 0, 0, 0]
    for st in list(files.values()):
        for day, v in list(st["days"].items()):
            if day >= since:
                t = [a + b for a, b in zip(t, v)]
    return t
