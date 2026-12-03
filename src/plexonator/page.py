"""The web page of --serve, kept as strings so the release bundle needs no data files.

The script builds everything with textContent: text from agents and their logs is never parsed as HTML.
"""
import base64

HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, interactive-widget=resizes-content">
<meta name="theme-color" content="#0f1017">
<meta name="color-scheme" content="dark">
<title>plexonator</title>
<link rel="manifest" href="/manifest.json">
<link rel="icon" href="/icon.svg">
<link rel="apple-touch-icon" href="/icon-192.png">
<link rel="stylesheet" href="/app.css">
</head>
<body>
<header id="bar"></header>
<div id="banner" role="status" hidden></div>
<main></main>
<footer id="dock"></footer>
<div id="toast" role="status" aria-live="polite" hidden></div>
<script src="/app.js"></script>
</body>
</html>
"""

CSS = """
:root {
  --bg: #0f1017; --surface: #171923; --surface-2: #1f2232; --surface-3: #2a2e43;
  --border: rgba(255,255,255,.07); --border-2: rgba(255,255,255,.12);
  --text: #e6e8f2; --text-2: #a7adc8; --text-3: #6f7594;
  --accent: #bb9af7; --on-accent: #17112b; --accent-soft: rgba(187,154,247,.14);
  --needs: #f7768e; --working: #9ece6a; --done: #7aa2f7; --idle: #6f7594; --warn: #e0af68;
  --needs-soft: rgba(247,118,142,.12); --working-soft: rgba(158,206,106,.12); --done-soft: rgba(122,162,247,.13);
  --warn-soft: rgba(224,175,104,.12);
  --mono: ui-monospace, "JetBrains Mono", "Cascadia Code", "Roboto Mono", Menlo, Consolas, monospace;
  --sans: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
  --shadow: 0 10px 30px rgba(0,0,0,.45), 0 2px 8px rgba(0,0,0,.3);
  --dock: 0px; --side: max(16px, calc(50% - 23rem + 16px));
  color-scheme: dark;
}
* { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
[hidden] { display: none !important; }
html, body { height: 100%; margin: 0; }
html { background: var(--bg); color: var(--text); font: 15px/1.5 var(--sans); -webkit-text-size-adjust: 100%; }
body { max-width: 46rem; margin: 0 auto; height: 100dvh; display: flex; flex-direction: column; overflow: hidden; }
main { flex: 1; min-height: 0; overflow-y: auto; overscroll-behavior: contain; padding: 4px 16px 24px; }
main.enter { animation: enter .22s ease-out; }
@keyframes enter { from { opacity: 0; transform: translateY(6px); } }
button { font: inherit; color: inherit; cursor: pointer; }
a { color: inherit; text-decoration: none; }
p { margin: 0; overflow-wrap: anywhere; }
h1, h2, h3 { margin: 0; }
.grow { flex: 1; min-width: 0; }
.i { width: 20px; height: 20px; flex: none; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }

/* top bar */
header { flex: none; padding: calc(6px + env(safe-area-inset-top)) 8px 8px; background: var(--bg); position: relative; z-index: 4;
         box-shadow: 0 1px 0 var(--border); }
header:empty { display: none; }
.appbar { display: flex; align-items: center; gap: 4px; min-height: 50px; }
.titles { flex: 1; min-width: 0; padding: 0 8px; }
.titles h1 { font-size: 17px; font-weight: 650; line-height: 1.3; letter-spacing: -.01em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.subtitle { display: flex; align-items: center; gap: 6px; color: var(--text-3); font-size: 12.5px; line-height: 1.4; white-space: nowrap; min-width: 0; }
.subtitle span { overflow: hidden; text-overflow: ellipsis; }
.ib { flex: none; display: grid; place-items: center; width: 44px; height: 44px; border: 0; border-radius: 50%; padding: 0;
      background: transparent; color: var(--text-2); position: relative; }
.ib:active { background: var(--surface-3); }
.ib:disabled { opacity: .35; }
.ib .i { width: 22px; height: 22px; }
.logo { width: 34px; height: 34px; margin-left: 8px; border-radius: 10px; flex: none; }
.live { flex: none; width: 7px; height: 7px; border-radius: 50%; background: var(--working); box-shadow: 0 0 0 3px var(--working-soft); }
.live.off { background: var(--warn); box-shadow: 0 0 0 3px var(--warn-soft); animation: pulse 1.4s ease-in-out infinite; }
.tabs { display: flex; gap: 4px; margin: 4px 8px 0; padding: 4px; background: var(--surface); border-radius: 13px; }
.tab { flex: 1; display: flex; align-items: center; justify-content: center; gap: 6px; height: 36px; border: 0; border-radius: 10px;
       background: transparent; color: var(--text-3); font-weight: 600; font-size: 13.5px; transition: background .15s, color .15s; }
.tab .i { width: 16px; height: 16px; }
.tab.on { background: var(--surface-3); color: var(--text); box-shadow: 0 1px 3px rgba(0,0,0,.35); }

/* connection banner and toast */
#banner { flex: none; display: flex; align-items: center; gap: 10px; margin: 8px 16px 0; padding: 10px 14px; border-radius: 12px;
          background: var(--warn-soft); color: var(--warn); font-size: 13.5px; font-weight: 600; }
#banner .i { width: 18px; height: 18px; }
body.offline main { opacity: .55; transition: opacity .3s; }
.spin { flex: none; width: 16px; height: 16px; border-radius: 50%; border: 2px solid currentColor; border-right-color: transparent; animation: spin .8s linear infinite; }
@keyframes spin { to { transform: rotate(1turn); } }
#toast { position: fixed; z-index: 40; left: 50%; bottom: calc(var(--dock) + 16px); transform: translateX(-50%); display: flex; align-items: center; gap: 10px;
         width: max-content; max-width: calc(100% - 32px); padding: 12px 16px; border-radius: 14px; background: #2c3047; color: var(--text);
         box-shadow: var(--shadow); font-size: 14px; font-weight: 500; animation: toast .22s cubic-bezier(.2,.8,.2,1); }
#toast .i { color: var(--working); width: 18px; height: 18px; }
#toast.bad .i { color: var(--needs); }
@keyframes toast { from { opacity: 0; transform: translate(-50%, 10px); } }

/* state */
.dot { flex: none; display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--idle); }
.dot.needs { background: var(--needs); } .dot.done { background: var(--done); }
.dot.working { background: var(--working); animation: pulse 1.6s ease-in-out infinite; }
@keyframes pulse { 50% { opacity: .35; } }
.av { position: relative; flex: none; display: grid; place-items: center; width: 42px; height: 42px; border-radius: 13px;
      background: color-mix(in srgb, var(--c) 17%, var(--surface)); color: var(--c); font-weight: 750; font-size: 17px; }
.av.md { width: 36px; height: 36px; border-radius: 11px; font-size: 15px; }
.av.sm { width: 26px; height: 26px; border-radius: 8px; font-size: 12.5px; }
.av.xs { width: 20px; height: 20px; border-radius: 6px; font-size: 11px; }
.av .dot { position: absolute; right: -3px; bottom: -3px; width: 12px; height: 12px; border: 2.5px solid var(--ring, var(--surface)); }
header .av { --ring: var(--bg); }

/* buttons */
.btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; min-height: 48px; padding: 0 18px; border-radius: 14px;
       border: 1px solid var(--border-2); background: var(--surface-2); color: var(--text); font-weight: 650; font-size: 15px;
       transition: transform .1s, opacity .15s; text-align: center; }
