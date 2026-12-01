"""The web page of --serve, kept as strings so the release bundle needs no data files.

The script builds everything with textContent: text from agents and their logs is never parsed as HTML.
"""

HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#1a1b26">
<title>plexonator</title>
<link rel="manifest" href="/manifest.json">
<link rel="icon" href="/icon.svg">
<link rel="stylesheet" href="/app.css">
</head>
<body>
<header><a href="#" id="brand">plexonator</a><span id="host"></span><button id="alerts" type="button" hidden>Alerts off</button></header>
<p id="note" role="status" hidden></p>
<main></main>
<script src="/app.js"></script>
</body>
</html>
"""

CSS = """
:root { --bg: #1a1b26; --panel: #24283b; --line: #3b4261; --text: #c0caf5; --dim: #7982a9; --accent: #bb9af7;
        --needs: #f7768e; --working: #9ece6a; --done: #7aa2f7; --idle: #7982a9; --warn: #e0af68; }
* { box-sizing: border-box; }
[hidden] { display: none !important; }
html { background: var(--bg); color: var(--text); font: 16px/1.45 system-ui, sans-serif; -webkit-text-size-adjust: 100%; }
body { margin: 0 auto; max-width: 46rem; padding: 0 .75rem calc(2rem + env(safe-area-inset-bottom)); }
header { position: sticky; top: 0; z-index: 1; display: flex; align-items: center; gap: .6rem; padding: .7rem 0;
         background: var(--bg); border-bottom: 1px solid var(--line); }
#brand { color: var(--accent); font-weight: 700; text-decoration: none; letter-spacing: .02em; }
#host { color: var(--dim); font-size: .85rem; flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
#note { margin: .7rem 0 0; padding: .6rem .8rem; border-radius: .5rem; background: var(--panel); border-left: 4px solid var(--working); }
#note.bad { border-left-color: var(--needs); }
main { padding-top: .8rem; }
h1 { font-size: 1.15rem; margin: .2rem 0 .1rem; overflow-wrap: anywhere; }
h2 { font-size: .75rem; letter-spacing: .08em; text-transform: uppercase; color: var(--accent); margin: 1.3rem 0 .35rem; }
p { margin: .4rem 0; overflow-wrap: anywhere; }
.dim, .empty { color: var(--dim); }
.back { display: inline-block; padding: .5rem .5rem .5rem 0; color: var(--dim); text-decoration: none; }
.summary { color: var(--dim); font-size: .9rem; margin: 0 0 .7rem; }
.agent { display: block; margin: 0 0 .55rem; padding: .7rem .8rem; border-radius: .6rem; background: var(--panel);
         border-left: 4px solid var(--idle); color: inherit; text-decoration: none; }
.agent.sub { margin-left: 1.4rem; padding: .5rem .8rem; }
.agent.needs { border-left-color: var(--needs); } .agent.working { border-left-color: var(--working); }
.agent.done { border-left-color: var(--done); }
.row { display: flex; gap: .5rem; align-items: baseline; }
.row .name { font-weight: 700; } .row .project { color: var(--dim); flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.state { font-weight: 700; white-space: nowrap; }
.needs .state, .state.needs { color: var(--needs); } .working .state, .state.working { color: var(--working); }
.done .state, .state.done { color: var(--done); } .idle .state, .state.idle { color: var(--idle); }
.title { margin: .15rem 0; overflow-wrap: anywhere; }
.meta { color: var(--dim); font-size: .82rem; }
.warn { color: var(--warn); font-size: .88rem; } .clash { color: var(--needs); font-size: .88rem; }
dl { display: grid; grid-template-columns: auto 1fr; gap: .25rem .9rem; margin: .6rem 0; font-size: .92rem; }
dt { color: var(--accent); font-size: .75rem; letter-spacing: .06em; text-transform: uppercase; padding-top: .18rem; }
dd { margin: 0; overflow-wrap: anywhere; }
pre { margin: 0; padding: .6rem .7rem; border-radius: .5rem; background: #16161e; border: 1px solid var(--line); overflow-x: auto;
      font: 12px/1.35 ui-monospace, "Cascadia Code", "JetBrains Mono", Menlo, Consolas, monospace; white-space: pre; }
.text { white-space: pre-wrap; }
.keys { display: flex; gap: .6rem; margin: .8rem 0; }
button, select, textarea, input { font: inherit; color: inherit; border-radius: .5rem; border: 1px solid var(--line); background: var(--panel); }
button { min-height: 2.9rem; padding: .5rem 1rem; font-weight: 700; flex: 1; cursor: pointer; }
button:disabled { opacity: .5; }
button.yes { background: var(--working); border-color: var(--working); color: #16161e; }
button.no { background: transparent; border-color: var(--needs); color: var(--needs); }
button.go { width: 100%; background: var(--accent); border-color: var(--accent); color: #16161e; }
header button, button.small { flex: none; min-height: 2.2rem; padding: .25rem .7rem; font-size: .85rem; font-weight: 400; color: var(--dim); }
textarea, select, input { width: 100%; padding: .65rem .7rem; }
textarea { min-height: 4.6rem; resize: vertical; }
label { display: block; margin: .9rem 0 .3rem; color: var(--dim); font-size: .88rem; }
.code { font-size: 1.6rem; letter-spacing: .3em; text-align: center; }
.new { display: block; margin-top: 1rem; padding: .8rem; text-align: center; border: 1px dashed var(--line); border-radius: .6rem;
       color: var(--accent); text-decoration: none; }
.chips { display: flex; flex-wrap: wrap; gap: .4rem; }
.chips button { flex: none; min-height: 2.3rem; font-weight: 400; }
button.dir { display: block; width: 100%; min-height: 2.6rem; margin: .3rem 0 0; text-align: left; font-weight: 400;
             overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.keys button.small { flex: 0 0 3rem; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
"""

JS = r"""
"use strict";
const $ = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};
const main = document.querySelector("main"), note = document.querySelector("#note"), alerts = document.querySelector("#alerts");
const SYM = {needs: "◆", working: "●", done: "✔", idle: "○"};
const WORD = {needs: "needs you", working: "working", done: "done", idle: "idle"};
let info = null;     // the last answer of /api/agents
let before = null;   // agent id -> state at the last poll, to notice changes
let detail = null;   // the open agent view: {id, update(data)}
let paired = true, timer = 0;

function human(n) {
  for (const unit of ["", "K", "M", "G"]) {
    if (n < 1000) return (unit && n < 100 ? n.toFixed(1) : Math.round(n)) + unit;
    n /= 1000;
  }
  return n.toFixed(1) + "T";
}

function ago(ts) {
  if (!ts) return "";
  const s = Math.max(0, Date.now() / 1000 - ts);
  return (s < 60 ? Math.round(s) + "s" : s < 3600 ? Math.floor(s / 60) + "m" : s < 86400 ? Math.floor(s / 3600) + "h" : Math.floor(s / 86400) + "d") + " ago";
}

function say(text, bad) {
  note.textContent = text;
  note.className = bad ? "bad" : "";
  note.hidden = !text;
  clearTimeout(say.timer);
  say.timer = setTimeout(() => { note.hidden = true; }, 6000);
}

async function api(path, body) {
  const options = body ? {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)} : {};
  let response;
  try {
    response = await fetch("/api/" + path, options);
  } catch (e) {
    throw new Error("Cannot reach plexonator. Is the computer on and plexonator --serve running?");
  }
  const data = await response.json().catch(() => ({}));
  if (response.status === 401) {
    paired = false;
    route();
    throw new Error("");
  }
  if (!response.ok) throw new Error(data.error || "The request failed.");
  return data;
}

// ── pairing ──
function showPair() {
  const code = $("input", "code"), name = $("input"), go = $("button", "go", "Pair this device");
  code.inputMode = "numeric"; code.autocomplete = "one-time-code"; code.maxLength = 7; code.id = "code";
  name.id = "device"; name.maxLength = 40;
  name.value = /Android/.test(navigator.userAgent) ? "Android phone" : /iPhone|iPad/.test(navigator.userAgent) ? "iPhone" : "Computer";
  const forCode = $("label", "", "Pairing code"), forName = $("label", "", "Name for this device");
  forCode.htmlFor = "code"; forName.htmlFor = "device";
  go.type = "button";
  go.onclick = async () => {
    go.disabled = true;
    try {
      await api("pair", {code: code.value, name: name.value});
      paired = true;
      say("");
      location.hash = "";
      route();
    } catch (e) {
      say(e.message, true);
    }
    go.disabled = false;
  };
  main.replaceChildren($("h1", "", "Pair this device"),
    $("p", "dim", "On the computer that runs your agents, run plexonator --pair=reply and enter the code it prints."),
    forCode, code, forName, name, $("div", "keys"), go);
}

// ── the list ──
function card(a) {
  const link = $("a", "agent " + a.state + (a.sub ? " sub" : ""));
  link.href = "#a/" + encodeURIComponent(a.id);
  const row = $("div", "row");
  row.append($("span", "state", SYM[a.state]), $("span", "name", a.sub ? "└ " + a.sub : a.name),
             $("span", "project", a.sub ? "" : a.project), $("span", "state", WORD[a.state]));
  link.append(row);
  if (a.title) link.append($("div", "title", a.title));
  const meta = [a.ctx == null ? null : "context " + a.ctx + "%", a.tokens == null ? null : human(a.tokens) + " tokens", ago(a.active), a.sub ? null : a.where];
  link.append($("div", "meta", meta.filter(Boolean).join(" · ")));
  for (const text of a.clash) link.append($("div", "clash", "⚠ " + text));
  return link;
}

function showList() {
  const agents = info ? info.agents : [];
  const mains = agents.filter(a => !a.sub), needs = mains.filter(a => a.state === "needs").length;
  const summary = (needs ? needs + " need you · " : "") + mains.filter(a => a.state === "working").length + " working / " + mains.length;
  const nodes = [$("p", "summary", info ? summary : "Loading…"), ...agents.map(card)];
  if (info && !agents.length) nodes.push($("p", "empty", "No agents are running on this computer."));
  if (info && info.launch) {
    const add = $("a", "new", "+ Start a new agent");
    add.href = "#new";
    nodes.push(add);
  }
  if (info) {
    const forget = $("button", "small", "Forget this device");
    forget.type = "button";
    forget.onclick = async () => {
      if (!confirm("Unpair this device? You will need a new pairing code to come back.")) return;
      await api("unpair", {}).catch(() => {});
      paired = false;
      route();
    };
    const foot = $("p", "meta", "Paired as " + info.device + " · may " + info.level + " ");
    foot.append(forget);
    nodes.push(foot);
  }
  main.replaceChildren(...nodes);
}

// ── one agent ──
function showAgent(id) {
  const back = $("a", "back", "‹ Agents"); back.href = "#";
  const title = $("h1"), state = $("p"), facts = $("dl"), warn = $("div"), screenHead = $("h2", "", "Live pane"), screen = $("pre");
  const keys = $("div", "keys"), yes = $("button", "yes"), no = $("button", "no"), hint = $("p", "dim");
  const box = $("textarea"), go = $("button", "go", "Send"), form = $("div");
  const texts = {prompt: $("p", "text"), tool: $("p", "text"), reply: $("p", "text")};
  let current = null;
  yes.type = no.type = go.type = "button";
  box.placeholder = "Type a reply or a new prompt"; box.setAttribute("aria-label", "Reply"); box.rows = 3;
  const up = $("button", "small", "↑"), down = $("button", "small", "↓"), another = $("a", "new", "+ New agent in this folder");
  up.type = down.type = "button"; up.title = "Up: move to the previous answer"; down.title = "Down: move to the next answer";
  up.onclick = () => act("key", {key: "up", asked: current.asked}, "Pressed up.");
  down.onclick = () => act("key", {key: "down", asked: current.asked}, "Pressed down.");
  another.href = "#new";
  another.onclick = () => { startFolder = current.folder; };
  keys.append(up, down, yes, no);
  form.append(box, $("div", "keys"), go);

  async function act(path, body, done) {
    for (const b of [yes, no, go]) b.disabled = true;
    try {
      await api("agents/" + encodeURIComponent(id) + "/" + path, body);
      say(done);
      if (path === "reply") box.value = "";
    } catch (e) {
      say(e.message, true);
    }
    for (const b of [yes, no, go]) b.disabled = false;
    tick();
  }
  yes.onclick = () => act("key", {key: "enter", asked: current.asked}, current.state === "needs" ? "Approved." : "Pressed enter.");
  no.onclick = () => {
    if (current.state === "working" && !confirm("Escape interrupts the agent. Press it?")) return;
    act("key", {key: "escape", asked: current.asked}, current.state === "needs" ? "Denied." : "Pressed escape.");
  };
  go.onclick = () => box.value.trim() && act("reply", {text: box.value}, "Sent.");

  main.replaceChildren(back, title, state, warn, keys, hint, form, screenHead, screen, facts,
    another, $("h2", "", "Last prompt"), texts.prompt, $("h2", "", "Last tool call"), texts.tool, $("h2", "", "Last reply"), texts.reply);

  return {id, update(a) {
    current = a;
    title.textContent = (a.sub ? a.name + " › " + a.sub : a.name) + " · " + a.project;
    state.replaceChildren($("span", "state " + a.state, SYM[a.state] + " " + WORD[a.state]), $("span", "", a.message ? "  " + a.message : ""));
    warn.replaceChildren(...a.clash.map(t => $("p", "clash", "⚠ " + t)),
                         ...(a.shared.length ? [$("p", "warn", "Shares its checkout with " + a.shared.join(", "))] : []));
    const asking = a.state === "needs", can = a.control && info && info.level !== "view";
    keys.hidden = form.hidden = !can;
    another.hidden = !(info && info.launch);
    yes.textContent = asking ? "Approve" : "Enter"; no.textContent = asking ? "Deny" : "Esc";
    yes.className = asking ? "yes" : "small"; no.className = asking ? "no" : "small";
    hint.textContent = can ? (asking ? "Approve presses enter, which takes the highlighted answer in the pane below. ↑ ↓ move it." : "")
      : a.sub ? "A subagent is steered through its session." : !a.control ? "plexonator cannot type into this agent's pane."
      : "This device may only view. For more, pair it again with plexonator --pair=reply.";
    hint.hidden = !hint.textContent;
    screenHead.hidden = screen.hidden = !a.screen;
    screen.textContent = a.screen;
    const rows = [["Task", a.title], ["Model", a.model], ["Branch", a.branch], ["Pane", a.where], ["Folder", a.folder],
                  ["Context", a.ctx == null ? null : a.ctx + "%"], ["Tokens", a.tokens == null ? null : human(a.tokens)],
                  ["Active", ago(a.active)]].filter(r => r[1]);
    facts.replaceChildren(...rows.flatMap(([k, v]) => [$("dt", "", k), $("dd", "", v)]));
    for (const k in texts) texts[k].textContent = a[k] || "—";
  }};
}

// ── starting an agent ──
let startFolder = "";  // set by "New agent here" on an agent's page

function showLaunch() {
  const back = $("a", "back", "‹ Agents"); back.href = "#";
  const options = (info && info.launch) || {agents: [], recent: [], home: "~"};
  const folder = $("input"), agent = $("select"), prompt = $("textarea"), go = $("button", "go", "Start");
  const recent = $("div", "chips"), dirs = $("div", "dirs"), here = $("p", "meta");
  folder.id = "folder"; folder.autocapitalize = "off"; folder.spellcheck = false;
  agent.id = "agent"; prompt.id = "prompt"; go.type = "button";
  prompt.placeholder = "What should it do? You can also leave this empty.";
  const label = (id, text) => { const l = $("label", "", text); l.htmlFor = id; return l; };
  for (const a of options.agents) agent.append($("option", "", a));

  async function browse(path, fallback = true) {
    try {
      const d = await api("folders", {path});
      folder.value = d.path;
      here.textContent = d.dirs.length ? "Tap a folder to go into it" : "No folders inside";
      const up = d.parent ? [Object.assign($("button", "dir", "‹ " + d.parent), {type: "button", onclick: () => browse(d.parent)})] : [];
      dirs.replaceChildren(...up, ...d.dirs.map(name => Object.assign($("button", "dir", name + "/"),
        {type: "button", onclick: () => browse(d.path.replace(/\/$/, "") + "/" + name)})));
    } catch (e) {
      say(e.message, true);
      if (fallback) browse(options.home, false);  // a folder that is gone: start from home instead
    }
  }
  for (const f of options.recent) {
    const chip = $("button", "", f.split("/").pop() || f);
    chip.type = "button"; chip.title = f; chip.onclick = () => browse(f);
    recent.append(chip);
  }
  folder.onchange = () => browse(folder.value);
  go.disabled = !options.agents.length;
  go.onclick = async () => {
    go.disabled = true;
    try {
      const r = await api("launch", {folder: folder.value, agent: agent.value, prompt: prompt.value});
      say(r.message + " It shows up in the list in a few seconds.");
      startFolder = "";
      location.hash = "";
    } catch (e) {
      say(e.message, true);
    }
    go.disabled = false;
  };
  main.replaceChildren(back, $("h1", "", "Start a new agent"),
    ...(go.disabled ? [$("p", "dim", "None of the agents in this computer's settings is installed.")] : []),
    label("agent", "Agent"), agent, label("prompt", "First prompt"), prompt,
    label("folder", "Folder"), folder, $("div", "keys"), go,
    ...(options.recent.length ? [$("label", "", "Where agents run now"), recent] : []), here, dirs);
  browse(startFolder || options.recent[0] || options.home);
}

// ── routing and polling ──
function route() {
  detail = null;
  const hash = location.hash;
  if (!paired) showPair();
  else if (hash.startsWith("#a/")) detail = showAgent(decodeURIComponent(hash.slice(3)));
  else if (hash === "#new") showLaunch();
  else showList();
  tick();
}

function notice(agents) {
  const now = Object.fromEntries(agents.filter(a => !a.sub).map(a => [a.id, a.state]));
  if (before && localStorage.alerts === "on" && window.Notification && Notification.permission === "granted" && navigator.serviceWorker) {
    for (const a of agents) {
      if (a.sub || before[a.id] === a.state || !["needs", "done"].includes(a.state)) continue;
      if (a.state === "needs" && navigator.vibrate) navigator.vibrate(200);
      if (document.hidden) navigator.serviceWorker.ready.then(reg => reg.showNotification(
        a.name + (a.state === "needs" ? " needs you" : " is done"), {body: a.project + (a.title ? " · " + a.title : ""), tag: a.id}));
    }
  }
  before = now;
}

async function tick() {
  clearTimeout(timer);
  if (paired) {
    try {
      info = await api("agents");
      document.querySelector("#host").textContent = info.host;
      notice(info.agents);
      if (detail) {
        const open = detail;
        const data = await api("agents/" + encodeURIComponent(open.id)).catch(e => {
          if (detail === open && e.message) main.replaceChildren(Object.assign($("a", "back", "‹ Agents"), {href: "#"}), $("p", "empty", e.message));
          return null;
        });
        if (data && detail === open) open.update(data);
      } else if (!location.hash) showList();
    } catch (e) {
      if (e.message) say(e.message, true);
    }
  }
  timer = setTimeout(tick, document.hidden ? 10000 : 2000);
}

// Alerts need a secure page (https through Tailscale, or localhost) and a service worker to show them.
if (window.Notification && navigator.serviceWorker && window.isSecureContext) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
  const label = () => { alerts.textContent = localStorage.alerts === "on" && Notification.permission === "granted" ? "Alerts on" : "Alerts off"; };
  alerts.hidden = false;
  alerts.onclick = async () => {
    if (localStorage.alerts === "on") localStorage.alerts = "off";
    else if (await Notification.requestPermission() === "granted") localStorage.alerts = "on";
    else say("Notifications are blocked for this page in the browser's settings.", true);
    label();
  };
  label();
}
window.addEventListener("hashchange", route);
document.addEventListener("visibilitychange", () => { if (!document.hidden) tick(); });
// a scanned QR code opens /#pair=CODE: pair at once, then drop the code from the address bar and history
const scanned = location.hash.startsWith("#pair=") && location.hash.slice(6);
if (scanned) {
  history.replaceState(null, "", "/");
  const name = /Android/.test(navigator.userAgent) ? "Android phone" : /iPhone|iPad/.test(navigator.userAgent) ? "iPhone" : "Computer";
  api("pair", {code: scanned, name}).then(() => say("This device is paired."), e => say(e.message, true)).finally(route);
} else {
  route();
}
"""

SW = """
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));
self.addEventListener("fetch", () => {});
self.addEventListener("notificationclick", event => {
  event.notification.close();
  event.waitUntil(self.clients.matchAll({type: "window"}).then(open => open.length ? open[0].focus() : self.clients.openWindow("/")));
});
"""

MANIFEST = """{"name": "plexonator", "short_name": "plexonator", "start_url": "/", "display": "standalone",
"background_color": "#1a1b26", "theme_color": "#1a1b26",
"icons": [{"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any"}]}"""

ICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#1a1b26"/>
<path d="M20 14h16a12 12 0 0 1 0 24H28v12h-8z M28 22v8h8a4 4 0 0 0 0-8z" fill="#bb9af7"/>
<circle cx="48" cy="48" r="5" fill="#9ece6a"/></svg>"""

ASSETS = {"/": ("text/html; charset=utf-8", HTML), "/app.css": ("text/css; charset=utf-8", CSS),
          "/app.js": ("text/javascript; charset=utf-8", JS), "/sw.js": ("text/javascript; charset=utf-8", SW),
          "/manifest.json": ("application/manifest+json", MANIFEST), "/icon.svg": ("image/svg+xml", ICON)}
