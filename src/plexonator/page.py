"""The web page of --serve, kept as strings so the release bundle needs no data files.

The script builds everything with textContent: text from agents and their logs is never parsed as HTML.
"""
import base64

HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, interactive-widget=resizes-content">
<meta name="theme-color" content="#16161e">
<title>plexonator</title>
<link rel="manifest" href="/manifest.json">
<link rel="icon" href="/icon.svg">
<link rel="apple-touch-icon" href="/icon-192.png">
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
.app { margin: 0 0 .9rem; padding: .9rem 1rem; border-radius: 1rem; background: #bb9af71a; border: 1px solid #bb9af766; }
.app p { margin: 0 0 .3rem; } .app p:first-child { font-weight: 650; } .app .btn { width: 100%; margin-top: .5rem; }
.hint { display: block; margin-top: .8rem; overflow-wrap: anywhere; }
.foot { margin: 1.5rem .2rem 5rem; color: var(--dim); font-size: .8rem; }
.link { border: 0; background: none; color: var(--accent); font: inherit; padding: .3rem; cursor: pointer; }

/* chat */
.msgs { display: flex; flex-direction: column; gap: .45rem; }
.msg { max-width: 88%; padding: .55rem .85rem; border-radius: 1.1rem; overflow-wrap: anywhere; }
.msg.you { align-self: flex-end; background: var(--you); color: #fff; border-bottom-right-radius: .35rem; white-space: pre-wrap; }
/* the agent's text reads as a document: full width, no bubble */
.msg.bot { align-self: stretch; max-width: none; position: relative; padding: .35rem .15rem 1.6rem; border-radius: 0; }
.msg.bot > :first-child { margin-top: 0; }
.msg.bot p { margin: .5rem 0; }
.msg.bot .h { margin: 1rem 0 .4rem; font-weight: 700; color: #e0e6ff; } .msg.bot .h1 { font-size: 1.2rem; } .msg.bot .h2 { font-size: 1.08rem; }
.msg.bot ul, .msg.bot ol { margin: .45rem 0; padding-left: 1.35rem; } .msg.bot li { margin: .2rem 0; } .msg.bot li::marker { color: var(--accent); }
.msg.bot blockquote { margin: .5rem 0; padding: .1rem .8rem; border-left: 3px solid var(--line); color: var(--dim); }
.msg.bot hr { border: 0; border-top: 1px solid var(--line); margin: .9rem 0; }
.msg.bot a { color: var(--done); }
.msg.bot strong { color: #e0e6ff; }
.table { overflow-x: auto; margin: .5rem 0; border: 1px solid var(--line); border-radius: .6rem; }
.msg table { border-collapse: collapse; font-size: .88rem; min-width: 100%; }
.msg th, .msg td { padding: .35rem .6rem; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; }
.msg th { background: var(--panel); color: #e0e6ff; } .msg tr:last-child td { border-bottom: 0; }
.cblock { margin: .55rem 0; border-radius: .7rem; background: #0e0e14; border: 1px solid var(--line); overflow: hidden; }
.code-head { display: flex; align-items: center; justify-content: space-between; padding: .15rem .3rem .15rem .75rem;
             background: #13131c; color: var(--dim); font: 11.5px var(--mono); border-bottom: 1px solid var(--line); }
.msg .cblock pre { margin: 0; padding: .6rem .75rem; border: 0; border-radius: 0; background: none; }
.copy { flex: none; border: 0; border-radius: .5rem; padding: .3rem .6rem; background: transparent; color: var(--dim);
        font: 600 .78rem system-ui, sans-serif; cursor: pointer; }
.copy:active, .copy.done { background: var(--raise); color: var(--working); }
.msg.bot > .copy { position: absolute; right: 0; bottom: 0; }
.msg.bot.short { padding-bottom: .35rem; }
.msg.you.pending { opacity: .55; }
.msg pre { margin: .4rem 0; -webkit-user-select: text; user-select: text; padding: .55rem .65rem; border-radius: .6rem; background: #0e0e14; overflow-x: auto;
           font: 12.5px/1.4 var(--mono); white-space: pre; }
.msg code { font: .88em var(--mono); background: #0004; padding: .05rem .3rem; border-radius: .3rem; }
.tool { align-self: stretch; max-width: 100%; display: flex; align-items: center; gap: .5rem; color: var(--dim); font: 12px/1.4 var(--mono);
        padding: .1rem .4rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tool span { overflow: hidden; text-overflow: ellipsis; }
.tool .tname { flex: none; padding: .05rem .45rem; border-radius: .4rem; background: var(--panel); color: var(--accent); font-weight: 600; }
.tool .targ { flex: 1; min-width: 0; }
.tool .copy { padding: .15rem .45rem; font-size: .72rem; }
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
let paired = true, timer = 0, startFolder = "", installer = null;
const secure = window.isSecureContext && location.protocol === "https:";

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

// ── copying: navigator.clipboard exists on https only, so the plain page falls back to a hidden textarea ──
async function copy(text, btn) {
  try {
    await navigator.clipboard.writeText(text);
  } catch (e) {
    const area = Object.assign($("textarea"), {value: text});
    area.style.cssText = "position:fixed;opacity:0";
    document.body.append(area);
    area.select();
    document.execCommand("copy");
    area.remove();
  }
  if (btn) { const was = btn.textContent; btn.textContent = "Copied"; btn.classList.add("done");
             setTimeout(() => { btn.textContent = was; btn.classList.remove("done"); }, 1400); }
}
const copyButton = (text, label = "Copy") => {
  const b = button("copy", label, e => { e.preventDefault(); e.stopPropagation(); copy(text, b); });
  b.ariaLabel = "Copy";
  return b;
};

// ── markdown: the common parts agents write, built as nodes; text from logs is never parsed as HTML ──
const INLINE = /(`[^`\n]+`)|(\*\*[^*\n]+?\*\*|__[^_\n]+?__)|(\[[^\]\n]+\]\(https?:\/\/[^)\s]+\))|(https?:\/\/[^\s<>()]*[^\s<>().,;:!?'"])|(\*[^*\s][^*\n]*?\*)|(~~[^~\n]+~~)/;

function inline(text) {
  const out = [];
  while (text) {
    const m = INLINE.exec(text);
    if (!m) { out.push(document.createTextNode(text)); break; }
    if (m.index) out.push(document.createTextNode(text.slice(0, m.index)));
    const t = m[0];
    if (m[1]) out.push($("code", "", t.slice(1, -1)));
    else if (m[2]) { const b = $("strong"); b.append(...inline(t.slice(2, -2))); out.push(b); }
    else if (m[3]) {
      const [, label, href] = /^\[([^\]]+)\]\((.+)\)$/.exec(t);
      out.push(Object.assign($("a", "", label), {href, target: "_blank", rel: "noopener noreferrer"}));
    }
    else if (m[4]) out.push(Object.assign($("a", "", t), {href: t, target: "_blank", rel: "noopener noreferrer"}));
    else if (m[5]) { const i = $("em"); i.append(...inline(t.slice(1, -1))); out.push(i); }
    else { const d = $("del"); d.append(...inline(t.slice(2, -2))); out.push(d); }
    text = text.slice(m.index + t.length);
  }
  return out;
}

function codeBlock(lang, code) {
  const box = $("div", "cblock"), head = $("div", "code-head");
  head.append($("span", "", lang || "code"), copyButton(code));
  box.append(head, $("pre", "", code));
  return box;
}

const LIST = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/, RULE = /^\s*([-*_])(\s*\1){2,}\s*$/, FENCE = /^\s*(```|~~~)\s*([\w+#.-]*)/;
const cells = line => line.trim().replace(/^\||\|$/g, "").split("|").map(c => c.trim());
const startsBlock = (line, next) => FENCE.test(line) || /^#{1,6}\s/.test(line) || LIST.test(line) || /^\s*>/.test(line)
  || RULE.test(line) || (/^\s*\|/.test(line) && /^\s*\|?\s*:?-+/.test(next || ""));

function markdown(text) {
  const lines = text.replace(/\r/g, "").split("\n"), out = [];
  for (let i = 0; i < lines.length;) {
    const line = lines[i];
    let m;
    if (!line.trim()) { i++; continue; }
    if ((m = FENCE.exec(line))) {
      const body = [];
      for (i++; i < lines.length && !lines[i].trim().startsWith(m[1]); i++) body.push(lines[i]);
      i++;
      out.push(codeBlock(m[2], body.join("\n")));
    } else if ((m = /^(#{1,6})\s+(.*)$/.exec(line))) {
      const h = $("p", "h h" + Math.min(m[1].length, 3));
      h.append(...inline(m[2].replace(/\s#+$/, "")));
      out.push(h); i++;
    } else if (RULE.test(line)) {
      out.push($("hr")); i++;
    } else if (/^\s*>/.test(line)) {
      const body = [];
      for (; i < lines.length && /^\s*>/.test(lines[i]); i++) body.push(lines[i].replace(/^\s*>\s?/, ""));
      const q = $("blockquote");
      q.append(...markdown(body.join("\n")));
      out.push(q);
    } else if (LIST.test(line)) {
      const ordered = /\d/.test(LIST.exec(line)[2]), list = $(ordered ? "ol" : "ul");
      if (ordered) list.start = parseInt(LIST.exec(line)[2], 10);
      let item = null;
      for (; i < lines.length; i++) {
        const l = lines[i], lm = LIST.exec(l);
        if (lm) {
          item = $("li");
          const numbered = /\d/.test(lm[2]);
          if (numbered) item.value = parseInt(lm[2], 10);  // keep the agent's own numbers
          if (numbered !== ordered) item.style.listStyleType = numbered ? "decimal" : "disc";  // a bullet nested in a numbered list
          item.style.marginLeft = Math.min(Math.floor(lm[1].length / 2), 4) + "rem";  // nested items: indent, kept flat
          item.append(...inline(lm[3]));
          list.append(item);
        } else if (l.trim() && /^\s{2,}/.test(l) && item) {
          item.append(document.createElement("br"), ...inline(l.trim()));  // a wrapped item
        } else break;
      }
      out.push(list);
    } else if (/^\s*\|/.test(line) && /^\s*\|?\s*:?-+/.test(lines[i + 1] || "")) {
      const table = $("table"), head = $("tr");
      for (const c of cells(line)) { const th = $("th"); th.append(...inline(c)); head.append(th); }
      table.append(head);
      for (i += 2; i < lines.length && /^\s*\|/.test(lines[i]); i++) {
        const tr = $("tr");
        for (const c of cells(lines[i])) { const td = $("td"); td.append(...inline(c)); tr.append(td); }
        table.append(tr);
      }
      const wrap = $("div", "table");
      wrap.append(table);
      out.push(wrap);
    } else {
      const p = $("p");
      for (let first = true; i < lines.length && lines[i].trim() && (first || !startsBlock(lines[i], lines[i + 1])); i++, first = false) {
        if (!first) p.append(document.createElement("br"));
        p.append(...inline(lines[i]));
      }
      out.push(p);
    }
  }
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
  const extra = [];
  if (installer) extra.push(button("icon install", "⇩", async () => { installer.prompt(); installer = null; showList(); }));
  if (secure && window.Notification && navigator.serviceWorker) {
    const on = localStorage.alerts === "on" && Notification.permission === "granted";
    const bell = button("icon" + (on ? " on" : ""), on ? "🔔" : "🔕", async () => {
      if (on) localStorage.alerts = "off";
      else if (await Notification.requestPermission() === "granted") { localStorage.alerts = "on"; say("Alerts on: you hear when an agent needs you."); }
      else say("Alerts are blocked for this app in the phone's settings.", true);
      showList();
    });
    bell.ariaLabel = on ? "Alerts on" : "Alerts off";
    extra.push(bell);
  }
  header("", Object.assign($("h1", "brand", "plexonator")), info ? info.host : "", ...extra);
  const nodes = [];
  if (info && info.app && !secure) {  // the plain address: send this phone on to the installable app
    const card = $("div", "app");
    card.append($("p", "", "The plexonator app is ready"), $("p", "dim", "Its own icon, full screen, and alerts when an agent needs you."),
      button("btn go", "Open the app", async () => {
        try { location.href = (await api("handoff", {})).url; } catch (e) { say(e.message, true); }
      }));
    nodes.push(card);
  }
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
    if (!info.app && !secure) foot.append($("span", "hint", "For the installable app, run this once on the computer (from Termux: ssh "
      + info.user + "@" + info.machine + "): sudo tailscale set --operator=" + info.user));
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

  function tool(text, more) {
    const t = $(more ? "summary" : "div", "tool"), cut = text.indexOf(" ");
    const name = cut < 0 ? text : text.slice(0, cut), arg = cut < 0 ? "" : text.slice(cut + 1);
    t.append($("span", "tname", name), $("span", "targ", arg));
    if (more) t.append($("b", "", "+" + more));
    if (arg) t.append(copyButton(arg));
    return t;
  }

  function bubble(m) {
    if (m.role === "tool") return tool(m.text);
    if (m.role === "you") return $("div", "msg you", m.text);
    const b = $("div", "msg bot");
    b.append(...markdown(m.text));
    if (m.text.length > 160 || m.text.includes("\n")) b.append(copyButton(m.text)); else b.classList.add("short");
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
      const run = $("details", "tools");
      run.append(tool(chat[j - 1].text, j - i - 1), ...chat.slice(i, j - 1).map(bubble));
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
      const selecting = !force && String(getSelection()).length && msgs.contains(getSelection().anchorNode);
      if ((s !== sig || force) && !selecting) {
        sig = s;
        const stick = force || nearBottom() || !msgs.childElementCount;
        const opened = [...msgs.querySelectorAll("details")].map((d, n) => d.open && n).filter(n => n !== false);
        const nodes = chat.length ? fold(chat) : [$("p", "start", a.sub ? "No messages yet." : "No conversation found in this agent's log yet.")];
        if (chat.length && chat.length >= 80) nodes.unshift($("p", "start", "Earlier messages are in the terminal."));
        for (const s of sent) nodes.push(Object.assign(bubble({role: "you", text: s.text}), {className: "msg you pending"}));
        if (a.state === "working") { const t = $("div", "typing"); t.append($("i"), $("i"), $("i")); nodes.push(t); }
        msgs.replaceChildren(...nodes);
        msgs.querySelectorAll("details").forEach((d, n) => { d.open = opened.includes(n); });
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
  for (const a of before ? agents : []) {
    if (a.sub || before[a.id] === a.state || !["needs", "done"].includes(a.state)) continue;
    if (a.state === "needs" && navigator.vibrate) navigator.vibrate(200);
    if (document.hidden && secure && localStorage.alerts === "on" && window.Notification && Notification.permission === "granted")
      navigator.serviceWorker.ready.then(reg => reg.showNotification(a.name + (a.state === "needs" ? " needs you" : " is done"),
        {body: a.project + (a.message ? " · " + a.message : a.title ? " · " + a.title : ""), tag: String(a.id), icon: "/icon-192.png"}));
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

if (secure && navigator.serviceWorker) navigator.serviceWorker.register("/sw.js").catch(() => {});
window.addEventListener("beforeinstallprompt", e => { e.preventDefault(); installer = e; if (!location.hash) showList(); });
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

MANIFEST = """{"name": "plexonator", "short_name": "plexonator", "id": "/", "start_url": "/", "scope": "/",
"display": "standalone", "background_color": "#16161e", "theme_color": "#16161e",
"icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
          {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
          {"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any"}]}"""

# the app needs a service worker to be installable and to show alerts; it caches nothing: the page is live data
SW = """
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));
self.addEventListener("fetch", () => {});
self.addEventListener("notificationclick", event => {
  event.notification.close();
  event.waitUntil(self.clients.matchAll({type: "window"}).then(open => open.length ? open[0].focus() : self.clients.openWindow("/")));
});
"""

ICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#1a1b26"/>
<path d="M20 14h16a12 12 0 0 1 0 24H28v12h-8z M28 22v8h8a4 4 0 0 0 0-8z" fill="#bb9af7"/>
<circle cx="48" cy="48" r="5" fill="#9ece6a"/></svg>"""

# made from ICON, square: Android rounds it into its own shape
ICON_192 = base64.b64decode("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")
ICON_512 = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAgAAAAIACAIAAAB7GkOtAAAQAElEQVR4nOzdeXTeZYHo8SdNmrRp0jZtElra0pbuZWkLlG1YBESuIiOLoiMgjoiK3hm814vOOIp6XcaLouPMuN1xGcqmgguyKFAYEWUpZWkLXeje0i1p0yVp9mXeYmdAaEOXpO/v93s+n/OenPek/eN9Ts75fd/neX5L0eEjJgYA4tMnABAlAQCIlAAAREoAACIlAACREgCASAkAQKQEACBSAgAQKQEAiJQAAERKAAAiJQAAkRIAgEgJAECkBAAgUgIAECkBAIiUAABESgAAIiUAAJESAIBICQBApAQAIFICABApAQCIlAAAREoAACIlAACREgCASAkAQKQEACBSAgAQKQEAiJQAAERKAAAiJQAAkRIAgEgJAECkBAAgUgIAECkBAIiUAABESgAAIiUAAJESAIBICQBApAQAIFICABApAQCIlAAAREoAACIlAACREgCASAkAQKQEACBSAgAQKQEAiJQAAERKAAAiJQAAkRIAgEgJAECkBAAgUgIAECkBAIiUAABESgAAIiUAAJESAIBICQBApAQAIFICABApAQCIlAAAREoAACIlAACREgCASAkAQKQEACBSAgAQKQEAiJQAAERKAAAiJQAAkRIAgEgJAECkBAAgUgIAECkBAIiUAABESgAAIiUAAJESAIBICQBApAQAIFICABApAQCIlAAAREoAACIlAACREgCASAkAQKQEACBSAgAQKQEAiJQAAERKAAAiJQAAkRIAgEgJAECkigKZdtPn5gXyqqFxa2NLY3NLQ3NLY1NrQ9PL75taG3O/37J9Q83WtTV16+ob6wIccgIAvaustCL36v7/tLQ2bahbvWXr+ppt62rr1m6sW71y/QuNzfUBepMAQP6VFPcfM2xy7vXfv+ns7Fy7acmi1U8tWjH3xbXPiAG9oeDwERMD2WUJKAPEgF4iABknABnT0dmxcMUTf5x/z9OLH2ptawlwECwBQZoU9ik8Zvxf5F7NrY1PL3o4V4JcD7pCV4D9ZwaQcWYAmbd1R80TL9z/+Px7Vm9cHGB/CEDGCUA81tUsv//JWx955ucB9k1h+cChgey66E3XBOIwcMCQGZPOPHPGxSF0rd20tKOzPUC3BCDjBCA2/fuV5XYIzjrhnSVF/dfWLG1rt1HMXglAxglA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")

ASSETS = {"/": ("text/html; charset=utf-8", HTML), "/app.css": ("text/css; charset=utf-8", CSS),
          "/app.js": ("text/javascript; charset=utf-8", JS),
          "/manifest.json": ("application/manifest+json", MANIFEST), "/icon.svg": ("image/svg+xml", ICON),
          "/sw.js": ("text/javascript; charset=utf-8", SW), "/icon-192.png": ("image/png", ICON_192),
          "/icon-512.png": ("image/png", ICON_512)}
