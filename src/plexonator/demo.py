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
        ("claude", "~/code/kiln", "Profile incremental build", "tmux dev:3.0", 22, 455, 122, 0, "working",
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


def demo_agents(scenario):
    now, rows = time.time(), []
    for i, (name, cwd, title, where, cpu, mem, up, idle, state, ctx, tok, model, branch) in enumerate(DEMO[scenario]):
        hook = {"state": "needs", "message": "Claude needs your permission to use Bash", "ts": now} if state == "needs" else None
        rows.append({"id": 4000 + i, "name": name, "pid": 4000 + i, "cpu": cpu + random.uniform(0, 5) * (state == "working"),
                     "mem": mem * 1e6, "cwd": cwd, "started": now - up * 60, "act": now - idle - 2,
                     "state": state, "where": where, "title": title, "target": None, "log": None, "hook": hook,
                     "model": model, "ctx": ctx, "win": 258_000 if name == "codex" else 200_000,
                     "tok": tok and [int(tok * f) for f in (0.001, 0.02, 0.95, 0.029)], "branch": branch, "repo": cwd,
                     "edits": {cwd + "/src/auth/middleware.ts": now} if cwd.endswith("orbital-api") else None})
        for j, (kind, task, quiet, sub_state, sub_ctx, sub_tok) in enumerate(DEMO_SUBS.get(title, [])):
            rows.append({**rows[-1 - j], "id": f"sub{j}", "sub": kind, "title": task, "cpu": 0, "mem": 0, "state": sub_state,
                         "started": now - 600, "act": now - quiet - 2, "ctx": sub_ctx, "repo": None, "edits": None,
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
