"""The web page of --serve, kept as strings so the release bundle needs no data files.

The script builds everything with textContent: text from agents and their logs is never parsed as HTML.
"""

HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, interactive-widget=resizes-content">
<meta name="theme-color" content="#16161e">
<title>plexonator</title>
<link rel="manifest" href="/manifest.json">
<link rel="icon" href="/icon.svg">
<link rel="stylesheet" href="/app.css">
</head>
<body>
<header id="bar"></header>
<p id="note" role="status" hidden></p>
<main></main>
<footer id="dock"></footer>
<script src="/app.js"></script>
</body>
</html>
"""

CSS = """
:root { --bg: #16161e; --panel: #1f2335; --raise: #292e42; --line: #2f354f; --text: #c0caf5; --dim: #737aa2; --accent: #bb9af7;
        --you: #3d59a1; --needs: #f7768e; --working: #9ece6a; --done: #7aa2f7; --idle: #565f89; --warn: #e0af68;
        --mono: ui-monospace, "Cascadia Code", "JetBrains Mono", Menlo, Consolas, monospace; }
* { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
[hidden] { display: none !important; }
html, body { height: 100%; }
html { background: var(--bg); color: var(--text); font: 16px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; -webkit-text-size-adjust: 100%; }
body { margin: 0 auto; max-width: 48rem; height: 100dvh; display: flex; flex-direction: column; }
main { flex: 1; overflow-y: auto; overscroll-behavior: contain; padding: .75rem .9rem 1rem; }
a { color: inherit; }
p { margin: .35rem 0; overflow-wrap: anywhere; }
.dim { color: var(--dim); }

/* top bar */
header { display: flex; align-items: center; gap: .5rem; min-height: 3.4rem; padding: calc(.4rem + env(safe-area-inset-top)) .6rem .4rem;
         background: var(--bg); border-bottom: 1px solid var(--line); }
header .grow { flex: 1; min-width: 0; }
header h1 { margin: 0; font-size: 1.05rem; line-height: 1.25; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
header .sub { color: var(--dim); font-size: .8rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.brand { color: var(--accent); letter-spacing: .02em; }
.icon { flex: none; display: grid; place-items: center; width: 2.6rem; height: 2.6rem; border-radius: 50%; border: 0; padding: 0;
        background: transparent; color: var(--text); font-size: 1.35rem; text-decoration: none; cursor: pointer; }
.icon:active, .icon.on { background: var(--raise); }
#note { position: fixed; z-index: 5; left: 50%; transform: translateX(-50%); top: calc(3.8rem + env(safe-area-inset-top));
        width: max-content; max-width: calc(100% - 2rem); margin: 0; padding: .55rem .9rem; border-radius: 1rem;
        background: var(--raise); box-shadow: 0 4px 18px #0008; font-size: .92rem; }
#note.bad { background: #3b2030; color: #ffc4ce; }

/* state */
.dot { flex: none; width: .65rem; height: .65rem; border-radius: 50%; background: var(--idle); }
.dot.needs { background: var(--needs); box-shadow: 0 0 0 4px #f7768e33; } .dot.done { background: var(--done); }
.dot.working { background: var(--working); animation: pulse 1.4s ease-in-out infinite; }
@keyframes pulse { 50% { opacity: .35; } }
.pill { flex: none; padding: .1rem .55rem; border-radius: 1rem; font-size: .75rem; font-weight: 600; background: var(--raise); color: var(--dim); }
.pill.needs { background: #f7768e22; color: var(--needs); } .pill.working { background: #9ece6a1c; color: var(--working); }
.pill.done { background: #7aa2f71f; color: var(--done); }

/* agent list */
.summary { color: var(--dim); font-size: .85rem; margin: .1rem .2rem .7rem; }
.agent { display: flex; gap: .75rem; align-items: flex-start; padding: .8rem .85rem; margin-bottom: .5rem; border-radius: 1rem;
         background: var(--panel); text-decoration: none; }
.agent:active { background: var(--raise); }
.agent .dot { margin-top: .45rem; }
.agent .body { flex: 1; min-width: 0; }
.agent .top { display: flex; gap: .5rem; align-items: baseline; }
.agent .name { font-weight: 650; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.agent .when { margin-left: auto; flex: none; color: var(--dim); font-size: .78rem; }
.agent .line { color: var(--dim); font-size: .9rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.agent.needs { box-shadow: inset 3px 0 0 var(--needs); } .agent.needs .line { color: var(--text); }
.agent.sub { margin-left: 1.6rem; padding: .55rem .8rem; background: transparent; border: 1px solid var(--line); }
.clash { color: var(--needs); font-size: .82rem; margin-top: .2rem; }
.empty { text-align: center; color: var(--dim); padding: 3rem 1rem; }
.fab { position: fixed; z-index: 3; right: max(1rem, calc(50% - 23rem)); bottom: calc(1.2rem + env(safe-area-inset-bottom));
       display: flex; align-items: center; gap: .4rem; padding: 0 1.2rem; height: 3.3rem; border-radius: 1.65rem; border: 0;
       background: var(--accent); color: #16161e; font: 650 1rem system-ui, sans-serif; text-decoration: none; box-shadow: 0 6px 20px #0009; }
.fab b { font-size: 1.5rem; font-weight: 400; line-height: 1; }
.foot { margin: 1.5rem .2rem 5rem; color: var(--dim); font-size: .8rem; }
.link { border: 0; background: none; color: var(--accent); font: inherit; padding: .3rem; cursor: pointer; }

/* chat */
.msgs { display: flex; flex-direction: column; gap: .45rem; }
.msg { max-width: 88%; padding: .55rem .8rem; border-radius: 1.1rem; overflow-wrap: anywhere; white-space: pre-wrap; }
.msg.bot { align-self: flex-start; background: var(--panel); border-bottom-left-radius: .35rem; }
.msg.you { align-self: flex-end; background: var(--you); color: #fff; border-bottom-right-radius: .35rem; }
.msg.you.pending { opacity: .55; }
.msg pre { margin: .4rem 0; padding: .55rem .65rem; border-radius: .6rem; background: #0e0e14; overflow-x: auto;
           font: 12.5px/1.4 var(--mono); white-space: pre; }
.msg code { font: .88em var(--mono); background: #0004; padding: .05rem .3rem; border-radius: .3rem; }
.tool { align-self: flex-start; max-width: 100%; display: flex; gap: .4rem; color: var(--dim); font: 12px/1.4 var(--mono);
        padding: .1rem .4rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tool span { overflow: hidden; text-overflow: ellipsis; }
.tool b { flex: none; margin-left: auto; font-weight: 400; padding: 0 .45rem; border-radius: .6rem; background: var(--raise); }
.tools { align-self: stretch; } .tools summary { list-style: none; cursor: pointer; } .tools summary::-webkit-details-marker { display: none; }
.tools[open] summary b { display: none; } .tools[open] { display: flex; flex-direction: column; }
.typing { align-self: flex-start; display: flex; gap: .3rem; padding: .7rem .9rem; border-radius: 1.1rem; background: var(--panel); }
.typing i { width: .45rem; height: .45rem; border-radius: 50%; background: var(--dim); animation: pulse 1.2s infinite; }
.typing i:nth-child(2) { animation-delay: .2s; } .typing i:nth-child(3) { animation-delay: .4s; }
.start { text-align: center; color: var(--dim); font-size: .85rem; margin: .5rem 0 1rem; }
.jump { position: fixed; z-index: 3; left: 50%; transform: translateX(-50%); bottom: calc(var(--dock, 5rem) + .6rem);
        border: 1px solid var(--line); border-radius: 1rem; background: var(--raise); color: var(--text); padding: .35rem .9rem; font: inherit; font-size: .85rem; }

/* the pane view */
.screen { margin: 0; padding: .7rem; border-radius: .8rem; background: #0e0e14; border: 1px solid var(--line); overflow-x: auto;
          font: 11.5px/1.35 var(--mono); white-space: pre; min-height: 50vh; }
dl { display: grid; grid-template-columns: auto 1fr; gap: .3rem 1rem; margin: 1rem .2rem; font-size: .9rem; }
dt { color: var(--dim); } dd { margin: 0; overflow-wrap: anywhere; }

/* the dock: question, keys and composer */
footer { padding: .5rem .6rem calc(.6rem + env(safe-area-inset-bottom)); background: var(--bg); border-top: 1px solid var(--line); }
footer:empty { display: none; }
.ask { margin-bottom: .55rem; padding: .7rem .8rem; border-radius: 1rem; background: #f7768e14; border: 1px solid #f7768e55; }
.ask p { margin: 0 0 .55rem; font-size: .92rem; }
.row { display: flex; gap: .45rem; align-items: center; }
.btn { flex: 1; min-height: 2.8rem; padding: .4rem .9rem; border-radius: .8rem; border: 1px solid var(--line); background: var(--raise);
       color: var(--text); font: 600 .95rem system-ui, sans-serif; cursor: pointer; }
.btn:disabled { opacity: .45; }
.btn.yes { background: var(--working); border-color: var(--working); color: #16161e; }
.btn.no { background: transparent; border-color: var(--needs); color: var(--needs); }
.btn.key { flex: 0 0 2.9rem; padding: 0; }
.btn.go { background: var(--accent); border-color: var(--accent); color: #16161e; }
.keys { margin-bottom: .5rem; }
.keys .btn { min-height: 2.4rem; font-weight: 500; }
.compose { display: flex; gap: .45rem; align-items: flex-end; }
textarea, input, select { width: 100%; font: inherit; color: var(--text); background: var(--panel); border: 1px solid var(--line); border-radius: 1.3rem; }
.compose textarea { flex: 1; resize: none; max-height: 9rem; padding: .62rem 1rem; line-height: 1.4; }
textarea:focus, input:focus, select:focus { outline: none; border-color: var(--accent); }
.send { flex: none; width: 2.75rem; height: 2.75rem; border-radius: 50%; border: 0; background: var(--accent); color: #16161e;
        font-size: 1.25rem; font-weight: 700; cursor: pointer; }
.send:disabled { background: var(--raise); color: var(--dim); }
.ro { color: var(--dim); font-size: .85rem; text-align: center; margin: .2rem 0; }

/* forms: pairing and new agent */
label { display: block; margin: 1rem .2rem .4rem; color: var(--dim); font-size: .82rem; font-weight: 600; letter-spacing: .03em; }
input, select { padding: .7rem 1rem; }
.code { font-size: 1.7rem; letter-spacing: .35em; text-align: center; }
.chips { display: flex; flex-wrap: wrap; gap: .4rem; }
.chip { padding: .45rem .9rem; border-radius: 1.2rem; border: 1px solid var(--line); background: transparent; color: var(--text);
        font: inherit; font-size: .9rem; cursor: pointer; }
.chip.on { background: var(--accent); border-color: var(--accent); color: #16161e; font-weight: 600; }
.dirs { margin-top: .4rem; border-radius: 1rem; background: var(--panel); overflow: hidden; }
.dir { display: block; width: 100%; padding: .7rem 1rem; border: 0; border-bottom: 1px solid var(--line); background: none; color: var(--text);
       font: inherit; text-align: left; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; cursor: pointer; }
.dir:last-child { border-bottom: 0; } .dir:active { background: var(--raise); } .dir.up { color: var(--dim); }
.path { font: .85rem var(--mono); color: var(--dim); margin: .2rem .3rem; overflow-wrap: anywhere; }
.center { max-width: 24rem; margin: 12vh auto 0; text-align: center; }
.center .btn { width: 100%; margin-top: 1.2rem; }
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
const button = (cls, text, onclick) => Object.assign($("button", cls, text), {type: "button", onclick});
const bar = document.querySelector("#bar"), main = document.querySelector("main"), dock = document.querySelector("footer");
const note = document.querySelector("#note");
const WORD = {needs: "needs you", working: "working", done: "done", idle: "idle"};
const DEVICE = /Android/.test(navigator.userAgent) ? "Android phone" : /iPhone|iPad/.test(navigator.userAgent) ? "iPhone" : "Computer";
let info = null;     // the last answer of /api/agents
let before = null;   // agent id -> state at the last poll, to notice changes
let view = null;     // the open agent: {id, update(data)}
let paired = true, timer = 0, startFolder = "";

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
  return s < 60 ? "now" : s < 3600 ? Math.floor(s / 60) + "m" : s < 86400 ? Math.floor(s / 3600) + "h" : Math.floor(s / 86400) + "d";
}

function say(text, bad) {
  note.textContent = text;
  note.className = bad ? "bad" : "";
  note.hidden = !text;
  clearTimeout(say.timer);
  say.timer = setTimeout(() => { note.hidden = true; }, bad ? 6000 : 2500);
}

async function api(path, body) {
  const options = body ? {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)} : {};
  let response;
  try {
    response = await fetch("/api/" + path, options);
  } catch (e) {
    throw new Error("Cannot reach your computer. Is it on, with plexonator running?");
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

function header(back, title, subtitle, ...extra) {
  const nodes = [];
  if (back) nodes.push(Object.assign($("a", "icon", "‹"), {href: back, ariaLabel: "Back"}));
  const text = $("div", "grow");
  text.append(title instanceof Node ? title : $("h1", "", title));
  if (subtitle) text.append($("div", "sub", subtitle));
  bar.replaceChildren(...nodes, text, ...extra);
}

// text with ``` fences and `code`, built as nodes: never parsed as HTML
function rich(text) {
  const out = [];
  const parts = text.split(/```[^\n]*\n?/);
  parts.forEach((part, i) => {
    if (i % 2) return out.push($("pre", "", part.replace(/\n$/, "")));
    if (i) part = part.replace(/^\n+/, "");  // the block's own margin is the gap
    if (i < parts.length - 1) part = part.replace(/\n+$/, "");
    part.split(/(`[^`\n]+`)/).forEach(bit => {
      if (/^`[^`]+`$/.test(bit)) out.push($("code", "", bit.slice(1, -1)));
      else if (bit) out.push(document.createTextNode(bit));
    });
  });
  return out;
}

// ── pairing ──
function showPair() {
  header("", Object.assign($("h1", "brand", "plexonator")));
  const code = $("input", "code"), go = button("btn go", "Pair this device");
  Object.assign(code, {inputMode: "numeric", autocomplete: "one-time-code", maxLength: 7, placeholder: "000 000", ariaLabel: "Pairing code"});
  go.onclick = async () => {
    go.disabled = true;
    try {
      await api("pair", {code: code.value, name: DEVICE});
      paired = true;
      location.hash = "";
      route();
    } catch (e) {
      say(e.message, true);
    }
    go.disabled = false;
  };
  const box = $("div", "center");
  box.append($("p", "", "Pair this phone"), $("p", "dim", "On your computer press p in plexonator and scan the QR code, or type its code here."), code, go);
  main.replaceChildren(box);
  dock.replaceChildren();
}

// ── the list ──
function card(a) {
  const link = $("a", "agent " + a.state + (a.sub ? " sub" : ""));
  link.href = "#a/" + encodeURIComponent(a.id);
  const body = $("div", "body"), top = $("div", "top");
  top.append($("span", "name", a.sub ? a.sub : a.name + " · " + a.project), $("span", "when", ago(a.active)));
  body.append(top, $("div", "line", a.state === "needs" ? (a.message || "Needs you") : a.title || WORD[a.state]));
  for (const text of a.clash) body.append($("div", "clash", "⚠ " + text));
  link.append($("span", "dot " + a.state), body);
  return link;
}

function showList() {
  const agents = info ? info.agents : [];
  const mains = agents.filter(a => !a.sub), needs = mains.filter(a => a.state === "needs").length;
  const working = mains.filter(a => a.state === "working").length;
  header("", Object.assign($("h1", "brand", "plexonator")), info ? info.host : "");
  const nodes = [];
  if (info && mains.length) nodes.push($("p", "summary", [needs && needs + " need you", working && working + " working", mains.length + " agents"].filter(Boolean).join(" · ")));
  nodes.push(...agents.map(card));
  if (!info) nodes.push($("p", "empty", "Loading…"));
  else if (!agents.length) nodes.push($("p", "empty", info.launch ? "No agents running. Start one below." : "No agents are running."));
  if (info) {
    const foot = $("p", "foot", "This phone: " + info.device + " · may " + info.level + " · ");
    foot.append(button("link", "Forget", async () => {
      if (!confirm("Unpair this device? You will need a new code to come back.")) return;
      await api("unpair", {}).catch(() => {});
      paired = false;
      route();
    }));
    nodes.push(foot);
  }
  if (info && info.launch) {
    const fab = $("a", "fab");
    fab.href = "#new";
    fab.onclick = () => { startFolder = ""; };
    fab.append($("b", "", "+"), "New agent");
    nodes.push(fab);
  }
  const scroll = main.scrollTop;
  main.replaceChildren(...nodes);
  main.scrollTop = scroll;
  dock.replaceChildren();
}

// ── one agent: the chat, its pane, and the dock ──
function showAgent(id) {
  let current = null, pane = false, sig = "", sent = [];
  const msgs = $("div", "msgs"), screen = $("pre", "screen"), facts = $("dl"), jump = button("jump", "↓ Latest", () => toBottom());
  const paneBtn = button("icon", "⌨", () => { pane = !pane; draw(); });
  paneBtn.title = "Terminal"; paneBtn.ariaLabel = "Show the terminal";
  const title = $("h1"), sub = $("div", "sub");
  const head = $("div", "grow");
  head.append(title, sub);
  bar.replaceChildren(Object.assign($("a", "icon", "‹"), {href: "#", ariaLabel: "Back"}), head, paneBtn);

  const ask = $("div", "ask"), askText = $("p");
  const yes = button("btn yes", "Approve", () => key("enter", "Approved."));
  const no = button("btn no", "Deny", () => key("escape", "Denied."));
  const up = button("btn key", "↑", () => key("up")), down = button("btn key", "↓", () => key("down"));
  up.ariaLabel = "Previous answer"; down.ariaLabel = "Next answer";
  const askRow = $("div", "row");
  askRow.append(up, down, no, yes);
  ask.append(askText, askRow);
  const keys = $("div", "row keys");
  keys.append(button("btn", "↑", () => key("up")), button("btn", "↓", () => key("down")),
              button("btn", "Enter", () => key("enter")), button("btn", "Esc", () => key("escape")));
  const box = $("textarea"), send = $("button", "send", "↑"), compose = $("div", "compose"), ro = $("p", "ro");
  Object.assign(box, {rows: 1, placeholder: "Message", enterKeyHint: "send", ariaLabel: "Message"});
  send.type = "button"; send.ariaLabel = "Send"; send.disabled = true;
  compose.append(box, send);
  const grow = () => { box.style.height = "auto"; box.style.height = box.scrollHeight + 2 + "px"; send.disabled = !box.value.trim(); };
  box.oninput = grow;
  box.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(); } };  // replies are one line
  send.onclick = submit;
  main.onscroll = () => { jump.hidden = nearBottom(); };

  function nearBottom() { return main.scrollHeight - main.scrollTop - main.clientHeight < 80; }
  function toBottom() { main.scrollTop = main.scrollHeight; jump.hidden = true; }

  async function post(path, body, done) {
    for (const b of [yes, no, up, down, send]) b.disabled = true;
    try {
      await api("agents/" + encodeURIComponent(id) + "/" + path, body);
      if (done) say(done);
      return true;
    } catch (e) {
      say(e.message, true);
      return false;
    } finally {
      for (const b of [yes, no, up, down]) b.disabled = false;
      send.disabled = !box.value.trim();
      tick();
    }
  }
  function key(name, done) {
    if (name === "escape" && current.state === "working" && !confirm("Esc interrupts the agent. Press it?")) return;
    post("key", {key: name, asked: current.asked}, done);
  }
  async function submit() {
    const text = box.value.replace(/\s*\n\s*/g, " ").trim();
    if (!text) return;
    box.value = ""; grow();
    sent.push({text, at: Date.now()});
    draw(true);
    if (!await post("reply", {text})) { sent = sent.filter(s => s.text !== text); box.value = text; grow(); draw(true); }
  }

  function bubble(m) {
    if (m.role === "tool") {
      const t = $("div", "tool");
      t.append("⚙", $("span", "", m.text));
      return t;
    }
    const b = $("div", m.role === "you" ? "msg you" : "msg bot");
    b.append(...rich(m.text));
    return b;
  }

  // a run of tool calls is one line, its last call; tap it for the rest
  function fold(chat) {
    const out = [];
    for (let i = 0; i < chat.length;) {
      if (chat[i].role !== "tool") { out.push(bubble(chat[i++])); continue; }
      let j = i;
      while (j < chat.length && chat[j].role === "tool") j++;
      if (j - i === 1) { out.push(bubble(chat[i++])); continue; }
      const run = $("details", "tools"), sum = $("summary", "tool");
      sum.append("⚙", $("span", "", chat[j - 1].text), $("b", "", "+" + (j - i - 1)));
      run.append(sum, ...chat.slice(i, j - 1).map(bubble));
      out.push(run);
      i = j;
    }
    return out;
  }

  function draw(force) {
    const a = current;
    if (!a) return;
    paneBtn.classList.toggle("on", pane);
    const can = a.control && info && info.level !== "view";
    const chat = a.chat || [];
    // a sent message shows until the log has it (or a minute passes)
    const said = chat.filter(m => m.role === "you").slice(-5).map(m => m.text);
    sent = sent.filter(s => !said.includes(s.text) && Date.now() - s.at < 60000);
    if (pane) {
      main.onscroll = null;
      screen.textContent = a.screen || "This agent's pane cannot be read.";
      const rows = [["Folder", a.folder], ["Pane", a.where], ["Model", a.model], ["Branch", a.branch],
                    ["Context", a.ctx == null ? null : a.ctx + "%"], ["Tokens", a.tokens == null ? null : human(a.tokens)],
                    ...a.shared.map(s => ["Shares", s]), ...a.clash.map(s => ["⚠", s])].filter(r => r[1]);
      facts.replaceChildren(...rows.flatMap(([k, v]) => [$("dt", "", k), $("dd", "", v)]));
      const more = info && info.launch ? [Object.assign($("a", "btn"), {href: "#new", textContent: "+ New agent in this folder",
        onclick: () => { startFolder = a.folder; }, style: "display:block;text-align:center;text-decoration:none;line-height:2.8rem;padding:0"})] : [];
      if (main.firstChild !== screen) main.replaceChildren(screen, facts, ...more);
    } else {
      const s = JSON.stringify([chat.length, chat.slice(-3), sent.map(x => x.text), a.state]);
      if (s !== sig || force) {
        sig = s;
        const stick = force || nearBottom() || !msgs.childElementCount;
        const nodes = chat.length ? fold(chat) : [$("p", "start", a.sub ? "No messages yet." : "No conversation found in this agent's log yet.")];
        if (chat.length && chat.length >= 80) nodes.unshift($("p", "start", "Earlier messages are in the terminal."));
        for (const s of sent) nodes.push(Object.assign(bubble({role: "you", text: s.text}), {className: "msg you pending"}));
        if (a.state === "working") { const t = $("div", "typing"); t.append($("i"), $("i"), $("i")); nodes.push(t); }
        msgs.replaceChildren(...nodes);
        if (main.firstChild !== msgs) { main.replaceChildren(msgs, jump); main.onscroll = () => { jump.hidden = nearBottom(); }; }
        if (stick) requestAnimationFrame(toBottom); else jump.hidden = false;
      }
    }
    // the dock
    askText.textContent = a.message || "The agent is asking. Approve takes the highlighted answer; ↑ ↓ pick another.";
    ro.textContent = a.sub ? "A subagent: talk to it through its main agent." : !a.control ? "plexonator cannot type into this agent's pane."
      : "This phone may only watch. Pair it again with plexonator --pair=reply to write.";
    const parts = [];
    if (can && a.state === "needs") parts.push(ask);
    if (can && pane) parts.push(keys);
    parts.push(can ? compose : ro);
    if (dock.childNodes.length !== parts.length || parts.some((p, i) => dock.childNodes[i] !== p)) dock.replaceChildren(...parts);
    document.documentElement.style.setProperty("--dock", dock.offsetHeight + "px");
  }

  main.replaceChildren($("p", "empty", "Loading…"));
  dock.replaceChildren();
  return {id, update(a) {
    current = a;
    title.textContent = a.sub ? a.sub : a.name + " · " + a.project;
    sub.replaceChildren($("span", "pill " + a.state, WORD[a.state]), " " + (a.title || a.folder));
    draw();
  }};
}

// ── starting an agent ──
function showLaunch() {
  header("#", "New agent", "");
  const options = (info && info.launch) || {agents: [], recent: [], home: "~"};
  let agent = options.agents[0], folder = "";
  const agents = $("div", "chips"), recent = $("div", "chips"), dirs = $("div", "dirs"), path = $("p", "path");
  for (const name of options.agents) {
    const chip = button("chip" + (name === agent ? " on" : ""), name, () => {
      agent = name;
      for (const c of agents.children) c.classList.toggle("on", c === chip);
    });
    agents.append(chip);
  }
  async function browse(where, fallback = true) {
    try {
      const d = await api("folders", {path: where});
      folder = d.path;
      path.textContent = d.path;
      const up = d.parent ? [button("dir up", "‹ " + d.parent.split("/").pop() + " (up)", () => browse(d.parent))] : [];
      dirs.replaceChildren(...up, ...d.dirs.map(name => button("dir", name + "/", () => browse(d.path.replace(/\/$/, "") + "/" + name))));
    } catch (e) {
      say(e.message, true);
      if (fallback) browse(options.home, false);  // a folder that is gone: start from home instead
    }
  }
  for (const f of options.recent) recent.append(Object.assign(button("chip", f.split("/").pop() || f, () => browse(f)), {title: f}));
  main.replaceChildren(
    ...(options.agents.length ? [] : [$("p", "empty", "None of the agents in this computer's settings is installed.")]),
    $("label", "", "Agent"), agents,
    ...(options.recent.length ? [$("label", "", "Where agents run now"), recent] : []),
    $("label", "", "Folder"), path, dirs);
  browse(startFolder || options.recent[0] || options.home);

  const box = $("textarea"), go = $("button", "send", "↑"), compose = $("div", "compose");
  Object.assign(box, {rows: 1, placeholder: "What should it do? (optional)", enterKeyHint: "go", ariaLabel: "First prompt"});
  go.type = "button"; go.ariaLabel = "Start"; go.disabled = !options.agents.length;
  box.oninput = () => { box.style.height = "auto"; box.style.height = box.scrollHeight + 2 + "px"; };
  box.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); go.click(); } };
  go.onclick = async () => {
    go.disabled = true;
    try {
      const r = await api("launch", {folder, agent, prompt: box.value.replace(/\s*\n\s*/g, " ").trim()});
      say(r.message);
      startFolder = "";
      location.hash = "";
    } catch (e) {
      say(e.message, true);
    }
    go.disabled = false;
  };
  compose.append(box, go);
  dock.replaceChildren(compose);
}

// ── routing and polling ──
function route() {
  view = null;
  main.onscroll = null;
  const hash = location.hash;
  if (!paired) showPair();
  else if (hash.startsWith("#a/")) view = showAgent(decodeURIComponent(hash.slice(3)));
  else if (hash === "#new") showLaunch();
  else showList();
  tick();
}

function notice(agents) {
  const now = Object.fromEntries(agents.filter(a => !a.sub).map(a => [a.id, a.state]));
  if (before && navigator.vibrate) {
    if (agents.some(a => !a.sub && a.state === "needs" && before[a.id] !== "needs")) navigator.vibrate(200);
  }
  before = now;
}

async function tick() {
  clearTimeout(timer);
  if (paired) {
    try {
      info = await api("agents");
      notice(info.agents);
      if (view) {
        const open = view;
        const data = await api("agents/" + encodeURIComponent(open.id)).catch(e => {
          if (view === open && e.message) { main.replaceChildren($("p", "empty", e.message)); dock.replaceChildren(); }
          return null;
        });
        if (data && view === open) open.update(data);
      } else if (!location.hash) showList();
    } catch (e) {
      if (e.message) say(e.message, true);
    }
  }
  timer = setTimeout(tick, document.hidden ? 10000 : 2000);
}

window.addEventListener("hashchange", route);
document.addEventListener("visibilitychange", () => { if (!document.hidden) tick(); });
// a scanned QR code opens /#pair=CODE: pair at once, then drop the code from the address bar and history
const scanned = location.hash.startsWith("#pair=") && location.hash.slice(6);
if (scanned) {
  history.replaceState(null, "", "/");
  api("pair", {code: scanned, name: DEVICE}).then(() => say("This phone is paired."), e => say(e.message, true)).finally(route);
} else {
  route();
}
"""

MANIFEST = """{"name": "plexonator", "short_name": "plexonator", "start_url": "/", "display": "standalone",
"background_color": "#16161e", "theme_color": "#16161e",
"icons": [{"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any"}]}"""

ICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#1a1b26"/>
<path d="M20 14h16a12 12 0 0 1 0 24H28v12h-8z M28 22v8h8a4 4 0 0 0 0-8z" fill="#bb9af7"/>
<circle cx="48" cy="48" r="5" fill="#9ece6a"/></svg>"""

ASSETS = {"/": ("text/html; charset=utf-8", HTML), "/app.css": ("text/css; charset=utf-8", CSS),
          "/app.js": ("text/javascript; charset=utf-8", JS),
          "/manifest.json": ("application/manifest+json", MANIFEST), "/icon.svg": ("image/svg+xml", ICON)}
