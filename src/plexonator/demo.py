"""Fake data for screenshots and for trying the UI: --demo reads nothing from this machine."""
import random
import time
from datetime import date, timedelta

# Row: agent, folder, task, pane, cpu %, memory MB, uptime minutes, seconds idle, state,
#      context tokens, session tokens, model, branch.
DEMO = {
    "busy": [
        ("claude", "~/code/orbital-api", "Refactor auth middleware", "tmux dev:1.0", 3, 512, 184, 40, "needs",
         142_000, 61_400_000, "claude-opus-5-5", "auth-session-store"),
        ("codex", "~/code/orbital-api", "Fix flaky checkout test", "tmux dev:1.1", 27, 318, 96, 0, "working",
         96_000, 18_200_000, "gpt-5-codex", "fix/checkout-flake"),
        ("claude", "~/code/pixel-forge", "Port shaders to WGSL", "tmux dev:2.0", 41, 604, 301, 0, "working",
         171_000, 112_000_000, "claude-sonnet-5-5", "wgsl-port"),
        ("gemini", "~/code/tidepool-web", "Migrate router to v7", "tmux web:1.0", 19, 287, 47, 0, "working",
         None, None, None, None),
        ("claude", "~/code/kiln", "Profile incremental build", "tmux dev:3.0", 2, 455, 122, 25, "needs",
         58_000, 24_900_000, "claude-opus-5-5", "perf/incremental"),
        ("claude", "~/code/tidepool-web", "Write release notes", "tmux web:2.0", 0, 338, 512, 190, "done",
         31_000, 4_100_000, "claude-haiku-5-5", "main"),
        ("codex", "~/code/pixel-forge", "Review PR #482", "tmux dev:2.1", 1, 301, 240, 410, "done",
         204_000, 39_600_000, "gpt-5-codex", "review/482"),
        ("aider", "~/code/lantern", "Add rate limiter", "tmux web:1.1", 2, 196, 58, 950, "idle",
         None, None, None, None),
        ("opencode", "~/code/kiln", "Bisect cache regression", "tmux dev:3.1", 0, 244, 75, 3300, "idle",
         None, None, None, None),
    ],
    "calm": [
        ("claude", "~/code/lantern", "Add rate limiter", "tmux main:1.0", 18, 402, 35, 0, "working",
         47_000, 9_300_000, "claude-sonnet-5-5", "rate-limiter"),
        ("codex", "~/code/lantern", "Update API docs", "tmux main:1.1", 1, 290, 35, 240, "done",
         22_000, 2_800_000, "gpt-5-codex", "docs/api"),
        ("claude", "~/code/kiln", "Waiting for review", "tmux main:2.0", 0, 311, 610, 5400, "idle",
         88_000, 51_000_000, "claude-opus-5-5", "main"),
    ],
}
DEMO_CHAT = [
    {"role": "you", "text": "Move the auth middleware onto the new session store and delete the legacy lookup."},
    {"role": "agent", "text": "I'll start by finding every caller of the legacy lookup."},
    {"role": "tool", "text": "Grep legacy.get"},
    {"role": "tool", "text": "Edit src/auth/middleware.ts"},
    {"role": "agent", "text": "The middleware now reads from the session store:\n\n```ts\nconst user = await sessions.get(token)\n```\n\nAll 42 auth tests pass."},
    {"role": "you", "text": "What changed, in short?"},
    {"role": "agent", "text": "## Summary\n\nThe **session store** replaces the legacy lookup in three places:\n\n"
     "1. `src/auth/middleware.ts` reads the store\n2. `src/routes/billing.ts` drops `legacy.get()`\n"
     "   - the staging migration still uses it\n3. Tests cover the expired-session case\n\n"
     "| File | Change |\n|---|---|\n| middleware.ts | store read |\n| billing.ts | *removed* legacy call |\n\n"
     "> The migration rewrites rows in place, so I will ask before running it.\n\n"
     "Run it with:\n\n```bash\nnpm run migrate:sessions -- --env staging\n```\n\nDocs: https://example.com/sessions"},
    {"role": "you", "text": "Nice. Run the staging migration too."},
    {"role": "tool", "text": "Bash npm run migrate:sessions -- --env staging"},
]

