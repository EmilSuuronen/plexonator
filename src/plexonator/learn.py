"""What you answer when agents ask for permission, and the rules that follow from it.
Standard library only: the hook imports this on a permission question."""
import hashlib
import json
import os
import re
import shlex
import time
from pathlib import Path

from . import config
from .config import HOME, load_json, save_json

NEED = 5          # approvals in a row, in one repository, before a rule is offered
WINDOW = 90 * 86400
# commands whose second word names what they do; a rule covers the pair ("git status"), never the bare tool
MULTI = {"git", "npm", "pnpm", "yarn", "npx", "bun", "bunx", "cargo", "go", "docker", "kubectl", "gh", "make", "uv", "pip",
         "pip3", "poetry", "dotnet", "terraform", "deno", "composer", "bundle", "rails", "mix", "gradle", "./gradlew",
         "mvn", "just", "nx", "turbo", "tmux", "systemctl", "brew", "apt", "apt-get"}
RUNNERS = {("npm", "run"), ("pnpm", "run"), ("yarn", "run"), ("bun", "run"), ("uv", "run"), ("docker", "compose"),
           ("python", "-m"), ("python3", "-m"), ("deno", "task"), ("poetry", "run"), ("bundle", "exec")}
# one word says it all, and it only reads or checks
PLAIN = {"ls", "cat", "head", "tail", "grep", "rg", "wc", "pwd", "which", "tree", "stat", "file", "du", "df", "date",
         "pytest", "jest", "vitest", "tsc", "eslint", "ruff", "mypy", "pyright", "prettier", "mkdir", "touch", "diff", "jq"}
FILTERS = {"tail", "head", "grep", "rg", "wc", "sort", "uniq", "cut", "tr", "jq", "cat", "less", "tee"}
# never offered as a rule, and never counted as low risk
DANGER = {("git", "push"), ("git", "reset"), ("git", "clean"), ("git", "checkout"), ("git", "restore"), ("git", "rebase"),
          ("git", "branch"), ("git", "stash"), ("git", "merge"), ("git", "tag"), ("docker", "rm"), ("docker", "rmi"),
          ("docker", "system"), ("docker", "run"), ("docker", "exec"), ("kubectl", "delete"), ("kubectl", "apply"),
          ("kubectl", "exec"), ("npm", "publish"), ("npm", "exec"), ("pnpm", "publish"), ("yarn", "publish"),
          ("cargo", "publish"), ("gh", "repo"), ("gh", "release"), ("gh", "secret"), ("gh", "api"), ("pip", "uninstall"),
          ("terraform", "apply"), ("terraform", "destroy"), ("systemctl", "stop"), ("systemctl", "disable"),
          ("apt", "remove"), ("apt-get", "remove"), ("brew", "uninstall")}
# worth a second look before approving
HIGH = {("git", "push"), ("git", "reset"), ("git", "clean"), ("docker", "rm"), ("docker", "rmi"), ("docker", "system"),
        ("kubectl", "delete"), ("kubectl", "apply"), ("npm", "publish"), ("pnpm", "publish"), ("yarn", "publish"),
        ("cargo", "publish"), ("gh", "repo"), ("gh", "release"), ("gh", "secret"), ("terraform", "apply"),
        ("terraform", "destroy")}
RISKY = re.compile(r"(^|[\s;&|(])(rm|sudo|su|dd|mkfs|chmod|chown|kill|pkill|killall|shutdown|reboot|curl|wget|ssh|scp|eval)(\s|$)"
                   r"|push\b|--force|reset\s+--hard|\bdrop\s+(table|database)\b|>\s*/(etc|dev|usr|bin)\b", re.I)
