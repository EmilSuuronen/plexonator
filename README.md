# plexonator

One terminal pane that shows every AI coding agent you have running: which ones need you, what each
one is doing, and how many tokens and how much of your machine they are eating.

Made for people who run a lot of Claude Code, Codex and friends side by side in tmux, zellij, WezTerm, kitty or cmux.

![plexonator showing nine agents, system resources and token totals](docs/shots/hero.svg)

## Install

Linux and WSL. One command, nothing else to install:

```sh
curl -fsSL https://raw.githubusercontent.com/EmilSuuronen/plexonator/main/install.sh | sh
```

Then run `plexonator`. Want to look around first? `plexonator --demo` runs it on made-up data.

The installer puts a self-contained build in `~/.local/share/plexonator` and a `plexonator` command in
`~/.local/bin`. To update, run `plexonator --update`. It needs a 64-bit x86 or ARM system about as new as Ubuntu 22.04.

## What you get

- **Agent table.** Every running agent with its project, task, state (working, needs you, done, idle),
  context-window use, session tokens, CPU, memory and pane.
- **Subagents.** The subagents a Claude Code session starts are listed under it, each with its task, state,
  context and tokens. Finished ones stay for five minutes.
- **Agent details.** Press `enter` on an agent: last prompt, last tool call, last reply, model, branch.
- **Jump to the pane.** Press `g` and your multiplexer focuses the pane that agent runs in.
- **Live pane.** The details show the last lines on the agent's screen, so you can read its question without leaving.
- **Answer from the dashboard.** In the details, `y` approves and `n` denies the question an agent is waiting on,
  and `r` types a reply. Off by default: turn on Replies in the settings.
- **Conflict warnings.** A `⚠` marks agents that edited the same file within the last hour. The details name the
  other agent and the files, and list who else works in the same checkout.
- **Token totals.** Today, 7 days and all time for Claude Code and Codex, plus Codex rate limits.
- **System panel.** CPU, memory, swap, disk, network, and what your agents add up to.
- **From your phone.** Over SSH the dashboard switches to a phone layout below 64 columns. `plexonator --serve`
  adds a web page for other devices: see the agents, answer them, reply, and start new ones. See below.
- **Task board.** Press `t` (or the Tasks tab on the phone) to queue prompts. Each task starts an agent when a slot is
  free, or goes to an agent that already runs. A task can wait for another one, and can name a command (`npm test`)
  that must pass before it counts as done: a failing check goes back to the agent, twice.
- **A worktree per agent.** A new agent in a git repository works in `.plexonator/worktrees/<name>` on a branch
  `plex/<name>`. Its Changes view shows the diff; from there you merge it, open a pull request, or throw it away.
  On the phone, tap a line of the diff to tell the agent what to change there.