DEMO_DETAIL = {
    "prompt": "Move the auth middleware onto the new session store and delete the legacy lookup. "
              "Keep the public interface the same and make sure the billing routes still pass.",
    "tool": "Bash npm run migrate:sessions -- --env staging",
    "reply": "The middleware now reads from the session store and all 42 auth tests pass. Three call sites "
             "still used legacy.get(); I updated two of them. The last one is the staging migration, which "
             "rewrites rows in place, so I am asking before I run it.",
}


# Subagents of the session with this task: type, task, seconds idle, state, context tokens, session tokens.
DEMO_SUBS = {"Port shaders to WGSL": [
    ("general-purpose", "Convert the particle shaders", 0, "working", 64_000, 7_300_000),
    ("Explore", "Find every GLSL include", 95, "done", 38_000, 1_900_000)]}
DEMO_PEEK = """\
● Three call sites still used legacy.get(); two are updated. The last one is the staging
  migration, which rewrites rows in place.

 Bash command

   npm run migrate:sessions -- --env staging

 Do you want to proceed?
 ❯ 1. Yes
   2. Yes, and don't ask again for npm run migrate commands in ~/code/orbital-api
   3. No, and tell Claude what to do differently (esc)"""


# What the newer parts of the dashboard and the phone page show for a session, by its task.
_NOW = time.time()
DEMO_EXTRA = {
    "Refactor auth middleware": {
        "ask": {"tool": "Bash", "text": "npm run migrate:sessions -- --env staging", "note": "Run the session migration on staging",
                "repo": "~/code/orbital-api", "risk": "normal", "rule": "Bash(npm run migrate:sessions:*)", "label": "npm run migrate:sessions"},
        "tree": {"path": "~/code/orbital-api", "repo": "~/code/orbital-api", "base": "main", "branch": "plex/auth-session-store"}},
    "Profile incremental build": {
        "ask": {"tool": "Bash", "text": "cargo test --workspace 2>&1 | tail -20", "note": "Run the whole test suite",
                "repo": "~/code/kiln", "risk": "low", "rule": "Bash(cargo test:*)", "label": "cargo test"}},
    "Port shaders to WGSL": {
        "stuck": {"kind": "loop", "text": "Ran “npm run build:shaders” 4 times and it keeps failing", "what": "npm run build:shaders",
                  "fixes": ["nudge", "interrupt", "restart"]}},
    "Write release notes": {
        "news": [{"at": _NOW - 180, "text": "Wrote the 2.4 release notes from the merged pull requests and opened them in CHANGELOG.md. "
                  "Two entries need your wording for the breaking change.", "asked": "Write the release notes for 2.4",
                  "files": ["CHANGELOG.md", "release-2.4.md"], "commits": ["Release notes for 2.4"], "tests": None}]},
    "Review PR #482": {
        "news": [{"at": _NOW - 400, "text": "Reviewed PR #482: the particle pool leaks on resize, and one shader misses a precision "
                  "qualifier. Both fixes are pushed and the tests pass.", "asked": "Review PR #482 and fix what you find",
                  "files": ["pool.ts", "particles.wgsl"], "commits": ["Free the particle pool on resize", "Add precision qualifier"],
                  "tests": "passed"}],
        "tree": {"path": "~/code/pixel-forge", "repo": "~/code/pixel-forge", "base": "main", "branch": "plex/review-482"}},
}
DEMO_TASKS = [
    {"id": "t1", "title": "Add rate limiting to the public API", "prompt": "Add rate limiting to the public API: 100 requests a minute per key, "
     "with a 429 and Retry-After.", "state": "running", "note": "", "agent": "claude", "project": "lantern", "folder": "~/code/lantern",
     "after": [], "check": "npm test", "branch": "plex/add-rate-limiting", "made": _NOW - 1500, "started": _NOW - 1400, "ended": None, "to": "", "pid": None},
    {"id": "t2", "title": "Document the rate limits in the API reference", "prompt": "Document the rate limits in the API reference.",
     "state": "queued", "note": "After “Add rate limiting to the public API”", "agent": "codex", "project": "lantern", "folder": "~/code/lantern",
     "after": [{"id": "t1", "title": "Add rate limiting to the public API", "state": "running"}], "check": "", "branch": "", "made": _NOW - 1450,
     "started": None, "ended": None, "to": "", "pid": None},
    {"id": "t3", "title": "Upgrade the router to v7 in the admin app", "prompt": "Upgrade the router to v7 in the admin app.",
     "state": "queued", "note": "Waits for a free slot", "agent": "claude", "project": "tidepool-web", "folder": "~/code/tidepool-web",
     "after": [], "check": "npm run typecheck", "branch": "", "made": _NOW - 600, "started": None, "ended": None, "to": "", "pid": None},
    {"id": "t4", "title": "Fix the flaky upload test", "prompt": "Fix the flaky upload test.", "state": "done", "note": "npm test passed",
     "agent": "claude", "project": "orbital-api", "folder": "~/code/orbital-api", "after": [], "check": "npm test",
     "branch": "plex/fix-the-flaky-upload-test", "made": _NOW - 9000, "started": _NOW - 8900, "ended": _NOW - 7000, "to": "", "pid": None},
    {"id": "t5", "title": "Bump the base image to Debian 13", "prompt": "Bump the base image to Debian 13.", "state": "failed",
     "note": "make test failed", "agent": "codex", "project": "kiln", "folder": "~/code/kiln", "after": [], "check": "make test",
     "branch": "plex/bump-the-base-image", "made": _NOW - 20000, "started": _NOW - 19000, "ended": _NOW - 18000, "to": "", "pid": None},
]
DEMO_SUGGESTIONS = [
    {"id": "s1", "repo": "~/code/orbital-api", "project": "orbital-api", "rule": "Bash(npm test:*)", "label": "npm test", "count": 31},
    {"id": "s2", "repo": "~/code/pixel-forge", "project": "pixel-forge", "rule": "Bash(git status:*)", "label": "git status", "count": 12},
]
DEMO_CHANGES = {
    "worktree": True, "base": "main", "repo": "orbital-api", "branch": "plex/auth-session-store", "cut": False, "add": 9, "del": 6,
    "commits": ["Read sessions from the store in the auth middleware"], "hash": "demo",
    "files": [
        {"path": "src/auth/middleware.ts", "status": "changed", "add": 6, "del": 4, "hunks": [{"head": "export async function auth(req, res, next) {", "lines": [
            [" ", 12, 12, "export async function auth(req, res, next) {"],
            [" ", 13, 13, "  const token = bearer(req)"],
            ["-", 14, 0, "  const user = await legacy.get(token)"],
            ["-", 15, 0, "  if (!user) return res.status(401).end()"],
            ["+", 0, 14, "  const session = await sessions.get(token)"],
            ["+", 0, 15, "  if (!session || session.expired) {"],
            ["+", 0, 16, "    return res.status(401).json({error: \"expired\"})"],
            ["+", 0, 17, "  }"],
            ["-", 16, 0, "  req.user = user"],
            ["+", 0, 18, "  req.user = session.user"],
            [" ", 17, 19, "  next()"],
            [" ", 18, 20, "}"]]}]},
        {"path": "src/routes/billing.ts", "status": "changed", "add": 1, "del": 2, "hunks": [{"head": "router.get(\"/invoices\"", "lines": [
            [" ", 40, 40, "router.get(\"/invoices\", auth, async (req, res) => {"],
            ["-", 41, 0, "  const account = await legacy.get(req.user.id)"],
            ["-", 42, 0, "  res.json(await invoices(account))"],
            ["+", 0, 41, "  res.json(await invoices(req.user.account))"],
            [" ", 43, 42, "})"]]}]},
        {"path": "test/auth/expired.test.ts", "status": "new", "add": 2, "del": 0, "hunks": [{"head": "", "lines": [
            ["+", 0, 1, "test(\"an expired session gets a 401\", async () => {"],
            ["+", 0, 2, "  expect((await get(\"/me\", expired)).status).toBe(401)"]]}]}],
}
DEMO_REVIEW = {"by": "codex", "at": _NOW - 120, "state": "done", "hash": "demo",
               "text": "`src/auth/middleware.ts:15` A session that expires between the check and `next()` still passes. "
                       "Compare against the request time once and pass it on.\n"
                       "`src/routes/billing.ts:41` `req.user.account` is undefined for service tokens. Fall back to the lookup by id."}