.btn:active:not(:disabled) { transform: scale(.98); }
.btn:disabled { opacity: .45; }
.btn.primary:disabled { opacity: 1; background: var(--surface-3); color: var(--text-3); }
.btn.block { display: flex; width: 100%; }
.btn.primary { background: var(--accent); border-color: transparent; color: var(--on-accent); }
.btn.approve { background: var(--working); border-color: transparent; color: #11200a; }
.btn.deny { background: transparent; border-color: rgba(247,118,142,.5); color: var(--needs); }
.btn.danger { background: var(--needs); border-color: transparent; color: #2a0a12; }
.btn .sub { font-weight: 500; opacity: .75; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.key { display: inline-flex; align-items: center; justify-content: center; gap: 6px; min-width: 44px; height: 38px; padding: 0 12px;
       border-radius: 10px; border: 1px solid var(--border-2); border-bottom-width: 2px; background: var(--surface-2); color: var(--text);
       font-weight: 600; font-size: 13.5px; }
.key:active:not(:disabled) { background: var(--surface-3); transform: translateY(1px); }
.key:disabled { opacity: .45; }
.key .i { width: 18px; height: 18px; }
.copy { display: inline-flex; align-items: center; gap: 6px; height: 30px; padding: 0 10px; border: 0; border-radius: 8px;
        background: transparent; color: var(--text-3); font-size: 12.5px; font-weight: 600; }
.copy .i { width: 15px; height: 15px; }
.copy:active { background: var(--surface-3); }
.copy.done { color: var(--working); }

/* agent list */
.stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 6px; margin: 12px 0 4px; }
.stat { display: flex; flex-direction: column; align-items: flex-start; gap: 2px; min-width: 0; padding: 10px 5px 10px 8px; border: 1px solid var(--border);
        border-radius: 14px; background: var(--surface); text-align: left; }
.stat b { font-size: 21px; font-weight: 700; line-height: 1.15; font-variant-numeric: tabular-nums; }
.stat span { display: block; max-width: 100%; font-size: 10.5px; font-weight: 600; letter-spacing: -.015em; color: var(--text-3); white-space: nowrap; overflow: hidden; }
.stat:disabled { opacity: .5; cursor: default; }
.stat.needs.has { background: var(--needs-soft); border-color: rgba(247,118,142,.3); } .stat.needs.has b { color: var(--needs); } .stat.working.has b { color: var(--working); } .stat.done.has b { color: var(--done); }
.sec { display: flex; align-items: center; gap: 8px; margin: 22px 4px 10px; font-size: 12px; font-weight: 700; letter-spacing: .07em;
       text-transform: uppercase; color: var(--text-3); scroll-margin-top: 8px; }
.sec .count { margin-left: auto; font-variant-numeric: tabular-nums; letter-spacing: 0; }
.card { margin-bottom: 10px; border-radius: 18px; background: var(--surface); border: 1px solid var(--border); overflow: hidden; }
.card.needs { border-color: rgba(247,118,142,.4); box-shadow: 0 0 0 3px rgba(247,118,142,.06); }
.card-main { display: block; padding: 14px; transition: background .15s; }
.card-main:active, .subrow:active { background: var(--surface-2); }
.card-head { display: flex; gap: 12px; align-items: center; }
.card .title { font-weight: 650; font-size: 15.5px; line-height: 1.3; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow-wrap: anywhere; }
.card .meta { color: var(--text-3); font-size: 12.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.when { flex: none; align-self: flex-start; color: var(--text-3); font-size: 12px; font-variant-numeric: tabular-nums; margin-top: 2px; }
.needs-box { display: flex; gap: 10px; align-items: flex-start; margin-top: 10px; padding: 10px 12px; border-radius: 12px;
             background: var(--needs-soft); color: #ffd5dc; font-size: 13.5px; line-height: 1.45; }
.needs-box .i { color: var(--needs); width: 18px; height: 18px; margin-top: 1px; }
.needs-box .cta { flex: none; display: flex; align-items: center; color: var(--needs); font-weight: 700; }
.needs-box .cta .i { width: 16px; height: 16px; margin: 0; }
.tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 12px; }
.tag { display: inline-flex; align-items: center; gap: 7px; height: 24px; padding: 0 9px; border-radius: 999px; background: var(--surface-2);
       color: var(--text-2); font-size: 12px; font-weight: 600; white-space: nowrap; font-variant-numeric: tabular-nums; }
.meter { display: inline-block; width: 28px; height: 4px; border-radius: 2px; background: var(--surface-3); overflow: hidden; }
.meter i, .bar i { display: block; height: 100%; border-radius: inherit; background: var(--text-2); }
.meter.high i, .bar.high i { background: var(--warn); }
.warn { display: flex; gap: 8px; align-items: flex-start; margin-top: 10px; padding: 8px 10px; border-radius: 10px; background: var(--warn-soft);
        color: var(--warn); font-size: 12.5px; line-height: 1.45; }
.warn .i { width: 15px; height: 15px; margin-top: 2px; }
.subs { border-top: 1px solid var(--border); }
.subrow { display: flex; align-items: center; gap: 10px; min-height: 46px; padding: 8px 14px 8px 20px; border-top: 1px solid var(--border);
          font-size: 13.5px; color: var(--text-2); transition: background .15s; }
.subrow:first-child { border-top: 0; }
.subrow > .i { width: 16px; height: 16px; color: var(--text-3); }
.subrow .grow { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.subrow b { color: var(--text); font-weight: 600; margin-right: 6px; }
.subrow .when { align-self: center; margin: 0; }
.skel { height: 118px; margin-bottom: 10px; border-radius: 18px; background: linear-gradient(90deg, var(--surface) 30%, var(--surface-2) 50%, var(--surface) 70%);
        background-size: 300% 100%; animation: shimmer 1.4s infinite linear; }
.skel.short { height: 64px; } .skel.line { height: 18px; width: 60%; border-radius: 8px; margin: 16px 0; }
@keyframes shimmer { from { background-position: 100% 0; } to { background-position: 0 0; } }
.empty { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 8px; padding: 64px 24px 24px; }
.empty .art { display: grid; place-items: center; width: 76px; height: 76px; margin-bottom: 10px; border-radius: 24px;
              background: var(--accent-soft); color: var(--accent); }
.empty .art .i { width: 36px; height: 36px; stroke-width: 1.6; }
.empty h2 { font-size: 19px; letter-spacing: -.01em; }
.empty p { max-width: 21rem; color: var(--text-3); font-size: 14px; }
.empty .btn { margin-top: 18px; }
.fab { position: fixed; z-index: 3; right: var(--side); bottom: calc(18px + env(safe-area-inset-bottom)); display: flex; align-items: center; gap: 8px;
       height: 56px; padding: 0 22px 0 18px; border-radius: 18px; background: var(--accent); color: var(--on-accent); font-weight: 700; font-size: 15px;
       box-shadow: 0 10px 28px rgba(187,154,247,.25), var(--shadow); }
.fab .i { width: 22px; height: 22px; stroke-width: 2.4; }
.fab:active { transform: scale(.97); }
.spacer { height: 84px; }
.promo { display: flex; gap: 12px; align-items: center; margin: 12px 0 0; padding: 12px 12px 12px 14px; border-radius: 16px;
         background: linear-gradient(135deg, rgba(187,154,247,.17), rgba(122,162,247,.08)); border: 1px solid rgba(187,154,247,.28); }
.promo .pi { display: grid; place-items: center; width: 40px; height: 40px; border-radius: 12px; background: var(--accent-soft); color: var(--accent); flex: none; }
.promo b { display: block; font-size: 14.5px; } .promo .grow span { display: block; font-size: 12.5px; color: var(--text-2); }
.promo .btn { min-height: 38px; padding: 0 16px; border-radius: 11px; font-size: 14px; flex: none; }

/* sheet */
.scrim { position: fixed; inset: 0; z-index: 30; background: rgba(4,5,10,.6); animation: fade .2s; }
.sheet { position: fixed; z-index: 31; left: 0; right: 0; bottom: 0; max-width: 46rem; max-height: 88dvh; overflow-y: auto; margin: 0 auto;
         padding: 8px 16px calc(20px + env(safe-area-inset-bottom)); border-radius: 26px 26px 0 0; background: var(--surface);
         box-shadow: var(--shadow); animation: rise .28s cubic-bezier(.2,.8,.2,1); display: flex; flex-direction: column; gap: 12px; }
@keyframes fade { from { opacity: 0; } }
@keyframes rise { from { transform: translateY(100%); } }
.grab { width: 38px; height: 4px; margin: 2px auto 4px; border-radius: 2px; background: var(--surface-3); flex: none; }
.sheet h2 { font-size: 19px; margin: 4px 4px 0; letter-spacing: -.01em; }
.sheet input.text { width: 100%; font: inherit; font-size: 16px; color: var(--text); background: var(--surface-2); border: 1px solid var(--border);
  border-radius: 14px; padding: 13px 14px; outline: none; }
.sheet input.text:focus { border-color: var(--accent); }
.sheet-text { color: var(--text-2); margin: 0 4px 6px; font-size: 14.5px; }
.device { display: flex; align-items: center; gap: 12px; padding: 14px; border-radius: 16px; background: var(--surface-2); }
.device .pi { display: grid; place-items: center; width: 42px; height: 42px; border-radius: 50%; background: var(--accent-soft); color: var(--accent); flex: none; }
.device b { display: block; font-size: 15.5px; } .device .grow span { font-size: 13px; color: var(--text-3); }
.sheet .rows { margin: 0; background: var(--surface-2); }
.fine { color: var(--text-3); font-size: 12.5px; margin: 0 4px; overflow-wrap: anywhere; }
.fine code { font: 12px var(--mono); color: var(--text-2); }
.switch { flex: none; position: relative; width: 44px; height: 26px; border-radius: 13px; background: var(--surface-3); transition: background .2s; }
.switch::after { content: ""; position: absolute; top: 3px; left: 3px; width: 20px; height: 20px; border-radius: 50%; background: var(--text-3); transition: left .2s, background .2s; }
.switch.on { background: var(--accent); } .switch.on::after { left: 21px; background: var(--on-accent); }

/* lists of rows: folders and settings */
.rows { margin-top: 10px; border-radius: 16px; background: var(--surface); border: 1px solid var(--border); overflow: hidden; transition: opacity .15s; }
.rows.loading { opacity: .5; pointer-events: none; }
.rowbtn { display: flex; width: 100%; align-items: center; gap: 12px; min-height: 52px; padding: 8px 14px; border: 0; border-top: 1px solid var(--border);
          background: none; color: var(--text); font-size: 14.5px; text-align: left; }
.rowbtn:first-child { border-top: 0; }
button.rowbtn:active { background: var(--surface-3); }
.rowbtn > .i { color: var(--text-3); }
.rowbtn .grow { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.rowbtn .grow small { display: block; color: var(--text-3); font-size: 12.5px; white-space: normal; }
.rowbtn.red, .rowbtn.red > .i { color: var(--needs); }
.i.accent { color: var(--accent) !important; }
.i.chev { width: 16px; height: 16px; color: var(--text-3); }
.none { padding: 18px; color: var(--text-3); font-size: 13.5px; text-align: center; }

/* chat */
.msgs { display: flex; flex-direction: column; gap: 6px; padding: 6px 0 8px; }
.speaker { display: flex; align-items: center; gap: 8px; margin: 16px 0 2px; color: var(--text-3); font-size: 12.5px; font-weight: 650; }
.start { align-self: center; margin: 12px 0; padding: 6px 12px; border-radius: 999px; background: var(--surface); color: var(--text-3); font-size: 12.5px; }
.msg { overflow-wrap: anywhere; }
.msg.you { align-self: flex-end; max-width: 86%; margin: 14px 0 2px; padding: 10px 14px; border-radius: 20px 20px 6px 20px;
           background: #2e2952; border: 1px solid rgba(187,154,247,.22); color: #f1edff; white-space: pre-wrap; line-height: 1.45; }
.msg.you.pending { opacity: .6; }
.sending { align-self: flex-end; color: var(--text-3); font-size: 11.5px; margin: -2px 4px 0; }
.msg.bot { font-size: 15px; line-height: 1.6; }
.msg.bot > :first-child { margin-top: 0; }
.msg.bot p { margin: 8px 0; }
.msg.bot .h { margin: 18px 0 6px; font-weight: 700; color: #f2f4fc; line-height: 1.35; }
.msg.bot .h1 { font-size: 18px; } .msg.bot .h2 { font-size: 16.5px; } .msg.bot .h3 { font-size: 15px; }
.msg.bot ul, .msg.bot ol { margin: 8px 0; padding-left: 22px; } .msg.bot li { margin: 4px 0; padding-left: 2px; }
.msg.bot li::marker { color: var(--text-3); } .msg.bot ol > li::marker { color: var(--accent); font-weight: 600; }
.msg.bot blockquote { margin: 10px 0; padding: 2px 14px; border-left: 3px solid var(--accent); color: var(--text-2); }
.msg.bot hr { border: 0; border-top: 1px solid var(--border-2); margin: 16px 0; }
.msg.bot a { color: var(--done); text-decoration: underline; text-decoration-color: rgba(122,162,247,.4); text-underline-offset: 2px; }
.msg.bot strong { color: #f2f4fc; font-weight: 650; }
.msg code { font: .86em var(--mono); background: var(--surface-2); border: 1px solid var(--border); padding: 1px 5px; border-radius: 6px; }
.msg-actions { display: flex; margin: 0 -10px; }
.table { overflow-x: auto; margin: 10px 0; border: 1px solid var(--border-2); border-radius: 12px; }
.msg table { border-collapse: collapse; min-width: 100%; font-size: 13.5px; line-height: 1.45; }
.msg th, .msg td { padding: 8px 12px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }
.msg th { background: var(--surface); color: var(--text-2); font-size: 12.5px; font-weight: 650; }
.msg tr:last-child td { border-bottom: 0; }
.cblock { margin: 10px 0; border-radius: 12px; background: #0a0b10; border: 1px solid var(--border-2); overflow: hidden; }
.code-head { display: flex; align-items: center; justify-content: space-between; padding: 2px 2px 2px 12px; background: var(--surface);
             color: var(--text-3); font: 600 11.5px var(--mono); border-bottom: 1px solid var(--border); }
.cblock pre { margin: 0; padding: 12px; overflow-x: auto; font: 12.5px/1.55 var(--mono); white-space: pre; color: #d6dcf5; -webkit-user-select: text; user-select: text; }
.tool { border-radius: 12px; background: var(--surface); border: 1px solid var(--border); }
.tool-row { display: flex; align-items: center; gap: 10px; min-height: 42px; padding: 7px 10px; list-style: none; }
summary.tool-row { cursor: pointer; }
summary::-webkit-details-marker { display: none; }
.ti { flex: none; display: grid; place-items: center; width: 26px; height: 26px; border-radius: 8px; background: var(--surface-3); color: var(--text-2); }
.ti .i { width: 15px; height: 15px; }
.tn { flex: none; font-weight: 650; font-size: 13px; }
.ta { flex: 1; min-width: 0; font: 12.5px var(--mono); color: var(--text-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tool .chev { transition: transform .15s; }
.tool[open] > summary .chev { transform: rotate(90deg); }
.full { margin: 0 10px 10px; border-radius: 10px; background: #0a0b10; border: 1px solid var(--border); }
.full pre { margin: 0; padding: 10px 12px 4px; font: 12.5px/1.5 var(--mono); white-space: pre-wrap; word-break: break-all; color: var(--text-2);
            -webkit-user-select: text; user-select: text; }
.full .copy { margin: 0 0 2px 2px; }
.run-body { display: flex; flex-direction: column; gap: 6px; padding: 0 8px 8px; }
.run-body .tool { background: var(--surface-2); }
.typing { display: flex; align-items: center; gap: 10px; margin: 10px 0 4px; color: var(--text-3); font-size: 13px; }
.dots { display: inline-flex; gap: 4px; padding: 9px 12px; border-radius: 14px; background: var(--surface); }
.dots i { width: 6px; height: 6px; border-radius: 50%; background: var(--working); animation: bounce 1.2s infinite ease-in-out; }
.dots i:nth-child(2) { animation-delay: .15s; } .dots i:nth-child(3) { animation-delay: .3s; }
@keyframes bounce { 0%, 80%, 100% { opacity: .3; transform: none; } 40% { opacity: 1; transform: translateY(-3px); } }
.jump { position: fixed; z-index: 3; right: var(--side); bottom: calc(var(--dock) + 14px); display: grid; place-items: center; width: 42px; height: 42px;
        border-radius: 50%; border: 1px solid var(--border-2); background: var(--surface-3); color: var(--text); box-shadow: var(--shadow); padding: 0; }
.jump .i { width: 20px; height: 20px; }

/* terminal and details */
.term { margin-top: 12px; border-radius: 16px; background: #0a0b10; border: 1px solid var(--border-2); overflow: hidden; }
.term-head { display: flex; align-items: center; gap: 8px; padding: 4px 4px 4px 14px; border-bottom: 1px solid var(--border); background: var(--surface);
             color: var(--text-3); font-size: 12.5px; font-weight: 600; }
.term-head .grow { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.screen { margin: 0; padding: 12px; min-height: 45vh; overflow-x: auto; font: 11px/1.42 var(--mono); color: #d0d6f0; white-space: pre;
          -webkit-user-select: text; user-select: text; }
.group { margin-top: 12px; border-radius: 16px; background: var(--surface); border: 1px solid var(--border); overflow: hidden; }
.group h3 { padding: 12px 14px 2px; font-size: 12px; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; color: var(--text-3); }
.kv { display: flex; align-items: center; gap: 12px; min-height: 46px; padding: 8px 6px 8px 14px; font-size: 14px; }
.kv + .kv { border-top: 1px solid var(--border); }
.kv .k { flex: none; width: 88px; color: var(--text-3); }
.kv .v { flex: 1; min-width: 0; overflow-wrap: anywhere; padding-right: 8px; }
.kv .mono { font: 13px var(--mono); }
.kv.alert .k, .kv.alert .v { color: var(--warn); }
.bar { display: block; height: 6px; margin-top: 6px; border-radius: 3px; background: var(--surface-3); overflow: hidden; }
.details-end { margin-top: 16px; }

/* the dock: question, keys and composer */
footer { flex: none; display: flex; flex-direction: column; gap: 10px; padding: 10px 12px calc(10px + env(safe-area-inset-bottom));
         background: var(--bg); box-shadow: 0 -1px 0 var(--border); }
footer:empty { display: none; }
.ask { padding: 14px; border-radius: 18px; background: var(--surface); border: 1px solid rgba(247,118,142,.4); animation: enter .2s ease-out; }
.ask-head { display: flex; align-items: center; gap: 8px; color: var(--needs); font-size: 13px; font-weight: 700; }
.ask-head .i { width: 18px; height: 18px; }
.ask-text { margin: 6px 0 12px; font-size: 14.5px; line-height: 1.45; max-height: 28vh; overflow-y: auto; }
.ask .row { display: flex; gap: 8px; } .ask .row .btn { flex: 1; }
.pick { display: flex; align-items: center; gap: 8px; margin-top: 10px; color: var(--text-3); font-size: 12px; line-height: 1.35; }
.keys { display: flex; gap: 8px; } .keys .key { flex: 1; height: 42px; }
.composer { display: flex; align-items: flex-end; gap: 8px; }
.field { flex: 1; min-width: 0; display: flex; align-items: flex-end; gap: 6px; min-height: 48px; padding: 4px 4px 4px 16px; border-radius: 24px;
         background: var(--surface-2); border: 1px solid var(--border-2); transition: border-color .15s; }
.field:focus-within { border-color: rgba(187,154,247,.55); }
.field textarea { flex: 1; min-width: 0; border: 0; background: none; resize: none; outline: none; color: var(--text); padding: 9px 0;
                  font: 16px/1.4 var(--sans); max-height: 9.5rem; }
.field textarea::placeholder { color: var(--text-3); }
.send { flex: none; display: grid; place-items: center; width: 40px; height: 40px; border: 0; border-radius: 50%; padding: 0;
        background: var(--accent); color: var(--on-accent); transition: background .15s, color .15s, transform .1s; }
.send .i { stroke-width: 2.5; }
.send:disabled { background: var(--surface-3); color: var(--text-3); cursor: default; }
.send:active:not(:disabled) { transform: scale(.94); }
.stop { width: 48px; height: 48px; border: 1px solid var(--border-2); background: var(--surface-2); color: var(--needs); }
.stop .i { width: 18px; height: 18px; fill: currentColor; }
.ro { display: flex; align-items: center; justify-content: center; gap: 8px; padding: 6px 8px; color: var(--text-3); font-size: 13px; text-align: center; }
.ro .i { width: 16px; height: 16px; }

/* new agent */
.label { display: flex; align-items: center; justify-content: space-between; margin: 22px 4px 10px; font-size: 12px; font-weight: 700;
         letter-spacing: .07em; text-transform: uppercase; color: var(--text-3); }
.opts { display: flex; flex-wrap: wrap; gap: 8px; }
.opt { flex: 1 1 auto; display: flex; align-items: center; gap: 10px; min-height: 52px; padding: 8px 12px; border-radius: 14px; background: var(--surface);
       border: 1.5px solid var(--border); font-weight: 650; font-size: 14.5px; text-align: left; transition: border-color .15s, background .15s; }
.opt.on { border-color: var(--accent); background: var(--accent-soft); }
.pathcard { display: flex; align-items: center; gap: 12px; min-height: 54px; padding: 4px 4px 4px 14px; border-radius: 16px;
            background: var(--surface); border: 1px solid var(--border); }
.pathcard .p { flex: 1; min-width: 0; font: 13.5px/1.4 var(--mono); overflow-wrap: anywhere; }
.chips { display: flex; gap: 8px; overflow-x: auto; margin: 0 -16px; padding: 0 16px 2px; scrollbar-width: none; }
.chips::-webkit-scrollbar { display: none; }
.chip { flex: none; display: inline-flex; align-items: center; gap: 6px; height: 36px; padding: 0 14px 0 12px; border-radius: 999px;
        border: 1px solid var(--border-2); background: transparent; color: var(--text-2); font-size: 13.5px; font-weight: 600; }
.chip .i { width: 15px; height: 15px; }
.chip.on { border-color: var(--accent); background: var(--accent-soft); color: var(--text); }
.prompt textarea { padding: 12px 0; min-height: 48px; }
.prompt { border-radius: 18px; padding-right: 16px; }

/* pairing */
.pair { display: flex; flex-direction: column; align-items: center; text-align: center; min-height: 100%; max-width: 24rem; margin: 0 auto;
        padding: calc(40px + env(safe-area-inset-top)) 4px 24px; }
.pair .mark { width: 76px; height: 76px; border-radius: 22px; box-shadow: 0 12px 40px rgba(187,154,247,.22); }
.pair h1 { margin: 26px 0 8px; font-size: 24px; letter-spacing: -.02em; line-height: 1.25; }
.pair .lede { color: var(--text-2); font-size: 15px; max-width: 20rem; }
.cells { position: relative; display: flex; align-items: center; gap: 8px; margin: 30px 0 10px; }
.cells input { position: absolute; inset: 0; width: 100%; opacity: 0; font-size: 16px; border: 0; caret-color: transparent; }
.cell { display: grid; place-items: center; width: 44px; height: 56px; border-radius: 14px; background: var(--surface); border: 1.5px solid var(--border-2);
        font: 600 24px var(--mono); transition: border-color .15s, box-shadow .15s; }
.cell.cur { border-color: var(--accent); box-shadow: 0 0 0 4px var(--accent-soft); }
.cells .gap { width: 8px; height: 2px; border-radius: 1px; background: var(--surface-3); }
.cells.bad .cell { border-color: var(--needs); }
.cells.bad { animation: shake .35s; }
@keyframes shake { 20%, 60% { transform: translateX(-6px); } 40%, 80% { transform: translateX(6px); } }
.err { min-height: 20px; margin-bottom: 14px; color: var(--needs); font-size: 13.5px; }
.pair .btn { width: 100%; }
.steps { width: 100%; margin-top: 28px; padding: 6px 0; border-radius: 16px; background: var(--surface); border: 1px solid var(--border); text-align: left; }
.step { display: flex; gap: 12px; padding: 10px 16px; color: var(--text-2); font-size: 13.5px; line-height: 1.5; }
.step .n { flex: none; display: grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; background: var(--surface-3);
           color: var(--text); font-size: 12px; font-weight: 700; }
.step code { font: 12.5px var(--mono); color: var(--text); background: var(--surface-3); padding: 1px 6px; border-radius: 6px; white-space: nowrap; }
/* home: bottom tabs */
footer.home { padding: 0 8px env(safe-area-inset-bottom); }
.nav { display: flex; }
.navtab { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 3px; padding: 9px 0 8px; color: var(--text-3); font-size: 11.5px; font-weight: 600; }
.navtab.on { color: var(--text); }
.navicon { position: relative; display: grid; place-items: center; width: 56px; height: 30px; border-radius: 15px; transition: background .2s; }
.navtab.on .navicon { background: var(--accent-soft); color: var(--accent); }
.navicon .i { width: 22px; height: 22px; }
.badge { position: absolute; top: -3px; left: 32px; min-width: 18px; height: 18px; padding: 0 5px; border-radius: 9px; background: var(--surface-3); color: var(--text);
         font-size: 11px; font-weight: 700; line-height: 18px; text-align: center; font-variant-numeric: tabular-nums; box-shadow: 0 0 0 2px var(--bg); }
.badge.hot { background: var(--needs); color: #2a0a12; }
footer.home ~ .fab, .fab.up { bottom: calc(var(--dock) + 16px); }
.link { border: 0; background: none; padding: 6px 8px; margin: -6px -8px; color: var(--accent); font-size: 13px; font-weight: 650; border-radius: 8px; }
.link:active { background: var(--accent-soft); }

/* while you were away */
.away { margin: 12px 0 2px; border-radius: 18px; background: linear-gradient(180deg, rgba(122,162,247,.10), rgba(122,162,247,.04)); border: 1px solid rgba(122,162,247,.28); overflow: hidden; }
.away-head { display: flex; align-items: center; gap: 8px; padding: 12px 14px 8px; color: var(--done); font-size: 13px; }
.away-head .i { width: 17px; height: 17px; }
.away-row { display: flex; gap: 11px; align-items: flex-start; padding: 10px 14px; border-top: 1px solid rgba(122,162,247,.14); }
.away-row:active { background: rgba(122,162,247,.08); }
.away-title { font-weight: 650; font-size: 14.5px; line-height: 1.3; }
.away-text { margin-top: 2px; color: var(--text-2); font-size: 13.5px; line-height: 1.45; }
.facts { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.fact { display: inline-flex; align-items: center; gap: 5px; height: 22px; padding: 0 8px; border-radius: 999px; background: rgba(255,255,255,.06); color: var(--text-2); font-size: 11.5px; font-weight: 600; }
.fact .i { width: 12px; height: 12px; }
.fact.good { background: var(--working-soft); color: var(--working); } .fact.bad { background: var(--needs-soft); color: var(--needs); }
.newdot { flex: none; width: 8px; height: 8px; border-radius: 50%; background: var(--done); margin-left: 6px; display: inline-block; vertical-align: middle; }
.warn.stuck { color: var(--warn); }

/* inbox */
.hint { margin: 2px 4px 10px; color: var(--text-3); font-size: 12.5px; }
.sec .link { margin-left: auto; text-transform: none; letter-spacing: 0; }
.card.q { padding: 14px; touch-action: pan-y; transition: transform .22s ease, opacity .22s ease, border-color .15s, background .15s; will-change: transform; }
.card.q.yes { border-color: var(--working); background: rgba(158,206,106,.07); } .card.q.no { border-color: var(--needs); background: rgba(247,118,142,.07); }
.q-body { margin: 12px 0 0; }
.ask-top { display: flex; align-items: center; gap: 6px; }
.tool-chip { display: inline-flex; align-items: center; height: 22px; padding: 0 8px; border-radius: 6px; background: var(--surface-3); color: var(--text); font: 600 11.5px var(--mono); }
.risk { display: inline-flex; align-items: center; height: 22px; padding: 0 8px; border-radius: 999px; font-size: 11.5px; font-weight: 700; }
.risk.low { background: var(--working-soft); color: var(--working); } .risk.high { background: var(--needs-soft); color: var(--needs); }
.ask-code { margin: 8px 0 0; padding: 10px 12px; border-radius: 12px; background: #0a0b10; border: 1px solid var(--border-2); color: #d6dcf5;
            font: 12.5px/1.5 var(--mono); white-space: pre-wrap; overflow-wrap: anywhere; max-height: 9.5em; overflow-y: auto; -webkit-user-select: text; user-select: text; }
.ask-note { margin-top: 8px; color: var(--text-2); font-size: 13.5px; line-height: 1.45; }
.ask-seen { display: flex; align-items: center; gap: 6px; margin-top: 8px; color: var(--text-3); font-size: 12.5px; }
.q-actions { display: flex; gap: 8px; margin-top: 12px; } .q-actions .btn { flex: 1; min-height: 44px; }
.q-more { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-top: 12px; min-height: 20px; }
.fixes { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.fixes .chip { height: 38px; background: var(--surface-2); border: 1px solid var(--border-2); color: var(--text); font-weight: 600; font-size: 13.5px; }
.rule-text { font-size: 14.5px; line-height: 1.5; } .rule-text b { font: 600 13.5px var(--mono); color: #f2f4fc; }
.rule-head { display: flex; gap: 12px; align-items: flex-start; }
.rule-head .pi { display: grid; place-items: center; width: 38px; height: 38px; border-radius: 12px; background: var(--accent-soft); color: var(--accent); flex: none; }

/* tasks */
.card.task { display: block; width: 100%; padding: 14px; text-align: left; color: inherit; font: inherit; }
.card.task:active { background: var(--surface-2); }
.task-head { display: flex; gap: 11px; align-items: flex-start; }
.tstate { flex: none; display: grid; place-items: center; width: 30px; height: 30px; border-radius: 10px; background: var(--surface-3); color: var(--text-2); }
.tstate .i { width: 16px; height: 16px; }
.task.running .tstate, .task.starting .tstate, .task.checking .tstate { background: var(--working-soft); color: var(--working); }
.task.done .tstate { background: var(--done-soft); color: var(--done); } .task.failed .tstate { background: var(--needs-soft); color: var(--needs); }
.task .title { font-weight: 650; font-size: 15px; line-height: 1.35; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; overflow-wrap: anywhere; }
.task .meta { margin-top: 2px; color: var(--text-3); font-size: 12.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.task .note { margin-top: 8px; color: var(--text-2); font-size: 13px; }
.task.failed .note { color: var(--needs); }
.sheet .prompt-text { max-height: 30vh; overflow-y: auto; margin: 0 4px 10px; padding: 12px 14px; border-radius: 14px; background: var(--surface-2); font-size: 14.5px; line-height: 1.5; white-space: pre-wrap; overflow-wrap: anywhere; }
.bigfield { display: block; width: 100%; min-height: 108px; margin-top: 12px; padding: 14px 16px; border-radius: 18px; background: var(--surface); border: 1px solid var(--border-2);
            color: var(--text); font: 16px/1.5 var(--sans); resize: none; outline: none; }
.bigfield:focus { border-color: rgba(187,154,247,.55); }
.bigfield::placeholder { color: var(--text-3); }
.textin { display: block; width: 100%; height: 48px; margin-top: 10px; padding: 0 14px; border-radius: 14px; background: var(--surface); border: 1px solid var(--border-2); color: var(--text); font: 14px var(--mono); outline: none; }
.textin:focus { border-color: rgba(187,154,247,.55); }
.optrow { display: flex; align-items: center; gap: 12px; width: 100%; min-height: 56px; margin-top: 10px; padding: 8px 14px; border-radius: 16px; background: var(--surface); border: 1px solid var(--border); text-align: left; }
.optrow .grow b { display: block; font-size: 14.5px; font-weight: 600; } .optrow .grow span { display: block; color: var(--text-3); font-size: 12.5px; line-height: 1.4; }
.chips.wrap { flex-wrap: wrap; overflow: visible; margin: 0; padding: 0; }
.chip .av { margin-left: -4px; }
/* changes */
.sum { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-top: 12px; padding: 12px 14px; border-radius: 16px; background: var(--surface); border: 1px solid var(--border); font-size: 13.5px; }
.sum .mono { font: 12.5px var(--mono); overflow-wrap: anywhere; } .sum .to { color: var(--text-3); }
.plus { color: var(--working); font: 600 12.5px var(--mono); } .minus { color: var(--needs); font: 600 12.5px var(--mono); }
.opinion { margin-top: 10px; padding: 14px; border-radius: 16px; background: var(--surface); border: 1px solid rgba(187,154,247,.3); }
.opinion-head { display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 700; color: var(--accent); }
.opinion-head .i { width: 17px; height: 17px; } .opinion-head .when { margin-left: auto; color: var(--text-3); font-weight: 500; }
.opinion .msg { margin-top: 8px; font-size: 14px; }
.opinion .q-actions .btn { min-height: 42px; font-size: 14px; }
.file { margin-top: 10px; border-radius: 16px; background: var(--surface); border: 1px solid var(--border); overflow: hidden; }
.file summary { display: flex; align-items: center; gap: 8px; min-height: 48px; padding: 8px 14px; list-style: none; font: 12.5px var(--mono); cursor: pointer; }
.file summary::-webkit-details-marker { display: none; }
.file summary .grow { overflow-wrap: anywhere; } .file summary .st { color: var(--text-3); font: 11.5px var(--sans); }
.hunks { overflow-x: auto; border-top: 1px solid var(--border); background: #0a0b10; }
.hunk-head { padding: 6px 12px; color: var(--text-3); font: 11.5px var(--mono); background: var(--surface-2); white-space: nowrap; position: sticky; left: 0; }
.dl { display: flex; min-width: max-content; font: 12px/1.6 var(--mono); color: #d0d6f0; white-space: pre; }
.dl:active { filter: brightness(1.5); }
.dl .n { flex: none; width: 40px; padding-right: 8px; text-align: right; color: var(--text-3); user-select: none; -webkit-user-select: none; }
.dl .t { padding: 0 12px 0 6px; }
.dl.add { background: rgba(158,206,106,.13); } .dl.del { background: rgba(247,118,142,.13); }
.dl.add .t::before { content: "+ "; color: var(--working); } .dl.del .t::before { content: "- "; color: var(--needs); } .dl.ctx .t::before { content: "  "; }
.finish { display: flex; gap: 8px; margin-top: 16px; } .finish .btn { flex: 1; }
.quote { margin: 0 4px 10px; padding: 8px 12px; border-radius: 10px; background: #0a0b10; font: 12px/1.5 var(--mono); color: #d0d6f0; white-space: pre-wrap; overflow-wrap: anywhere; }
.sheet textarea.bigfield { background: var(--surface-2); margin: 0 0 12px; min-height: 96px; }
.stuckbox { padding: 12px 14px; border-radius: 16px; background: var(--warn-soft); border: 1px solid rgba(224,175,104,.35); }
.stuckbox .warn { margin: 0; padding: 0; background: none; } .stuckbox .fixes { margin-top: 10px; }
.ask .ask-body { margin: 8px 0 12px; max-height: 32vh; overflow-y: auto; }
.tabs.four .tab .i { display: none; }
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
const bar = document.querySelector("#bar"), main = document.querySelector("main"), dock = document.querySelector("#dock");
const banner = document.querySelector("#banner"), toast = document.querySelector("#toast");
const WORD = {needs: "Needs you", working: "Working", done: "Done", idle: "Idle"};
const ORDER = ["needs", "working", "done", "idle"];
const LEVEL = {view: "Can watch your agents", reply: "Can watch and reply", launch: "Full access: reply and start agents"};
const DEVICE = /Android/.test(navigator.userAgent) ? "Android phone" : /iPhone|iPad/.test(navigator.userAgent) ? "iPhone" : "Computer";
let info = null;     // the last answer of /api/agents
let before = null;   // agent id -> state at the last poll, to notice changes
let view = null;     // the open agent: {id, update(data)}
let paired = true, timer = 0, startFolder = "", installer = null, failures = 0, onSheetClose = null;
const secure = window.isSecureContext && location.protocol === "https:";
let startTo = "", swiping = false, sigs = {};
// what this device has looked at: session -> when. A digest newer than that is news.
const seen = (() => { try { return JSON.parse(localStorage.seen || "{}"); } catch (e) { return {}; } })();
if (!localStorage.since) localStorage.since = String(Date.now() / 1000);  // digests from before this device knew of them are not news
const fresh = a => (a.news || []).filter(n => n.at > Math.max(seen[a.key] || 0, +localStorage.since));
function markSeen(a) {
  if (!a.key || !fresh(a).length) return;
  seen[a.key] = Date.now() / 1000;
  for (const k of Object.keys(seen)) if (seen[k] < Date.now() / 1000 - 30 * 86400) delete seen[k];
  localStorage.seen = JSON.stringify(seen);
}
const TASK_WORD = {queued: "Queued", starting: "Starting", running: "Running", checking: "Checking", done: "Done", failed: "Failed", canceled: "Canceled"};
const TASK_ICON = {queued: "clock", starting: "play", running: "play", checking: "shield", done: "check", failed: "alert", canceled: "close"};

// icons: fixed SVG markup from this file only; text from agents and logs never goes through innerHTML
const ICONS = {
  back: '<path d="m15 18-6-6 6-6"/>', close: '<path d="M18 6 6 18M6 6l12 12"/>',
  more: '<circle cx="12" cy="5" r="1.2"/><circle cx="12" cy="12" r="1.2"/><circle cx="12" cy="19" r="1.2"/>',
  bell: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
  send: '<path d="m5 12 7-7 7 7"/><path d="M12 19V5"/>',
  copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
  check: '<path d="M20 6 9 17l-5-5"/>', plus: '<path d="M12 5v14M5 12h14"/>',
  folder: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
  up: '<path d="m18 15-6-6-6 6"/>', down: '<path d="m6 9 6 6 6-6"/>', right: '<path d="m9 18 6-6-6-6"/>',
  arrowDown: '<path d="M12 5v14M19 12l-7 7-7-7"/>', parent: '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
  terminal: '<path d="m4 17 6-6-6-6M12 19h8"/>',
  chat: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
  edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
  file: '<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><path d="M14 2v6h6"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
  tool: '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
  list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
  alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4M12 17h.01"/>',
  lock: '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
  offline: '<path d="M12 20h.01M8.5 16.43a5 5 0 0 1 7 0M2 8.82a15 15 0 0 1 4.17-2.65M10.66 5c4.01-.36 8.14.9 11.34 3.76M16.85 11.25a10 10 0 0 1 2.22 1.68M5 13a10 10 0 0 1 5.24-2.76M2 2l20 20"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
  phone: '<rect x="5" y="2" width="14" height="20" rx="2.5"/><path d="M12 18h.01"/>',
  monitor: '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
  logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
  open: '<path d="M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
  stop: '<rect x="6" y="6" width="12" height="12" rx="2"/>',
  layers: '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5M2 12l10 5 10-5"/>',
  bot: '<path d="M12 8V4H8"/><rect x="4" y="8" width="16" height="12" rx="2"/><path d="M2 14h2M20 14h2M15 13v2M9 13v2"/>',
  enter: '<path d="M9 10 4 15l5 5"/><path d="M20 4v7a4 4 0 0 1-4 4H4"/>',
  inbox: '<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
  tasks: '<path d="m3 17 2 2 4-4M3 7l2 2 4-4M13 6h8M13 12h8M13 18h8"/>',
  branch: '<path d="M6 3v12"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9"/>',
  merge: '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M6 21V9a9 9 0 0 0 9 9"/>',
  spark: '<path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2z"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  retry: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
  trash: '<path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
  zap: '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
  diff: '<path d="M12 3v14M5 10h14M5 21h14"/>',
  shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
  play: '<path d="m6 3 14 9-14 9z"/>',
};
function icon(name, cls) {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s.setAttribute("viewBox", "0 0 24 24");
  s.setAttribute("class", "i" + (cls ? " " + cls : ""));
  s.setAttribute("aria-hidden", "true");
  s.innerHTML = ICONS[name];
  return s;
}
function iconButton(name, label, onclick, cls) {
  const b = button("ib" + (cls ? " " + cls : ""), null, onclick);
  b.append(icon(name));
  b.ariaLabel = b.title = label;
  return b;
}
function iconLink(name, label, href) {
  const a = Object.assign($("a", "ib"), {href});
  a.append(icon(name));
  a.ariaLabel = label;
  return a;
}

const HUE = {claude: "#e7956b", codex: "#5ec4ad", gemini: "#7aa2f7", aider: "#9ece6a", opencode: "#c0caf5", amp: "#f78fb3", goose: "#e0af68"};
function avatar(name, size, state) {
  const a = $("span", "av" + (size ? " " + size : ""), (name || "?")[0].toUpperCase());
  a.style.setProperty("--c", HUE[name] || "#bb9af7");
  if (state) a.append($("i", "dot " + state));
  return a;
}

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
const since = ts => !ts ? null : ago(ts) === "now" ? "Just now" : ago(ts) + " ago";
const home = path => info && info.launch && path && (path === info.launch.home || path.startsWith(info.launch.home + "/"))
  ? "~" + path.slice(info.launch.home.length) : path;

function say(text, bad) {
  toast.replaceChildren(icon(bad ? "alert" : "check"), $("span", "", text));
  toast.className = bad ? "bad" : "";
  toast.hidden = !text;
  clearTimeout(say.timer);
  say.timer = setTimeout(() => { toast.hidden = true; }, bad ? 5000 : 2600);
}

async function api(path, body) {
  const options = body ? {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)} : {};
  let response;
  try {
    response = await fetch("/api/" + path, options);
  } catch (e) {
    throw Object.assign(new Error("Can't reach your computer. Check that it is on."), {network: true});
  }
  const data = await response.json().catch(() => ({}));
  if (response.status === 401) {
    paired = false;
    route();
    throw new Error("");
  }
  if (!response.ok) throw new Error(data.error || "That did not work. Try again.");
  return data;
}

function appbar(left, titles, actions, below) {
  const row = $("div", "appbar"), text = $("div", "titles");
  text.append(...titles);
  row.append(...left, text, ...actions);
  bar.replaceChildren(row, ...(below ? [below] : []));
}
const setDock = px => document.documentElement.style.setProperty("--dock", (px == null ? dock.offsetHeight : px) + "px");
function enter() {
  main.classList.remove("enter");
  void main.offsetWidth;  // restart the animation
  main.classList.add("enter");
  main.scrollTop = 0;
}
function renderBanner() {
  const down = paired && failures > 1;
  document.body.classList.toggle("offline", down);
  banner.hidden = !down;
  if (down) banner.replaceChildren(icon("offline"), $("span", "grow", "Can't reach " + (info ? info.host : "your computer") + ". Retrying…"), $("span", "spin"));
}

// ── bottom sheets: settings and confirmations ──
function sheet(children) {
  closeSheet();
  const scrim = $("div", "scrim"), box = $("div", "sheet");
  box.setAttribute("role", "dialog");
  box.ariaModal = "true";
  scrim.onclick = closeSheet;
  box.append($("div", "grab"), ...children);
  document.body.append(scrim, box);
  return box;
}
function closeSheet() {
  document.querySelectorAll(".scrim, .sheet").forEach(e => e.remove());
  const done = onSheetClose;
  onSheetClose = null;
  if (done) done();
}
document.addEventListener("keydown", e => { if (e.key === "Escape") closeSheet(); });
function confirmSheet(title, text, ok, danger) {
  return new Promise(resolve => {
    const yes = button("btn block " + (danger ? "danger" : "primary"), ok, () => { onSheetClose = null; closeSheet(); resolve(true); });
    sheet([$("h2", "", title), $("p", "sheet-text", text), yes, button("btn block", "Cancel", closeSheet)]);
    onSheetClose = () => resolve(false);
  });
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
  if (!btn) return;
  const label = btn.querySelector("span");
  btn.classList.add("done");
  btn.replaceChildren(icon("check"), ...(label ? [$("span", "", "Copied")] : []));
  clearTimeout(btn.timer);
  btn.timer = setTimeout(() => { btn.classList.remove("done"); btn.replaceChildren(icon("copy"), ...(label ? [label] : [])); }, 1500);
}
function copyButton(text, label = "Copy") {
  const b = button("copy", null, e => { e.preventDefault(); e.stopPropagation(); copy(typeof text === "function" ? text() : text, b); });
  b.append(icon("copy"));
  if (label) b.append($("span", "", label));
  b.ariaLabel = "Copy";
  return b;
}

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
  bar.replaceChildren();
  const wrap = $("div", "pair"), box = $("div", "cells"), input = $("input"), err = $("p", "err");
  Object.assign(input, {inputMode: "numeric", autocomplete: "one-time-code", maxLength: 6, ariaLabel: "Pairing code", enterKeyHint: "go"});
  const digits = Array.from({length: 6}, () => $("span", "cell"));
  box.append(...digits.slice(0, 3), $("span", "gap"), ...digits.slice(3), input);
  const go = button("btn primary block", "Connect", submit);
  let busy = false;
  function paint() {
    const v = input.value;
    digits.forEach((d, i) => { d.textContent = v[i] || ""; d.classList.toggle("cur", document.activeElement === input && i === Math.min(v.length, 5)); });
    go.disabled = busy || v.length !== 6;
  }
  input.oninput = () => {
    input.value = input.value.replace(/\D/g, "").slice(0, 6);
    box.classList.remove("bad");
    err.textContent = "";
    paint();
    if (input.value.length === 6) submit();
  };
  input.onfocus = input.onblur = paint;
  input.onkeydown = e => { if (e.key === "Enter") submit(); };
  async function submit() {
    if (busy || input.value.length !== 6) return;
    busy = true;
    go.replaceChildren($("span", "spin"), "Connecting");
    paint();
    try {
      await api("pair", {code: input.value, name: DEVICE});
      paired = true;
      location.hash = "";
      say("This phone is paired.");
      route();
      return;
    } catch (e) {
      box.classList.remove("bad");
      void box.offsetWidth;
      box.classList.add("bad");
      err.textContent = e.network ? e.message : "That code is wrong or has expired. Get a new one on the computer.";
      if (navigator.vibrate) navigator.vibrate(60);
      input.value = "";
    }
    busy = false;
    go.replaceChildren("Connect");
    paint();
  }
  const steps = $("div", "steps");
  const step = (n, ...parts) => { const s = $("div", "step"), t = $("span"); t.append(...parts); s.append($("span", "n", n), t); return s; };
  const code = text => $("code", "", text);
  steps.append(step("1", "On the computer, open ", code("plexonator"), " and press ", code("p"), ", or run ", code("plexonator --pair"), "."),
               step("2", "Scan the QR code with this phone's camera, or type the six digits above."));
  wrap.append(Object.assign($("img", "mark"), {src: "/icon.svg", alt: ""}), $("h1", "", "Connect to your computer"),
              $("p", "lede", "Pair this phone once. After that it opens straight to your agents."), box, err, go, steps);
  paint();
  main.replaceChildren(wrap);
  dock.replaceChildren();
  setDock(0);
}

// ── the list ──
function groups(agents) {  // each main agent with the subagents listed after it
  const out = [];
  for (const a of agents) {
    if (!a.sub) out.push({a, subs: []});
    else if (out.length) out[out.length - 1].subs.push(a);
  }
  return out;
}

function meter(pct, cls = "meter") {
  const m = $("span", cls + (pct >= 80 ? " high" : "")), fill = $("i");
  fill.style.width = Math.min(100, pct) + "%";
  m.append(fill);
  return m;
}

function card(a, subs) {
  const box = $("div", "card " + a.state), link = $("a", "card-main");
  link.href = "#a/" + encodeURIComponent(a.id);
  const head = $("div", "card-head"), t = $("div", "grow");
  const title = $("div", "title", a.title || a.project);
  if (fresh(a).length) title.append($("i", "newdot"));
  t.append(title, $("div", "meta", [a.title ? a.project : a.name, a.where].filter(Boolean).join(" · ")));
  head.append(avatar(a.name, "", a.state), t, $("span", "when", ago(a.active)));
  link.append(head);
  if (a.stuck && a.state !== "needs") { const w = $("div", "warn stuck"); w.append(icon("zap"), $("span", "", a.stuck.text)); link.append(w); }
  if (a.state === "needs") {
    const n = $("div", "needs-box"), cta = $("span", "cta", "Review");
    cta.append(icon("right"));
    n.append(icon("alert"), $("span", "grow", a.message || "Waiting for your answer"), cta);
    link.append(n);
  }
  const tags = $("div", "tags");
  if (a.ctx != null) { const c = $("span", "tag"); c.append(meter(a.ctx), a.ctx + "% context"); tags.append(c); }
  if (a.tokens != null) tags.append($("span", "tag", human(a.tokens) + " tokens"));
  if (a.branch_own) { const b = $("span", "tag"); b.append(icon("branch"), "own branch"); tags.append(b); }
  if (subs.length) tags.append($("span", "tag", subs.length + (subs.length === 1 ? " subagent" : " subagents")));
  if (tags.childElementCount) link.append(tags);
  for (const text of a.clash) { const w = $("div", "warn"); w.append(icon("alert"), $("span", "", text)); link.append(w); }
  box.append(link);
  if (subs.length) {
    const list = $("div", "subs");
    for (const s of subs) {
      const row = $("a", "subrow"), text = $("span", "grow");
      row.href = "#a/" + encodeURIComponent(s.id);
      text.append($("b", "", s.sub), s.title || "");
      row.append(icon("layers"), text, $("i", "dot " + s.state), $("span", "when", ago(s.active)));
      list.append(row);
    }
    box.append(list);
  }
  return box;
}

async function handoff() {
  try { location.href = (await api("handoff", {})).url; } catch (e) { say(e.message, true); }
}

function inboxItems() {
  const agents = info ? info.agents.filter(a => !a.sub) : [];
  return {asks: agents.filter(a => a.state === "needs"), stuck: agents.filter(a => a.stuck && a.state !== "needs"),
          rules: (info && info.suggestions) || []};
}
function homeBar(active) {  // the header and the bottom tabs the three home views share
  const logo = Object.assign($("img", "logo"), {src: "/icon.svg", alt: ""}), status = $("div", "subtitle");
  status.append($("i", "live" + (failures > 1 || !info ? " off" : "")), $("span", "", !info ? "Connecting…" : failures > 1 ? "Reconnecting…" : info.host));
  const actions = [];
  if (installer) actions.push(iconButton("download", "Install the app", async () => { installer.prompt(); installer = null; route(); }));
  actions.push(iconButton("more", "Settings", openSettings));
  appbar([logo], [$("h1", "", "plexonator"), status], actions);
  const it = inboxItems(), nav = $("nav", "nav");
  const open = ((info && info.tasks) || []).filter(t => ["starting", "running", "checking"].includes(t.state)).length;
  for (const [hash, label, ic, n] of [["", "Agents", "bot", 0], ["#inbox", "Inbox", "inbox", it.asks.length + it.stuck.length + it.rules.length],
                                       ["#tasks", "Tasks", "tasks", open]]) {
    const tab = Object.assign($("a", "navtab" + (active === hash ? " on" : "")), {href: hash || "#"}), w = $("span", "navicon");
    w.append(icon(ic));
    if (n) w.append($("b", "badge" + (hash === "#inbox" ? " hot" : ""), n));
    tab.append(w, $("span", "", label));
    if (active === hash) tab.ariaCurrent = "page";
    nav.append(tab);
  }
  dock.className = "home";
  dock.replaceChildren(nav);
  setDock();
}
function mount(view, nodes) {  // put a home view's content in place, keeping the scroll position between refreshes
  const scroll = main.dataset.view === view ? main.scrollTop : 0;
  main.dataset.view = view;
  main.replaceChildren(...nodes);
  main.scrollTop = scroll;
}
function factChips(n) {
  const out = [], chip = (cls, ic, text) => { const c = $("span", "fact" + (cls ? " " + cls : "")); c.append(icon(ic), text); out.push(c); };
  if (n.files && n.files.length) chip("", "file", n.files.length === 1 ? n.files[0] : n.files.length + " files");
  if (n.commits && n.commits.length) chip("", "branch", n.commits.length + (n.commits.length === 1 ? " commit" : " commits"));
  if (n.tests) chip(n.tests === "passed" ? "good" : "bad", n.tests === "passed" ? "check" : "alert", "Tests " + n.tests);
  return out;
}

function showList() {
  homeBar("");

  const all = groups(info ? info.agents : []), nodes = [];
  if (info && info.app && !secure) {  // the plain address: send this phone on to the installable app
    const promo = $("div", "promo"), pi = $("span", "pi"), t = $("div", "grow");
    pi.append(icon("phone"));
    t.append($("b", "", "Get the plexonator app"), $("span", "", "Its own icon, full screen, and alerts."));
    promo.append(pi, t, button("btn primary", "Open", handoff));
    nodes.push(promo);
  }
  const news = all.map(g => g.a).filter(a => fresh(a).length);
  if (news.length) {  // what finished since this device last looked
    const box = $("div", "away"), head = $("div", "away-head");
    head.append(icon("clock"), $("b", "grow", "While you were away"), button("link", "Mark all read", () => { news.forEach(markSeen); showList(); }));
    box.append(head);
    for (const a of news) {
      const n = fresh(a).at(-1), row = Object.assign($("a", "away-row"), {href: "#a/" + encodeURIComponent(a.id)}), t = $("div", "grow");
      t.append($("div", "away-title", a.title || a.project), $("p", "away-text", n.text || "Finished its turn."));
      const facts = $("div", "facts");
      facts.append(...factChips(n));
      if (facts.childElementCount) t.append(facts);
      row.append(avatar(a.name, "sm", a.state), t);
      box.append(row);
    }
    nodes.push(box);
  }
  if (!info) nodes.push($("div", "skel short"), $("div", "skel"), $("div", "skel"), $("div", "skel"));
  else if (!all.length) {
    const empty = $("div", "empty"), art = $("div", "art");
    art.append(icon("bot"));
    empty.append(art, $("h2", "", "No agents running"), $("p", "", "Agents you start on " + info.host + " show up here as soon as they run."));
    if (info.launch) {
      const start = Object.assign($("a", "btn primary"), {href: "#new", onclick: () => { startFolder = ""; }});
      start.append(icon("plus"), "Start an agent");
      empty.append(start);
    }
    nodes.push(empty);
  } else {
    const stats = $("div", "stats");
    for (const s of ORDER) {
      const n = all.filter(g => g.a.state === s).length, label = $("span");
      const tile = button("stat " + s + (n ? " has" : ""), null, () => document.getElementById("s-" + s)?.scrollIntoView({behavior: "smooth"}));
      label.append(WORD[s]);
      tile.append($("b", "", n), label);
      tile.disabled = !n;
      stats.append(tile);
    }
    nodes.push(stats);
    for (const s of ORDER) {
      const list = all.filter(g => g.a.state === s);
      if (!list.length) continue;
      const h = $("h2", "sec", WORD[s]);
      h.id = "s-" + s;
      h.append($("span", "count", list.length));
      nodes.push(h, ...list.map(g => card(g.a, g.subs)));
    }
    if (info.launch) {
      const fab = Object.assign($("a", "fab up"), {href: "#new", onclick: () => { startFolder = ""; }});
      fab.append(icon("plus"), "New agent");
      nodes.push($("div", "spacer"), fab);
    }
  }
  mount("list", nodes);
}

// ── the inbox: everything that waits for you, in one list ──
function askBody(a) {  // what an agent asks: the tool and its command when we know them, else its own words
  const out = [];
  if (a.ask && a.ask.tool) {
    const top = $("div", "ask-top");
    top.append($("span", "tool-chip", a.ask.tool));
    if (a.ask.risk !== "normal") top.append($("span", "risk " + a.ask.risk, a.ask.risk === "low" ? "Low risk" : "Look closely"));
    out.push(top);
    if (a.ask.text) out.push($("pre", "ask-code", a.ask.text));
    if (a.ask.note) out.push($("p", "ask-note", a.ask.note));
    if (a.ask.count) {
      const seenBefore = $("p", "ask-seen");
      seenBefore.append(icon("check"), "Approved " + a.ask.count + (a.ask.count === 1 ? " time" : " times") + " before in " + a.ask.project);
      out.push(seenBefore);
    }
  } else out.push($("p", "ask-note", a.message || "It is asking something. Open it to see the options."));
  return out;
}
async function answer(a, key) {
  try {
    await api("agents/" + encodeURIComponent(a.id) + "/key", {key, asked: a.asked});
    say(key === "enter" ? "Approved" : "Denied");
  } catch (e) { say(e.message, true); }
  sigs = {};
  tick();
}
async function always(a) {
  if (!await confirmSheet("Always allow " + a.ask.label + "?", "Claude Code stops asking before it runs " + a.ask.label + " in " + a.ask.project
      + ". The rule goes into that project's own settings, and this question is approved.", "Always allow")) return;
  try { say((await api("agents/" + encodeURIComponent(a.id) + "/always", {asked: a.asked})).message); } catch (e) { say(e.message, true); }
  sigs = {};
  tick();
}
async function doFix(a, f) {
  if (f.id === "restart" && !await confirmSheet("Restart from a summary?", "Haiku writes a summary of this session. Then the agent is stopped and a new one "
      + "starts in the same folder with that summary. The old conversation stays on disk.", "Restart")) return;
  say(f.id === "restart" ? "Writing a summary…" : "On it…");
  try { say((await api("agents/" + encodeURIComponent(a.id) + "/fix", {kind: f.id})).message); } catch (e) { say(e.message, true); }
  sigs = {};
  tick();
}
function swipeable(el, right, left) {  // drag a card sideways: past a third of its width it answers
  let x0 = null, y0 = 0, dx = 0, locked = false;
  el.addEventListener("touchstart", e => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; dx = 0; locked = false; }, {passive: true});
  el.addEventListener("touchmove", e => {
    if (x0 == null) return;
    const mx = e.touches[0].clientX - x0, my = e.touches[0].clientY - y0;
    if (!locked) {
      if (Math.abs(my) > 10 && Math.abs(my) > Math.abs(mx)) { x0 = null; return; }  // a scroll, not a swipe
      if (Math.abs(mx) < 12) return;
      locked = swiping = true;
      el.style.transition = "none";
    }
    dx = mx;
    el.style.transform = "translateX(" + dx + "px) rotate(" + (dx / 60) + "deg)";
    el.classList.toggle("yes", dx > 50);
    el.classList.toggle("no", dx < -50);
  }, {passive: true});
  const end = () => {
    if (!locked) { x0 = null; return; }
    const w = el.offsetWidth, go = x0 != null && Math.abs(dx) > w * 0.33;
    el.style.transition = "";
    el.style.transform = go ? "translateX(" + (dx > 0 ? w * 1.2 : -w * 1.2) + "px)" : "";
    if (go) el.style.opacity = "0";
    else el.classList.remove("yes", "no");
    x0 = null; locked = false;
    setTimeout(() => { swiping = false; if (go) (dx > 0 ? right : left)(); }, go ? 200 : 0);
  };
  el.addEventListener("touchend", end);
  el.addEventListener("touchcancel", end);
}
function agentHead(a) {
  const head = Object.assign($("a", "card-head"), {href: "#a/" + encodeURIComponent(a.id)}), t = $("div", "grow");
  t.append($("div", "title", a.title || a.project), $("div", "meta", [a.title ? a.project : a.name, a.where].filter(Boolean).join(" · ")));
  head.append(avatar(a.name, "", a.state), t, $("span", "when", ago(a.active)));
  return head;
}
function showInbox() {
  homeBar("#inbox");
  const it = inboxItems(), can = info && info.level !== "view", full = info && info.level === "launch";
  const sig = JSON.stringify([it.asks.map(a => [a.id, a.asked, a.ask, a.message, a.title, a.control]), it.stuck.map(a => [a.id, a.stuck, a.title]), it.rules, !info, can, full]);
  if (swiping || (sigs.inbox === sig && main.dataset.view === "inbox")) return;
  sigs.inbox = sig;
  const nodes = [];
  if (!info) nodes.push($("div", "skel short"), $("div", "skel"), $("div", "skel"));
  else if (!it.asks.length && !it.stuck.length && !it.rules.length) {
    const empty = $("div", "empty"), art = $("div", "art");
    art.append(icon("check"));
    empty.append(art, $("h2", "", "All clear"), $("p", "", "Questions from your agents, agents that look stuck and rules worth adding show up here."));
    nodes.push(empty);
  }
  if (it.asks.length) {
    const h = $("h2", "sec", "Questions"), low = it.asks.filter(a => can && a.control && a.ask && a.ask.risk === "low");
    h.append($("span", "count", it.asks.length));
    nodes.push(h);
    if (low.length > 1) {
      const all = button("btn block approve", "Approve the " + low.length + " low-risk ones", async () => {
        all.disabled = true;
        for (const a of low) await api("agents/" + encodeURIComponent(a.id) + "/key", {key: "enter", asked: a.asked}).catch(e => say(e.message, true));
        say("Approved " + low.length);
        sigs = {};
        tick();
      });
      all.style.marginBottom = "10px";
      nodes.push(all);
    }
    if (can && "ontouchstart" in window) nodes.push($("p", "hint", "Swipe right to approve, left to deny."));
    for (const a of it.asks) {
      const card = $("div", "card q needs"), body = $("div", "q-body");
      body.append(...askBody(a));
      card.append(agentHead(a), body);
      if (can && a.control) {
        const row = $("div", "q-actions");
        row.append(button("btn deny", "Deny", () => answer(a, "escape")), button("btn approve", "Approve", () => answer(a, "enter")));
        card.append(row);
        if (full && a.ask && a.ask.can_always) {
          const more = $("div", "q-more");
          more.append(button("link", "Always allow " + a.ask.label + " here", () => always(a)));
          card.append(more);
        }
        swipeable(card, () => answer(a, "enter"), () => answer(a, "escape"));
      } else if (can) card.append($("p", "ask-note", "plexonator can't type into this agent's pane. Answer it at the computer."));
      nodes.push(card);
    }
  }
  if (it.stuck.length) {
    const h = $("h2", "sec", "Looks stuck");
    h.append($("span", "count", it.stuck.length));
    nodes.push(h);
    for (const a of it.stuck) {
      const card = $("div", "card q"), w = $("div", "warn stuck");
      w.append(icon("zap"), $("span", "", a.stuck.text));
      card.append(agentHead(a), w);
      if (can && a.control) {
        const fixes = $("div", "fixes");
        for (const f of a.stuck.fixes) if (f.id !== "restart" || full) fixes.append(button("chip", f.label, () => doFix(a, f)));
        card.append(fixes);
      }
      nodes.push(card);
    }
  }
  if (it.rules.length) {
    const h = $("h2", "sec", "Rules worth adding");
    h.append($("span", "count", it.rules.length));
    nodes.push(h);
    for (const r of it.rules) {
      const card = $("div", "card q"), head = $("div", "rule-head"), pi = $("span", "pi"), text = $("p", "rule-text grow"), row = $("div", "q-actions");
      pi.append(icon("shield"));
      text.append("You approved ", $("b", "", r.label), " " + r.count + " times in a row in " + r.project + ". Stop asking?");
      head.append(pi, text);
      const decide = accept => async () => {
        try { const d = await api("suggestions/" + r.id, {accept}); if (d.message) say(d.message); } catch (e) { say(e.message, true); }
        sigs = {};
        tick();
      };
      row.append(button("btn", "Not now", decide(false)), button("btn primary", "Always allow", decide(true)));
      card.append(head, row);
      nodes.push(card);
    }
  }
  nodes.push($("div", "spacer"));
  mount("inbox", nodes);
}

// ── tasks: prompts queued for agents ──
function taskSheet(t) {
  const rows = $("div", "rows"), facts = $("div", "group");
  const row = (ic, label, detail, onclick, cls) => {
    const r = button("rowbtn" + (cls ? " " + cls : ""), null, onclick), text = $("span", "grow", label);
    if (detail) text.append($("small", "", detail));
    r.append(icon(ic), text);
    return r;
  };
  const kv = (k, v) => { if (!v) return; const r = $("div", "kv"); r.append($("span", "k", k), $("span", "v", v)); facts.append(r); };
  kv("State", TASK_WORD[t.state] + (t.note ? " · " + t.note : ""));
  kv("Agent", t.agent + " in " + t.project);
  kv("After", t.after.map(x => x.title).join(", "));
  kv("Check", t.check);
  kv("Branch", t.branch);
  const act = (name, done) => async () => {
    try { await api("tasks/" + t.id + "/" + name, {}); say(done); } catch (e) { say(e.message, true); }
    closeSheet();
    sigs = {};
    tick();
  };
  const agent = t.pid != null && info.agents.find(a => !a.sub && a.id === String(t.pid));
  if (agent) rows.append(row("chat", "Open its agent", agent.title || agent.project, () => { closeSheet(); location.hash = "#a/" + encodeURIComponent(agent.id); }));
  if (info.level === "launch") {
    if (["queued", "starting", "running", "checking"].includes(t.state)) rows.append(row("close", "Cancel", t.state === "queued" ? "Take it off the queue" : "The agent keeps running: stop it from its own page", act("cancel", "Canceled")));
    else rows.append(row("retry", "Run it again", "Back onto the queue", act("retry", "Queued again")));
    rows.append(row("trash", "Delete", "Remove it from the board", act("delete", "Deleted"), "red"));
  }
  sheet([$("h2", "", t.title), $("div", "prompt-text", t.prompt), facts, rows]);
}
function showTasks() {
  homeBar("#tasks");
  const tasks = (info && info.tasks) || [];
  const sig = JSON.stringify([tasks, !info, info && info.level]);
  if (sigs.tasks === sig && main.dataset.view === "tasks") return;
  sigs.tasks = sig;
  const nodes = [], fab = Object.assign($("a", "fab up"), {href: "#task", onclick: () => { startFolder = ""; startTo = ""; }});
  fab.append(icon("plus"), "New task");
  if (!info) nodes.push($("div", "skel short"), $("div", "skel"), $("div", "skel"));
  else if (!tasks.length) {
    const empty = $("div", "empty"), art = $("div", "art");
    art.append(icon("tasks"));
    empty.append(art, $("h2", "", "No tasks yet"), $("p", "", "Queue work for your agents. Each task starts when its turn comes, can wait for another task, and can be checked by a command before it counts as done."));
    if (info.launch) {
      const start = Object.assign($("a", "btn primary"), {href: "#task", onclick: () => { startFolder = ""; startTo = ""; }});
      start.append(icon("plus"), "Add a task");
      empty.append(start);
    }
    nodes.push(empty);
  } else {
    const groups = [["Running", t => ["starting", "running", "checking"].includes(t.state)], ["Queued", t => t.state === "queued"],
                    ["Finished", t => ["done", "failed", "canceled"].includes(t.state)]];
    for (const [name, test] of groups) {
      let list = tasks.filter(test);
      if (!list.length) continue;
      if (name === "Finished") list = list.sort((a, b) => (b.ended || 0) - (a.ended || 0)).slice(0, 20);
      const h = $("h2", "sec", name);
      h.append($("span", "count", list.length));
      nodes.push(h);
      for (const t of list) {
        const card = button("card task " + t.state, null, () => taskSheet(t)), head = $("div", "task-head"), text = $("div", "grow"), st = $("span", "tstate");
        st.append(icon(TASK_ICON[t.state]));
        text.append($("div", "title", t.title), $("div", "meta", [t.agent, t.project, t.check && "check: " + t.check].filter(Boolean).join(" · ")));
        if (t.note) text.append($("div", "note", t.note));
        head.append(st, text, $("span", "when", ago(t.ended || t.started || t.made)));
        card.append(head);
        nodes.push(card);
      }
    }
    if (info.launch) nodes.push($("div", "spacer"), fab);
  }
  mount("tasks", nodes);
}

function openSettings() {
  if (!info) return;
  const device = $("div", "device"), pi = $("span", "pi"), who = $("div", "grow");
  pi.append(icon("phone"));
  who.append($("b", "", info.device), $("span", "", LEVEL[info.level] || info.level));
  device.append(pi, who);
  const rows = $("div", "rows");
  const row = (ic, title, detail, onclick, end, cls) => {
    const r = onclick ? button("rowbtn" + (cls ? " " + cls : ""), null, onclick) : $("div", "rowbtn");
    const t = $("span", "grow", title);
    if (detail) t.append($("small", "", detail));
    r.append(icon(ic), t, ...(end ? [end] : []));
    return r;
  };
  rows.append(row("monitor", info.host, location.host));
  if (secure && window.Notification && navigator.serviceWorker) {
    const on = () => localStorage.alerts === "on" && Notification.permission === "granted";
    const toggle = $("span", "switch" + (on() ? " on" : ""));
    rows.append(row("bell", "Alerts", "When an agent needs you or is done", async () => {
      if (on()) localStorage.alerts = "off";
      else if (await Notification.requestPermission() === "granted") localStorage.alerts = "on";
      else say("Alerts are blocked for this app in the phone's settings.", true);
      toggle.classList.toggle("on", on());
    }, toggle));
  } else if (!secure) {
    rows.append(row("bell", "Alerts", info.app ? "Open the app to turn alerts on." : "Alerts need the app address."));
  }
  if (info.level === "launch" && info.settings) {
    const st = info.settings, set = async change => {
      try { await api("settings", change); Object.assign(st, change); openSettings(); } catch (e) { say(e.message, true); }
    };
    const choices = ["auto", "off", ...st.reviewers];
    rows.append(row("branch", "Own worktree for new agents", "Each works on a branch of its own, merged when you say so",
                    () => set({worktrees: !st.worktrees}), $("span", "switch" + (st.worktrees ? " on" : ""))));
    rows.append(row("spark", "Second opinion", st.review === "off" ? "Off" : st.review === "auto" ? "Another model reviews finished work"
                    : st.review + " reviews finished work", () => set({review: choices[(choices.indexOf(st.review) + 1) % choices.length]}),
                    $("span", "when", st.review)));
    rows.append(row("tasks", "Tasks at once", "How many queued tasks run side by side", () => set({parallel: st.parallel % 5 + 1}), $("span", "when", st.parallel)));
  }
  if (installer) rows.append(row("download", "Install the app", "Adds plexonator to your home screen", () => { installer.prompt(); installer = null; closeSheet(); }));
  if (info.app && !secure) rows.append(row("open", "Open the app", "Pairs it for you", handoff, icon("right", "chev")));
  rows.append(row("logout", "Forget this phone", "You will need a new code to come back", async () => {
    if (!await confirmSheet("Forget this phone?", "It stops seeing your agents. To come back, pair it again with a new code from the computer.", "Forget", true)) return;
    await api("unpair", {}).catch(() => {});
    paired = false;
    route();
  }, null, "red"));
  const parts = [$("h2", "", "Settings"), device, rows];
  if (!info.app && !secure) {
    const fine = $("p", "fine", "For the installable app with alerts, run this once on " + info.machine + ": ");
    fine.append($("code", "", "sudo tailscale set --operator=" + info.user));
    parts.push(fine);
  }
  sheet(parts);
}

// ── one agent: chat, terminal and details tabs, and the dock ──
const TOOL_ICON = [[/^(bash|shell|exec|local_shell|run|command)/i, "terminal"], [/^(edit|write|multiedit|apply_patch|notebookedit|update|create)/i, "edit"],
                   [/^(read|view|cat|open)/i, "file"], [/^(grep|glob|search|find|ls|list)/i, "search"], [/^web/i, "globe"],
                   [/^todo/i, "list"], [/^(task|agent)/i, "layers"]];

function tool(text) {
  const cut = text.indexOf(" "), name = cut < 0 ? text : text.slice(0, cut), arg = cut < 0 ? "" : text.slice(cut + 1);
  const box = $(arg ? "details" : "div", "tool"), row = $(arg ? "summary" : "div", "tool-row"), ti = $("span", "ti");
  ti.append(icon((TOOL_ICON.find(([re]) => re.test(name)) || [0, "tool"])[1]));
  row.append(ti, $("span", "tn", name), $("span", "ta", arg));
  box.append(row);
  if (arg) {
    const full = $("div", "full");
    full.append($("pre", "", arg), copyButton(arg));
    row.append(icon("right", "chev"));
    box.append(full);
  }
  return box;
}

function run(tools) {  // a run of tool calls is one row; tap it for each step
  const box = $("details", "tool run"), row = $("summary", "tool-row"), ti = $("span", "ti"), body = $("div", "run-body");
  ti.append(icon("layers"));
  row.append(ti, $("span", "tn", tools.length + " steps"), $("span", "ta", tools[tools.length - 1].text), icon("right", "chev"));
  body.append(...tools.map(t => tool(t.text)));
  box.append(row, body);
  return box;
}

function bubble(m) {
  if (m.role === "you") return $("div", "msg you", m.text);
  const b = $("div", "msg bot");
  b.append(...markdown(m.text));
  if (m.text.length > 160 || m.text.includes("\n")) {
    const actions = $("div", "msg-actions");
    actions.append(copyButton(m.text));
    b.append(actions);
  }
  return b;
}

// ── one agent's menu: rename, stop ──
function agentMenu(a) {
  const rows = $("div", "rows");
  const row = (ic, label, detail, onclick, cls) => {
    const r = button("rowbtn" + (cls ? " " + cls : ""), null, onclick), t = $("span", "grow", label);
    t.append($("small", "", detail));
    r.append(icon(ic), t);
    return r;
  };
  rows.append(row("edit", "Rename", a.named ? "Named by you" : "Named automatically from what you asked last", () => renameSheet(a)));
  if (info.level === "launch" && a.key) rows.append(row("tasks", "Queue a task for it", "Typed into it when it is free", () => { closeSheet(); startTo = a.key; location.hash = "#task"; }));
  if (info.level === "launch") rows.append(row("close", "Stop agent", "Ends " + a.name + (a.where && a.where.startsWith("tmux") ? " and closes its pane" : ""), () => stopAgent(a), "red"));
  sheet([$("h2", "", a.title || a.project), $("p", "sheet-text", a.folder), rows]);
}
function renameSheet(a) {
  const input = Object.assign($("input", "text"), {value: a.named ? a.title : "", placeholder: a.title || "Name", maxLength: 60,
    enterKeyHint: "done", ariaLabel: "Name", autocapitalize: "sentences"});
  const save = async name => {
    try {
      await api("agents/" + encodeURIComponent(a.id) + "/name", {name});
      closeSheet();
      say(name ? "Renamed" : "Named automatically again");
      tick();
    } catch (e) { say(e.message, true); }
  };
  const form = Object.assign($("form"), {onsubmit: e => { e.preventDefault(); save(input.value.trim()); }});
  form.append(input);
  sheet([$("h2", "", "Rename agent"), $("p", "sheet-text", "Shown on the phone and on the computer. Leave it empty to name it automatically."),
         form, button("btn block primary", "Save", () => save(input.value.trim())),
         ...(a.named ? [button("btn block", "Name automatically", () => save(""))] : [])]);
  setTimeout(() => input.focus(), 50);
}
async function stopAgent(a) {
  const where = a.where && a.where.startsWith("tmux") ? " and closes its tmux pane" : "";
  if (!await confirmSheet("Stop " + (a.title || a.project) + "?",
      "This ends " + a.name + where + ". Unsaved work in progress is lost; the conversation stays on disk, so you can resume it later.",
      "Stop agent", true)) return;
  try {
    await api("agents/" + encodeURIComponent(a.id) + "/stop", {});
    say("Stopped");
    location.hash = "#";
  } catch (e) { say(e.message, true); }
}

function showAgent(id) {
  let current = null, tab = "chat", sig = "", infoSig = "", sent = [], changes = null, changesAt = 0, changesSig = "";
  const msgs = $("div", "msgs"), jump = button("jump", null, () => toBottom());
  jump.append(icon("arrowDown"));
  jump.ariaLabel = "Latest messages";
  jump.hidden = true;

  // header: back, agent, name and state; tabs below
  const face = $("span"), title = $("h1"), sub = $("div", "subtitle"), tabs = $("div", "tabs"), tabButtons = {};
  for (const [k, label, ic] of [["chat", "Chat", "chat"], ["term", "Terminal", "terminal"], ["diff", "Changes", "diff"], ["info", "Details", "info"]]) {
    const b = button("tab", null, () => {
      if (tab === k) return;
      tab = k;
      sig = infoSig = changesSig = "";
      draw(true);
      main.scrollTop = k === "chat" ? main.scrollHeight : 0;
    });
    b.append(icon(ic), $("span", "", label));
    b.setAttribute("role", "tab");
    tabButtons[k] = b;
    tabs.append(b);
  }
  tabs.setAttribute("role", "tablist");
  tabs.classList.add("four");
  const more = iconButton("more", "Agent menu", () => current && agentMenu(current));
  more.hidden = true;
  appbar([iconLink("back", "Back", "#"), face], [title, sub], [more], tabs);

  // the dock
  const ask = $("div", "ask"), askHead = $("div", "ask-head"), askText = $("p", "ask-text");
  askHead.append(icon("alert"), $("span", "", "Waiting for your answer"));
  const askMore = $("div", "ask-body"), stuckBox = $("div", "stuckbox");
  let askSig = "", stuckSig = "";
  const yes = button("btn approve", "Approve", () => key("enter", "Approved"));
  const no = button("btn deny", "Deny", () => key("escape", "Denied"));
  const up = button("key", null, () => key("up")), down = button("key", null, () => key("down"));
  up.append(icon("up")); down.append(icon("down"));
  up.ariaLabel = "Previous option"; down.ariaLabel = "Next option";
  const answer = $("div", "row"), pick = $("div", "pick");
  answer.append(no, yes);
  pick.append($("span", "grow", "Approve takes the highlighted option"), up, down);
  ask.append(askHead, askText, askMore, answer, pick);

  const keys = $("div", "keys"), keyButtons = [];
  for (const [k, label, ic] of [["up", "", "up"], ["down", "", "down"], ["enter", "Enter", "enter"], ["escape", "Esc", null]]) {
    const b = button("key", null, () => key(k));
    if (ic) b.append(icon(ic));
    if (label) b.append(label);
    b.ariaLabel = label || (k === "up" ? "Up" : "Down");
    keyButtons.push(b);
    keys.append(b);
  }
  const box = $("textarea"), send = button("send", null, submit), field = $("div", "field"), composer = $("div", "composer");
  send.append(icon("send"));
  send.ariaLabel = "Send";
  send.disabled = true;
  Object.assign(box, {rows: 1, placeholder: "Message", enterKeyHint: "send", ariaLabel: "Message"});
  field.append(box, send);
  const stop = iconButton("stop", "Interrupt", () => key("escape"), "stop");
  composer.append(stop, field);
  const ro = $("div", "ro");
  const grow = () => { box.style.height = "auto"; box.style.height = box.scrollHeight + "px"; send.disabled = !box.value.trim(); setDock(); };
  box.oninput = grow;
  box.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(); } };  // replies are one line

  // the terminal tab
  const term = $("div", "term"), termHead = $("div", "term-head"), termWhere = $("span", "grow"), screen = $("pre", "screen");
  termHead.append($("i", "live"), termWhere, copyButton(() => screen.textContent));
  term.append(termHead, screen);

  function nearBottom() { return main.scrollHeight - main.scrollTop - main.clientHeight < 80; }
  function toBottom() { main.scrollTop = main.scrollHeight; jump.hidden = true; }
  main.onscroll = () => { jump.hidden = tab !== "chat" || nearBottom(); };

  async function post(path, body, done) {
    const all = [yes, no, up, down, send, stop, ...keyButtons];
    for (const b of all) b.disabled = true;
    try {
      await api("agents/" + encodeURIComponent(id) + "/" + path, body);
      if (done) say(done);
      return true;
    } catch (e) {
      say(e.message, true);
      return false;
    } finally {
      for (const b of all) b.disabled = false;
      send.disabled = !box.value.trim();
      tick();
    }
  }
  async function key(name, done) {
    if (name === "escape" && current.state === "working" && !done
        && !await confirmSheet("Interrupt the agent?", "This presses Esc in its terminal and stops what it is doing.", "Interrupt", true)) return;
    if (navigator.vibrate) navigator.vibrate(12);
    post("key", {key: name, asked: current.asked}, done);
  }
  async function submit() {
    const text = box.value.replace(/\s*\n\s*/g, " ").trim();
    if (!text) return;
    box.value = "";
    grow();
    sent.push({text, at: Date.now()});
    if (tab !== "chat") tab = "chat";
    draw(true);
    if (!await post("reply", {text})) { sent = sent.filter(s => s.text !== text); box.value = text; grow(); draw(true); }
  }

  function speaker(a) {
    const s = $("div", "speaker");
    s.append(avatar(a.name, "xs"), a.sub || a.name);
    return s;
  }
  function fold(chat, a) {
    const out = [];
    let last = null;
    for (let i = 0; i < chat.length;) {
      const m = chat[i];
      const role = m.role === "you" ? "you" : "agent";
      if (role === "agent" && last !== "agent") out.push(speaker(a));
      last = role;
      if (m.role !== "tool") { out.push(bubble(m)); i++; continue; }
      let j = i;
      while (j < chat.length && chat[j].role === "tool") j++;
      out.push(j - i === 1 ? tool(m.text) : run(chat.slice(i, j)));
      i = j;
    }
    return out;
  }

  function drawChat(a, force) {
    const chat = a.chat || [];
    if (main.firstChild !== msgs) { main.replaceChildren(msgs, jump); force = true; }
    const s = JSON.stringify([chat.length, chat.slice(-3), sent.map(x => x.text), a.state]);
    const selecting = !force && String(getSelection()).length && msgs.contains(getSelection().anchorNode);
    if ((s === sig && !force) || selecting) return;
    sig = s;
    const stick = force || nearBottom() || !msgs.childElementCount;
    const opened = [...msgs.querySelectorAll("details")].map((d, n) => d.open && n).filter(n => n !== false);
    const nodes = chat.length ? fold(chat, a) : [$("p", "start", a.sub ? "No messages yet" : "No conversation in this agent's log yet")];
    if (chat.length >= 80) nodes.unshift($("p", "start", "Showing the latest messages"));
    for (const p of sent) nodes.push($("div", "msg you pending", p.text), $("span", "sending", "Sending…"));
    if (a.state === "working") {
      const t = $("div", "typing"), dots = $("span", "dots");
      dots.append($("i"), $("i"), $("i"));
      t.append(dots, (a.sub || a.name) + " is working");
      nodes.push(t);
    }
    msgs.replaceChildren(...nodes);
    msgs.querySelectorAll("details").forEach((d, n) => { d.open = opened.includes(n); });
    if (stick) requestAnimationFrame(toBottom); else jump.hidden = false;
  }

  function drawTerm(a) {
    if (main.firstChild !== term) main.replaceChildren(term);
    termWhere.textContent = a.where ? "Live · " + a.where : "Live";
    const text = (a.screen || "").replace(/\s+$/, "");
    if (screen.textContent === text) return;
    screen.textContent = text || "This agent's terminal can't be read.";
    // fit the widest line to the screen, down to a readable size; wider panes scroll sideways
    const cols = Math.max(40, ...screen.textContent.split("\n").map(l => l.trimEnd().length));
    const width = main.clientWidth - 32 - 26;
    screen.style.fontSize = Math.max(8.5, Math.min(12.5, width / (cols * 0.602))).toFixed(2) + "px";
  }

  function drawInfo(a) {
    const s = JSON.stringify([a.state, a.title, a.model, a.ctx, a.tokens, a.folder, a.where, a.branch, a.clash, a.shared, ago(a.active), ago(a.started)]);
    if (s === infoSig && main.firstChild && main.firstChild.className === "group") return;
    infoSig = s;
    const nodes = [];
    const group = (name, rows) => {
      rows = rows.filter(r => r[1] != null && r[1] !== "");
      if (!rows.length) return;
      const g = $("div", "group");
      g.append($("h3", "", name));
      for (const [k, v, cls] of rows) {
        const r = $("div", "kv" + (cls === "alert" ? " alert" : ""));
        const value = v instanceof Node ? v : $("span", "", v);
        value.classList.add("v");
        if (cls === "mono") value.classList.add("mono");
        r.append($("span", "k", k), value);
        if (cls === "copy") r.append(copyButton(a.folder, ""));
        g.append(r);
      }
      nodes.push(g);
    };
    let ctx = null;
    if (a.ctx != null) { ctx = $("div"); ctx.append(a.ctx + "% used", meter(a.ctx, "bar")); }
    group("Status", [["State", WORD[a.state]], ["Task", a.title], ["Last active", since(a.active)], ["Started", since(a.started)]]);
    group("Session", [["Agent", a.sub ? a.sub + " (subagent of " + a.name + ")" : a.name], ["Model", a.model, "mono"], ["Context", ctx],
                      ["Tokens", a.tokens == null ? null : human(a.tokens)]]);
    group("Where", [["Folder", a.folder, "copy"], ["Pane", a.where, "mono"], ["Branch", a.branch, "mono"]]);
    group("Other agents", [...a.clash.map(t => ["Same files", t, "alert"]), ...a.shared.map(t => ["Same folder", t])]);
    if (info && info.launch) {
      const more = Object.assign($("a", "btn block details-end"), {href: "#new", onclick: () => { startFolder = a.folder; }});
      more.append(icon("plus"), "New agent in this folder");
      nodes.push(more);
    }
    const scroll = main.scrollTop;
    main.replaceChildren(...nodes);
    main.scrollTop = scroll;
  }

  // ── what it changed: the diff, the second opinion on it, and what to do with the work ──
  const act = async (path, body, working) => {
    if (working) say(working);
    try { say((await api("agents/" + encodeURIComponent(id) + "/" + path, body || {})).message); } catch (e) { say(e.message, true); }
    changesAt = 0;
    tick();
  };
  function commentSheet(file, line) {
    const n = line[2] || line[1], box = Object.assign($("textarea", "bigfield"), {placeholder: "What should change here?", rows: 3});
    const go = button("btn block primary", "Send to " + current.name, async () => {
      const text = box.value.replace(/\s+/g, " ").trim();
      if (!text) return;
      closeSheet();
      if (await post("reply", {text: "About " + file.path + " line " + n + " (`" + line[3].trim().slice(0, 160) + "`): " + text})) say("Sent to the agent");
    });
    sheet([$("h2", "", file.path + ":" + n), $("pre", "quote", line[3]), box, go]);
    box.focus();
  }
  function finishSheet(c) {
    const rows = $("div", "rows"), row = (ic, label, detail, onclick, cls) => {
      const r = button("rowbtn" + (cls ? " " + cls : ""), null, () => { closeSheet(); onclick(); }), t = $("span", "grow", label);
      t.append($("small", "", detail));
      r.append(icon(ic), t);
      rows.append(r);
    };
    row("merge", "Merge into " + c.base, "The agent keeps running in its worktree", () => act("merge", {}, "Merging…"));
    row("check", "Merge and finish", "Merges, stops the agent and removes its worktree", () => act("merge", {close: true}, "Merging…"));
    row("open", "Open a pull request", "Pushes " + c.branch + " and opens it on GitHub", () => act("pr", {}, "Pushing…"));
    row("trash", "Throw the work away", "Stops the agent and deletes its worktree and branch", async () => {
      if (await confirmSheet("Throw this work away?", "Every change on " + c.branch + " is deleted, and the agent is stopped. This cannot be undone.", "Throw away", true)) act("discard");
    }, "red");
    sheet([$("h2", "", "Finish this work"), $("p", "sheet-text", c.branch + " → " + c.base), rows]);
  }
  function drawChanges(a) {
    if (Date.now() - changesAt > 5000) {
      changesAt = Date.now();
      api("agents/" + encodeURIComponent(id) + "/changes").then(c => { changes = c; if (tab === "diff" && view && view.id === id) draw(); }).catch(() => {});
    }
    const c = changes, full = info && info.level === "launch", can = a.control && info && info.level !== "view";
    const s = JSON.stringify([c, full, can]);
    if (s === changesSig && main.dataset.view === "diff") return;
    changesSig = s;
    main.dataset.view = "diff";
    const opened = new Set([...main.querySelectorAll("details.file")].filter(d => d.open).map(d => d.dataset.path));
    const first = !main.querySelector("details.file");
    const nodes = [];
    if (!c) nodes.push($("div", "skel short"), $("div", "skel"), $("div", "skel"));
    else if (!c.files.length) {
      const empty = $("div", "empty"), art = $("div", "art");
      art.append(icon("diff"));
      empty.append(art, $("h2", "", "No changes"), $("p", "", c.none || (c.worktree ? "This agent's branch is the same as " + c.base + "." : "Nothing is changed in this folder since its last commit.")));
      nodes.push(empty);
    } else {
      const sum = $("div", "sum");
      if (c.worktree) sum.append($("span", "mono", c.branch), $("span", "to", "→"), $("span", "mono", c.base));
      else sum.append($("span", "", "Uncommitted changes" + (c.branch ? " on " : "")), $("span", "mono", c.branch || ""));
      sum.append($("span", "grow"), $("span", "plus", "+" + c.add), $("span", "minus", "−" + c.del));
      nodes.push(sum);
      const r = c.review;
      if (r || (full && c.reviewer)) {
        const box = $("div", "opinion"), head = $("div", "opinion-head");
        head.append(icon("spark"), "Second opinion" + (r ? " · " + r.by : ""));
        if (r && r.state === "done") head.append($("span", "when", r.stale ? "before the latest changes" : ago(r.at) === "now" ? "just now" : ago(r.at) + " ago"));
        box.append(head);
        if (!r) box.append($("p", "ask-note", c.reviewer + " can read this diff and report real problems."));
        else if (r.state === "running") { const t = $("p", "ask-note"); t.append($("span", "spin"), " " + r.by + " is reading the diff…"); box.append(t); }
        else if (r.state === "failed") box.append($("p", "ask-note", r.by + " gave no answer."));
        else { const m = $("div", "msg bot"); m.append(...markdown(r.text)); box.append(m); }
        const row = $("div", "q-actions");
        if (full && c.reviewer && (!r || r.state !== "running")) row.append(button("btn", r ? "Ask again" : "Ask " + c.reviewer, () => act("review", {}, "Asking…")));
        if (can && r && r.state === "done" && !/^no problems found/i.test(r.text.trim()))
          row.append(button("btn primary", "Send to agent", async () => {
            if (await post("reply", {text: "A second opinion (" + r.by + ") on your changes found these. Fix the ones that are real and say which you skipped: " + r.text.replace(/\s+/g, " ")})) say("Sent to the agent");
          }));
        if (row.childElementCount) box.append(row);
        nodes.push(box);
      }
      if (can) nodes.push($("p", "hint", "Tap a line to tell the agent what to change there."));
      if (!can) nodes.push($("div"));
      nodes.at(-1).style.marginTop = "14px";
      for (const f of c.files) {
        const d = $("details", "file"), top = $("summary"), body = $("div", "hunks");
        d.dataset.path = f.path;
        d.open = first ? c.files.length <= 3 : opened.has(f.path);
        top.append($("span", "grow", f.path), ...(f.status !== "changed" ? [$("span", "st", f.status)] : []), $("span", "plus", "+" + f.add), $("span", "minus", "−" + f.del));
        for (const h of f.hunks) {
          if (h.head) body.append($("div", "hunk-head", h.head));
          for (const l of h.lines) {
            const row = $("div", "dl " + (l[0] === "+" ? "add" : l[0] === "-" ? "del" : "ctx"));
            row.append($("span", "n", l[2] || l[1]), $("span", "t", l[3]));
            if (can) row.onclick = () => { if (!String(getSelection())) commentSheet(f, l); };
            body.append(row);
          }
        }
        if (!f.hunks.length) body.append($("p", "none", f.status === "binary" ? "A binary file" : "No lines to show"));
        d.append(top, body);
        nodes.push(d);
      }
      if (c.cut) nodes.push($("p", "none", "The diff is long: the rest is left out here."));
      if (full && c.worktree) {
        const end = $("div", "finish"), go = button("btn primary", null, () => finishSheet(c));
        go.append(icon("merge"), "Merge or finish…");
        end.append(go);
        nodes.push(end);
      }
    }
    const scroll = main.scrollTop;
    main.replaceChildren(...nodes);
    main.scrollTop = scroll;
  }

  function draw(force) {
    const a = current;
    if (!a) return;
    if (tab !== "diff") delete main.dataset.view;
    for (const k in tabButtons) { tabButtons[k].classList.toggle("on", k === tab); tabButtons[k].ariaSelected = String(k === tab); }
    const can = a.control && info && info.level !== "view";
    // a sent message shows until the log has it (or a minute passes)
    const said = (a.chat || []).filter(m => m.role === "you").slice(-5).map(m => m.text);
    sent = sent.filter(s => !said.includes(s.text) && Date.now() - s.at < 60000);
    if (tab === "chat") drawChat(a, force);
    else { jump.hidden = true; if (tab === "term") drawTerm(a); else if (tab === "diff") drawChanges(a); else drawInfo(a); }
    askText.textContent = a.message || "The agent is asking something. The Terminal tab shows its options.";
    askText.hidden = !!(a.ask && a.ask.tool);
    const full = info && info.level === "launch", as = JSON.stringify([a.ask, a.asked, full]);
    if (as !== askSig) {
      askSig = as;
      askMore.replaceChildren(...(a.ask && a.ask.tool ? askBody(a) : []));
      if (full && a.ask && a.ask.can_always) askMore.append(button("link", "Always allow " + a.ask.label + " here", () => always(a)));
      askMore.hidden = !askMore.childElementCount;
      if (askMore.lastChild && askMore.lastChild.tagName === "BUTTON") askMore.lastChild.style.cssText = "display:block;margin:10px 0 0;padding:0";
    }
    const ss = JSON.stringify([a.stuck, full]);
    if (ss !== stuckSig) {
      stuckSig = ss;
      const w = $("div", "warn stuck"), fixes = $("div", "fixes");
      if (a.stuck) {
        w.append(icon("zap"), $("span", "", a.stuck.text));
        for (const f of a.stuck.fixes) if (f.id !== "restart" || full) fixes.append(button("chip", f.label, () => doFix(a, f)));
      }
      stuckBox.replaceChildren(w, fixes);
    }
    ro.replaceChildren(icon("lock"), $("span", "", a.sub ? "Subagents take instructions from their main agent." : !a.control
      ? "plexonator can't type into this agent's pane." : "This phone can only watch. Pair it with plexonator --pair=reply to write."));
    stop.hidden = a.state !== "working";
    const parts = [];
    if (can && a.state === "needs" && (tab === "chat" || tab === "term")) parts.push(ask);
    else if (can && a.stuck && tab === "chat") parts.push(stuckBox);
    if (can && tab === "term") parts.push(keys);
    parts.push(can ? composer : ro);
    if (dock.childNodes.length !== parts.length || parts.some((p, i) => dock.childNodes[i] !== p)) dock.replaceChildren(...parts);
    setDock();
  }

  const loading = $("div", "msgs");
  loading.append($("div", "skel line"), $("div", "skel"), $("div", "skel short"));
  main.replaceChildren(loading);
  dock.replaceChildren();
  setDock(0);
  return {id, update(a) {
    current = a;
    markSeen(a);
    face.replaceChildren(avatar(a.name, "md", a.state));
    title.textContent = a.sub || a.title || a.project;
    sub.replaceChildren($("span", "", [WORD[a.state], a.sub ? a.title : a.title ? a.project : a.name].filter(Boolean).join(" · ")));
    more.hidden = !!a.sub || !info || info.level === "view";
    box.placeholder = "Message " + (a.sub || a.name);
    draw();
  }, gone(message) {
    const empty = $("div", "empty"), art = $("div", "art"), back = Object.assign($("a", "btn primary"), {href: "#"});
    art.append(icon("bot"));
    back.append("Back to agents");
    empty.append(art, $("h2", "", "This agent has stopped"), $("p", "", message), back);
    main.replaceChildren(empty);
    dock.replaceChildren();
    setDock(0);
  }};
}

// ── starting an agent now, or queueing a task for later: one form ──
function showCompose(mode) {
  const options = (info && info.launch) || {agents: [], recent: [], home: "~"}, st = (info && info.settings) || {worktrees: true};
  let agent = options.agents[0], folder = "", repo = false, own = st.worktrees, to = mode === "task" ? startTo : "";
  const after = new Set(), tabs = $("div", "tabs"), tabButtons = {};
  for (const [k, text, ic] of [["new", "Start now", "play"], ["task", "Add to queue", "tasks"]]) {
    const b = button("tab", null, () => { if (mode !== k) { mode = k; history.replaceState(null, "", "#" + k); layout(); } });
    b.append(icon(ic), $("span", "", text));
    tabButtons[k] = b;
    tabs.append(b);
  }
  const heading = $("h1"), back = iconLink("close", "Cancel", "#");
  appbar([back], [heading, $("div", "subtitle", info ? "On " + info.host : "")], [], tabs);
  const prompt = Object.assign($("textarea", "bigfield"), {ariaLabel: "What should it do?", rows: 4});
  const agents = $("div", "opts"), recent = $("div", "chips"), dirs = $("div", "rows"), path = $("span", "p");
  const parent = iconButton("parent", "Parent folder", null), where = $("div", "pathcard");
  where.append(icon("folder", "accent"), path, parent);
  const tree = button("optrow", null, () => { own = !own; treeSwitch.classList.toggle("on", own); tree.ariaPressed = String(own); });
  const treeSwitch = $("span", "switch" + (own ? " on" : "")), treeText = $("span", "grow");
  treeText.append($("b", "", "Its own worktree"), $("span", "", "Works on a branch of its own. You review and merge it when it is done."));
  tree.append(icon("branch"), treeText, treeSwitch);
  tree.ariaPressed = String(own);
  const give = $("div", "chips"), afterBox = $("div", "chips wrap");
  const check = Object.assign($("input", "textin"), {placeholder: "npm test", ariaLabel: "Check command", autocapitalize: "off", autocomplete: "off", spellcheck: false});
  const checks = $("div", "chips wrap");
  checks.style.marginTop = "8px";
  const go = button("btn primary block", null, submit);
  const label = () => {
    const name = folder.replace(/\/$/, "").split("/").pop() || folder, target = mode === "task" && to;
    if (mode === "task") go.replaceChildren(icon("plus"), "Add to queue");
    else go.replaceChildren("Start " + (agent || "agent"), ...(folder ? [$("span", "sub", "in " + name)] : []));
    go.disabled = (mode === "task" && !prompt.value.trim()) || (!target && (!agent || !folder));
  };
  prompt.oninput = () => { prompt.style.height = "auto"; prompt.style.height = Math.max(108, prompt.scrollHeight + 2) + "px"; label(); };
  for (const name of options.agents) {
    const opt = button("opt" + (name === agent ? " on" : ""), null, () => {
      agent = name;
      for (const o of agents.children) { o.classList.toggle("on", o === opt); o.ariaPressed = String(o === opt); }
      label();
    });
    opt.ariaPressed = String(name === agent);
    opt.append(avatar(name, "sm"), name);
    agents.append(opt);
  }
  const pick = (box, chip, on) => { chip.classList.toggle("on", on); chip.ariaPressed = String(on); return chip; };
  const giveChip = (key, node) => {
    const chip = button("chip", null, () => { to = key; for (const c of give.children) pick(give, c, c === chip); layout(); });
    chip.append(...node);
    give.append(pick(give, chip, to === key));
  };
  giveChip("", [icon("plus"), "A new agent"]);
  for (const a of (info ? info.agents : []).filter(a => !a.sub && a.key && a.control))
    giveChip(a.key, [avatar(a.name, "xs"), (a.title || a.project).slice(0, 28)]);
  if (to && ![...give.children].some(c => c.classList.contains("on"))) { to = ""; pick(give, give.firstChild, true); }
  for (const t of ((info && info.tasks) || []).filter(t => ["queued", "starting", "running", "checking"].includes(t.state))) {
    const chip = button("chip", t.title.slice(0, 32), () => { after.has(t.id) ? after.delete(t.id) : after.add(t.id); pick(afterBox, chip, after.has(t.id)); });
    afterBox.append(pick(afterBox, chip, false));
  }
  async function browse(dest, fallback = true) {
    dirs.classList.add("loading");
    try {
      const d = await api("folders", {path: dest});
      folder = d.path;
      repo = d.repo;
      path.textContent = home(d.path);
      parent.disabled = !d.parent;
      parent.onclick = () => browse(d.parent);
      dirs.replaceChildren(...(d.dirs.length ? d.dirs.map(name => {
        const r = button("rowbtn", null, () => browse(d.path.replace(/\/$/, "") + "/" + name));
        r.append(icon("folder", "accent"), $("span", "grow", name), icon("right", "chev"));
        return r;
      }) : [$("p", "none", "No folders in here")]));
      for (const c of recent.children) c.classList.toggle("on", c.title === d.path);
      checks.replaceChildren(...(d.checks || []).map(text => button("chip", text, () => { check.value = check.value === text ? "" : text; })));
      layout();
    } catch (e) {
      say(e.message, true);
      if (fallback) browse(options.home, false);  // a folder that is gone: start from home instead
    } finally {
      dirs.classList.remove("loading");
    }
  }
  for (const f of options.recent) {
    const chip = button("chip", null, () => browse(f));
    chip.title = f;
    chip.append(icon("folder"), f.split("/").pop() || f);
    recent.append(chip);
  }
  const title = text => $("div", "label", text);
  function layout() {  // the fields this mode needs, in the order you fill them
    const task = mode === "task", target = task && to, keep = main.scrollTop;
    heading.textContent = task ? "New task" : "New agent";
    back.href = task ? "#tasks" : "#";
    for (const k in tabButtons) tabButtons[k].classList.toggle("on", k === mode);
    prompt.placeholder = task ? "What should be done? Say it or type it." : "What should it do? (optional)";
    const nodes = [...(options.agents.length ? [] : [$("p", "warn", "None of the agents in this computer's settings is installed.")]), prompt];
    if (task && give.childElementCount > 1) nodes.push(title("Give it to"), give);
    if (!target) nodes.push(title("Agent"), agents);
    if (task && afterBox.childElementCount) nodes.push(title("Start after"), afterBox);
    if (task) nodes.push(title("Done when this passes (optional)"), check, checks);
    if (!target) {
      if (options.recent.length) nodes.push(title("Where your agents work"), recent);
      nodes.push(title("Folder"), where, ...(repo ? [tree] : []), dirs);
    }
    nodes.push($("div", "spacer"));
    main.replaceChildren(...nodes);
    main.scrollTop = keep;
    label();
  }
  async function submit() {
    if (go.disabled) return;
    const task = mode === "task", text = prompt.value.trim();
    go.disabled = true;
    go.replaceChildren($("span", "spin"), task ? "Adding" : "Starting " + agent);
    try {
      if (task) {
        await api("tasks", {prompt: text, folder, agent, to, after: [...after], check: check.value.trim(), worktree: own && repo});
        say("Added to the queue");
      } else say((await api("launch", {folder, agent, prompt: text.replace(/\s*\n\s*/g, " "), worktree: own && repo})).message);
      startFolder = startTo = "";
      sigs = {};
      location.hash = task ? "#tasks" : "";
    } catch (e) {
      say(e.message, true);
      label();
    }
  }
  layout();
  browse(startFolder || options.recent[0] || options.home);
  dock.replaceChildren(go);
  setDock();
}

// ── routing and polling ──
function route() {
  view = null;
  main.onscroll = null;
  onSheetClose = null;
  closeSheet();
  const hash = location.hash;
  dock.className = "";
  delete main.dataset.view;
  sigs = {};
  if (!paired) showPair();
  else if (hash.startsWith("#a/")) view = showAgent(decodeURIComponent(hash.slice(3)));
  else if (hash === "#new" || hash === "#task") showCompose(hash.slice(1));
  else showHome();
  enter();
  renderBanner();
  tick();
}

const HOME = {"": showList, "#": showList, "#inbox": showInbox, "#tasks": showTasks};
const showHome = () => (HOME[location.hash] || showList)();
const atHome = () => !view && (location.hash in HOME);
let finished = {}, wasStuck = {};  // agent id -> when it finished (its digest follows a few seconds later); who looked stuck at the last poll
function notice(agents) {
  const now = Object.fromEntries(agents.filter(a => !a.sub).map(a => [a.id, a.state]));
  const alerts = document.hidden && secure && localStorage.alerts === "on" && window.Notification && Notification.permission === "granted";
  const show = (a, title, body) => alerts && navigator.serviceWorker.ready.then(reg => reg.showNotification(title, {body, tag: String(a.id), icon: "/icon-192.png"}));
  const name = a => a.title || a.name + " in " + a.project;
  for (const a of before ? agents.filter(a => !a.sub) : []) {
    const changed = before[a.id] !== a.state, last = (a.news || []).at(-1);
    if (changed && a.state === "needs") {
      if (navigator.vibrate) navigator.vibrate(200);
      show(a, name(a) + " needs you", a.ask && a.ask.tool ? a.ask.tool + ": " + (a.ask.text || "").slice(0, 140) : a.message || a.project);
    }
    if (changed && a.state === "done") finished[a.id] = Date.now();
    // "done" waits for the digest of the turn, at most 15 seconds
    if (finished[a.id] && ((last && last.at * 1000 > finished[a.id] - 8000) || Date.now() - finished[a.id] > 15000 || a.state !== "done")) {
      const fresh = last && last.at * 1000 > finished[a.id] - 8000;
      delete finished[a.id];
      if (a.state === "done") show(a, name(a) + " is done", fresh && last.text ? [last.text, last.tests && "Tests " + last.tests].filter(Boolean).join(" · ") : a.project);
    }
    if (a.stuck && a.state !== "needs" && !wasStuck[a.id]) show(a, name(a) + " looks stuck", a.stuck.text);
  }
  wasStuck = Object.fromEntries(agents.map(a => [a.id, !!a.stuck]));
  before = now;
}

async function tick() {
  clearTimeout(timer);
  if (paired) {
    try {
      info = await api("agents");
      if (failures > 1) say("Connected again");
      failures = 0;
      notice(info.agents);
      if (view) {
        const open = view;
        const data = await api("agents/" + encodeURIComponent(open.id)).catch(e => {
          if (view === open && e.message && !e.network) open.gone(e.message);
          return null;
        });
        if (data && view === open) open.update(data);
      } else if (atHome()) showHome();
    } catch (e) {
      if (e.network) failures++;
      else if (e.message) say(e.message, true);
      if (paired && atHome()) showHome();
    }
    renderBanner();
  }
  timer = setTimeout(tick, document.hidden ? 10000 : failures ? 3000 : 2000);
}

if (secure && navigator.serviceWorker) navigator.serviceWorker.register("/sw.js").catch(() => {});
window.addEventListener("beforeinstallprompt", e => { e.preventDefault(); installer = e; if (paired && atHome()) showHome(); });
window.addEventListener("appinstalled", () => { installer = null; });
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
"display": "standalone", "background_color": "#0f1017", "theme_color": "#0f1017",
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