- **Second opinion.** When an agent finishes a turn, another installed tool (Codex, Gemini or Claude, never the
  agent's own) reads its diff and reports real problems. One tap sends them back to the agent.
- **Inbox.** The phone lists every pending question with the tool and command it is about. Swipe to answer,
  approve all low-risk ones at once.
- **Rules from your answers.** Approve the same harmless command five times in a row in a repository and plexonator
  offers to always allow it there (`l` on the dashboard). It writes the rule to that repository's
  `.claude/settings.local.json`. Pushes, deletes and the like are never offered.
- **Stuck agents.** A `ϟ` marks an agent that repeats a failing command, fails every call, went quiet, or has a
  nearly full context. Fixes: tell it to step back, interrupt, compact, or restart it from a summary.
- **While you were away.** Each finished turn gets a short digest: what was done, files touched, commits, whether
  the tests passed. The phone shows the ones you have not seen.
- **Themes and settings.** Press `s`; changes apply live and are saved.

| Key | Does |
| --- | --- |
| `↑` `↓` | move between agents |
| `enter` | agent details |
| `g` | go to the agent's pane |
| `a` | start a new agent (needs Replies on) |
| `p` | QR code to pair a phone (needs Phone on) |
| `y` `n` `r` | in the details: approve, deny, reply (needs Replies on) |
| `t` | the task board: `a` add, `c` cancel, `r` run again, `d` delete |
| `l` | rules worth adding: `y` always allow, `n` not now |
| `d` `f` `A` | in the details: changes, fix a stuck agent, always allow the question |
| `n` `x` | rename or stop the selected agent |
| `s` | settings |
| `q` | quit |

## Exact "needs you" status

By default, state is estimated from log activity. For Claude Code you can make it exact:

```sh
plexonator --install-hooks
```

This adds a small hook to `~/.claude/settings.json` and keeps a backup next to it.
`--uninstall-hooks` removes it. It applies to agents started after you install.

## Use it from your phone or another computer

Once, on each device (phone and the computer with your agents): install [Tailscale](https://tailscale.com)
and sign in with the same account. On WSL, install it inside WSL:
`curl -fsSL https://tailscale.com/install.sh | sh && sudo tailscale up`.

Then, on the computer, start plexonator, press `s` and turn **Phone** on. That is saved: from then on
every `plexonator` also serves your phone.

A QR code comes up. Scan it with the phone's camera and the page opens, already paired. "Add to Home
screen" makes it open like an app. Press `p` for a code for another device.

Without a dashboard open, `plexonator --serve` serves the page on its own.

The page lists the agents and their subagents. Tap one for a chat with it: the conversation from its
session log, a message box, and Approve and Deny (with ↑ ↓ to pick another answer) when it asks
something. ⌨ shows its live terminal and keys. "New agent"
picks an agent, a first prompt and any folder on the computer: in cmux it opens as a new tab in the pane
you look at, otherwise as a new tmux window. In the dashboard, `a` does the same.

Prefer a terminal? `ssh you@your-computer` from Termux works too (with `sudo tailscale up --ssh` on the
computer, no SSH server is needed), and below 64 columns the dashboard switches to a phone layout.
Tap a row to open it and tap the keys at the bottom to act. plexonator takes the taps, so a tap does not
bring back a hidden keyboard in Termux: swipe in from the left edge and tap KEYBOARD, or add a keyboard key
to Termux's extra keys row in `~/.termux/termux.properties`, then run `termux-reload-settings`:

```
extra-keys = [['ESC','UP','DOWN','ENTER','y','n','r','KEYBOARD']]
```

| Command | Does |
| --- | --- |
| `plexonator --pair` | QR code for one more device, which may do everything |
| `plexonator --pair=reply` | ... that may answer and prompt, not start agents |
| `plexonator --pair=view` | ... that may only look |
| `plexonator --devices` | list paired devices |
| `plexonator --unpair NAME` | remove one |
| `plexonator --set folders=~/code/app,~/code/site` | folders to offer first when starting an agent |
| `plexonator --set notify_url=https://ntfy.sh/your-topic` | post a line there when an agent needs you or is done |
| `plexonator --set port=7434` | another port |

How it is kept safe, and what that means for you:

- The server listens only on the computer's Tailscale address, which only your own Tailscale devices
  can reach, and Tailscale encrypts the traffic. Never on your Wi-Fi or the internet. Without Tailscale,
  on the computer itself only. Do not put it behind a public proxy: whoever can reply to your agents can
  run commands on your computer.
- A device is let in by its token, kept in a cookie. The computer stores only a hash of it, in a file
  other users cannot read. A pairing code works once, for ten minutes, and ends after five wrong tries.
- Approve and Deny are refused when the agent has asked something new since the page last showed it.
- A device paired with `--pair=launch` can start agents in any folder your user can open, but only the
  agents named in your settings, never another command. The prompt is typed into the agent, not run by a shell.
- A new Claude in a folder it has not seen first asks whether you trust it. plexonator never answers that
  for you: open the agent, read the question, pick with ↑ ↓ and press Enter.
- Session names, turn digests and restart summaries are written by `claude -p --model haiku` on your own Claude
  account, from the recent text of that session. A second opinion sends the diff to the reviewer tool you have
  installed. Set `review=off` to stop the reviews. Lines posted to `notify_url` carry the project name only.
- Every reply, key press and start is written to `~/.cache/plexonator/remote.log` with the device's name.
- Alerts: phone browsers allow page alerts only on https, which the Tailscale address is not, so for
  alerts set `notify_url`, for example to an
  [ntfy](https://ntfy.sh) topic. Only the agent's name, its state and the project folder's name are sent there.
- The computer has to be awake, and on WSL, WSL has to be running. The page was tested over a
  Tailscale address and in a phone-sized browser.

## Open it with every tmux session

Add to `~/.tmux.conf`:

```
set-hook -g session-created 'split-window -h -l 40% ~/.local/bin/plexonator'
```

In any other startup script, the command to run is the same: `~/.local/bin/plexonator`.

## How it works, and its limits

plexonator only reads, unless you turn on Replies. It looks at running processes, at the session logs
your agents already write (`~/.claude/projects`, `~/.codex/sessions`) and at the screen of a pane whose
details you open. Nothing is sent anywhere, with two exceptions you start yourself: `--update` asks
GitHub for the newest release, and `--serve` posts to your `notify_url` if you set one.

- With Replies on, `y` presses enter and `n` presses escape in the agent's pane, and `r` types your line
  and presses enter. `y` and `n` only work while the agent reads "needs you", which needs the Claude Code
  hooks above. Check the live pane first: enter takes whatever option is highlighted.
- The live pane and replies work in tmux, WezTerm, kitty and cmux, not in zellij. Only tmux is covered
  by the selftest; the cmux, WezTerm and kitty replies are untested.
- Conflict warnings see Claude Code's edit tools and Codex's `apply_patch`, from the moment plexonator
  first reads a log, subagents included. Files changed by a shell command are not seen.
- Subagents are read from Claude Code's logs only. One that stops without finishing, such as when you
  interrupt it, stays listed as working until its log has been quiet for 30 minutes. A subagent shares its
  session's pane, so `g` and the live pane show the session.

- Those log formats are undocumented and can change with any agent update.
- Details, context and tokens exist for Claude Code and Codex. Gemini, aider, opencode and amp are
  listed with process data only.
- Claude logs do not state the context window size, so it is assumed to be 200K (1M once a session
  goes past 200K).
- Two agents of the same kind in the same folder can be mixed up outside cmux.
- Pane mapping and `g` work in tmux, zellij, WezTerm and kitty. In other terminals you still get the table.
- kitty needs remote control on a socket: set `allow_remote_control yes` and
  `listen_on unix:/tmp/kitty-{kitty_pid}` in `kitty.conf`, then restart kitty.
- To find zellij panes, plexonator reads the two `ZELLIJ_` variables of each pane's shell. Zellij and
  WezTerm were tested without a desktop window, kitty on a virtual display.
- In cmux, panes are mapped but `g` does not move your view yet: cmux accepts the focus request, but
  its terminal client keeps its own focus.

## Development

To work on it, clone the repo and run it from source with [uv](https://docs.astral.sh/uv/), which
fetches Python and the two dependencies:

```sh
./plexonator.py               # run from source
./plexonator.py --selftest    # parsers, hooks, status rules and the UI
./docs/make_shots.py          # regenerate the website screenshots from demo data
```

Pushing a tag like `v0.2.0` (matching `__version__`) builds and publishes the bundles the installer downloads.

The code is in `src/plexonator/`; `plexonator.py` is only the launcher. The website in `docs/` is a
single static page.