def demo_agents(scenario):
    now, rows = time.time(), []
    for i, (name, cwd, title, where, cpu, mem, up, idle, state, ctx, tok, model, branch) in enumerate(DEMO[scenario]):
        extra = DEMO_EXTRA.get(title, {}) if scenario == "busy" else {}
        hook = {"state": "needs", "message": "Claude needs your permission to use Bash", "ts": now, "ask": extra.get("ask")} if state == "needs" else None
        rows.append({"id": 4000 + i, "name": name, "pid": 4000 + i, "cpu": cpu + random.uniform(0, 5) * (state == "working"),
                     "mem": mem * 1e6, "cwd": cwd, "started": now - up * 60, "act": now - idle - 2,
                     "state": state, "where": where, "title": title, "target": None, "log": None, "hook": hook,
                     "model": model, "ctx": ctx, "win": 258_000 if name == "codex" else 200_000,
                     "tok": tok and [int(tok * f) for f in (0.001, 0.02, 0.95, 0.029)], "branch": branch, "repo": cwd,
                     "edits": {cwd + "/src/auth/middleware.ts": now} if cwd.endswith("orbital-api") else None,
                     "key": f"demo-{i}", "stuck": extra.get("stuck"), "news": extra.get("news", []), "tree": extra.get("tree")})
        for j, (kind, task, quiet, sub_state, sub_ctx, sub_tok) in enumerate(DEMO_SUBS.get(title, [])):
            rows.append({**rows[-1 - j], "id": f"sub{j}", "sub": kind, "title": task, "cpu": 0, "mem": 0, "state": sub_state,
                         "started": now - 600, "act": now - quiet - 2, "ctx": sub_ctx, "repo": None, "edits": None,
                         "key": None, "stuck": None, "news": [], "tree": None,
                         "tok": [int(sub_tok * f) for f in (0.001, 0.02, 0.95, 0.029)], "prompt": task + "."})
    return rows