# reads and checks: safe to approve in one go
LOW = PLAIN - {"mkdir", "touch", "prettier"} | {
    "git status", "git diff", "git log", "git show", "git remote", "git blame", "git ls-files", "git rev-parse",
    "npm test", "npm run test", "npm run lint", "npm run typecheck", "npm run check", "npm run build", "npm ls",
    "pnpm test", "pnpm run test", "pnpm run lint", "pnpm run typecheck", "pnpm run build", "yarn test", "yarn run test",
    "bun test", "bun run test", "python -m pytest", "python3 -m pytest", "uv run pytest", "cargo test", "cargo check",
    "cargo clippy", "cargo build", "go test", "go vet", "go build", "make test", "make lint", "make check",
    "gh pr view", "gh pr list", "gh pr status", "gh pr checks", "gh pr diff", "gh issue view", "gh issue list",
    "gh run list", "gh run view", "docker ps", "docker images", "kubectl get", "kubectl describe", "kubectl logs"}
READS = {"Read", "Grep", "Glob", "LS", "NotebookRead", "WebSearch", "TodoWrite", "TaskOutput", "BashOutput"}
EDITS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def main_repo(cwd):
    """The repository a folder belongs to: for a linked worktree, the checkout it was made from. "" outside git."""
    p = Path(cwd)
    for d in (p, *p.parents):
        git = d / ".git"
        if git.is_dir():
            return str(d)
        if git.is_file():  # a linked worktree: "gitdir: <main>/.git/worktrees/<name>"
            try:
                target = Path(git.read_text().split(":", 1)[1].strip())
            except (OSError, IndexError):
                return str(d)
            return str(target.parents[2]) if target.parent.name == "worktrees" else str(d)
    return ""


def prefix(command):
    """The words that name what a shell command does (["npm", "run", "test"]), or None when it is not one
    plain command: only a pipe into a filter and 2>&1 may follow it."""
    command = re.sub(r"\s+2>&1", "", str(command)).strip()
    first, *rest = command.split("|")
    if not first.strip() or re.search(r"[;&`\n<>]|\$\(", command):
        return None
    try:
        words = shlex.split(first)
        if any(not (seg.strip() and shlex.split(seg)[0] in FILTERS) for seg in rest):
            return None
    except ValueError:
        return None
    if not words or "=" in words[0]:
        return None
    n = 1
    if tuple(words[:2]) in RUNNERS and len(words) > 2:
        n = 3
    elif words[0] in MULTI and len(words) > 1 and not words[1].startswith("-"):
        n = 2
    return words[:n]


def rule(tool, tin):
    """(the Claude Code permission rule that would have allowed this, a short label for it), or None when
    no rule should ever be offered for it."""
    tin = tin if isinstance(tin, dict) else {}
    if tool == "Bash":
        p = prefix(tin.get("command") or "")
        if not p or tuple(p[:2]) in DANGER or RISKY.search(" ".join(p)):
            return None
        if len(p) == 1 and (p[0] not in PLAIN or p[0] in MULTI):
            return None  # a bare tool or an unknown program: too wide to allow for good
        return f"Bash({' '.join(p)}:*)", " ".join(p)
    if tool in EDITS:
        return "Edit", "file edits"
    if tool == "WebFetch":
        host = re.sub(r"^[a-z]+://", "", str(tin.get("url") or "")).split("/")[0].split("@")[-1].split(":")[0].lower()
        return (f"WebFetch(domain:{host})", f"fetching {host}") if re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", host) else None
    if tool == "WebSearch":
        return "WebSearch", "web searches"
    if tool and tool.startswith("mcp__"):
        return tool, tool.split("__", 2)[-1].replace("_", " ") + " (" + tool.split("__")[1] + ")"
    return None


def risk(tool, tin):
    """low (reads and checks: fine to approve in one go), high (deletes, pushes, runs as root, talks to the
    network), or normal."""
    tin = tin if isinstance(tin, dict) else {}
    if tool in READS:
        return "low"
    if tool == "Bash":
        command = str(tin.get("command") or "")
        p = prefix(command)
        if RISKY.search(command) or (p and tuple(p[:2]) in HIGH):
            return "high"
        return "low" if p and " ".join(p) in LOW else "normal"
    return "normal"


def describe(tool, tin, cwd):
    """One permission question as the state file, the phone and the dashboard keep it."""
    tin = tin if isinstance(tin, dict) else {}
    text = next((str(tin[k]) for k in ("command", "file_path", "notebook_path", "url", "query", "pattern", "prompt", "description")
                 if tin.get(k)), "")
    r = rule(tool, tin)
    return {"tool": str(tool or ""), "text": text[:2000], "note": str(tin.get("description") or "")[:200] if tool == "Bash" else "",
            "repo": main_repo(cwd or "") or str(cwd or ""), "risk": risk(tool, tin), "rule": r and r[0], "label": r and r[1]}


def answers_file():
    return config.CACHE.parent / "answers.jsonl"


def answered(ask, ok):
    """Remember one answer. Only questions a rule could cover are kept: the rest teach nothing."""
    if not (ask and ask.get("rule") and ask.get("repo")):
        return
    path = answers_file()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.stat().st_size > 2_000_000:  # keep the newer half
            lines = path.read_text().splitlines()
            path.write_text("\n".join(lines[len(lines) // 2:]) + "\n")
        with open(path, "a") as f:
            f.write(json.dumps({"t": time.time(), "repo": ask["repo"], "rule": ask["rule"], "label": ask.get("label"),
                                "ok": bool(ok)}) + "\n")
    except OSError:
        pass


def streaks(now=None):
    """{(repo, rule): [approvals since the last denial, label]} from the answers of the last 90 days."""
    now, out = now or time.time(), {}
    try:
        lines = answers_file().read_text().splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            a = json.loads(line)
            key = (a["repo"], a["rule"])
            if now - a["t"] > WINDOW:
                continue
        except (ValueError, KeyError, TypeError):
            continue
        out[key] = [out.get(key, [0])[0] + 1 if a.get("ok") else 0, a.get("label") or a["rule"]]
    return out


def settings_files(repo):
    return [Path(repo) / ".claude" / "settings.local.json", Path(repo) / ".claude" / "settings.json", HOME / ".claude" / "settings.json"]


def allowed(repo):
    """The allow rules Claude Code already has for a repository."""
    out = set()
    for f in settings_files(repo):
        rules = (load_json(f, {}).get("permissions") or {}).get("allow") if isinstance(load_json(f, {}), dict) else None
        out |= {r for r in rules or [] if isinstance(r, str)}
    return out


def ident(repo, rule_text):
    return hashlib.sha1(f"{repo}\n{rule_text}".encode()).hexdigest()[:12]


def suggestions(now=None):
    """Rules worth offering: approved NEED times in a row in one repository, not allowed there yet, not turned down."""
    hidden = {tuple(x) for x in load_json(config.CACHE.parent / "learn.json", {}).get("dismissed", [])}
    out = []
    for (repo, r), (count, label) in streaks(now).items():
        if count >= NEED and (repo, r) not in hidden and os.path.isdir(repo) and r not in allowed(repo):
            out.append({"id": ident(repo, r), "repo": repo, "project": os.path.basename(repo) or repo, "rule": r,
                        "label": label, "count": count})
    return sorted(out, key=lambda s: -s["count"])


def accept(repo, rule_text):
    """Write the rule to the repository's own Claude Code settings (settings.local.json: not committed), and to
    the worktrees plexonator made of it. False when that file exists and is not valid JSON: it is left alone."""
    folders = [Path(repo), *(p for p in sorted((Path(repo) / ".plexonator" / "worktrees").glob("*")) if p.is_dir())]
    done = False
    for folder in folders:
        path = folder / ".claude" / "settings.local.json"
        try:
            data = json.loads(path.read_text()) if path.exists() else {}
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        allow = data.setdefault("permissions", {}).setdefault("allow", [])
        if rule_text not in allow:
            allow.append(rule_text)
        try:
            save_json(path, data, indent=2)
        except OSError:
            continue
        done = done or folder == Path(repo)
    return done


def dismiss(repo, rule_text):
    path = config.CACHE.parent / "learn.json"
    data = load_json(path, {})
    data["dismissed"] = [x for x in data.get("dismissed", []) if x != [repo, rule_text]] + [[repo, rule_text]]
    save_json(path, data)