def demo_tokens():
    today = date.today().isoformat()
    week = (date.today() - timedelta(days=3)).isoformat()

    def days(scale):
        return {"demo": {"days": {today: [int(v * scale) for v in (41_000, 1_900_000, 420_000_000, 7_800_000)],
                                  week: [int(v * scale) for v in (212_000, 8_300_000, 1_700_000_000, 36_000_000)],
                                  "2000-01-01": [int(v * scale) for v in (3_100_000, 96_000_000, 21e9, 410_000_000)]}}}
    out = {"claude": days(1), "codex": days(0.45)}
    out["codex"]["demo"].update(limits_ts="9", limits={
        "primary": {"used_percent": 38, "window_minutes": 300, "resets_at": time.time() + 9000},
        "secondary": {"used_percent": 61, "window_minutes": 10080, "resets_at": time.time() + 300000}})
    return out


def demo_system(scenario):
    base, gb = (58 if scenario == "busy" else 11), 1e9
    return {"cores": [max(0, min(100, random.gauss(base, 22))) for _ in range(16)],
            "mem": (62.0, 19.8 * gb, 32 * gb), "swap": (3.0, 0.24 * gb, 8 * gb), "disk": (41.0, 410 * gb, 1000 * gb),
            "down": random.uniform(2e5, 4e6), "up": random.uniform(2e4, 6e5),
            "load": (base / 9, base / 11, base / 14), "host": "devbox", "uptime": 3 * 86400 + 5 * 3600}
