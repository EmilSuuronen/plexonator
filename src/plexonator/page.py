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
  t.append($("div", "title", a.title || a.project), $("div", "meta", [a.title ? a.project : a.name, a.where].filter(Boolean).join(" · ")));
  head.append(avatar(a.name, "", a.state), t, $("span", "when", ago(a.active)));
  link.append(head);
  if (a.state === "needs") {
    const n = $("div", "needs-box"), cta = $("span", "cta", "Review");
    cta.append(icon("right"));
    n.append(icon("alert"), $("span", "grow", a.message || "Waiting for your answer"), cta);
    link.append(n);
  }
  const tags = $("div", "tags");
  if (a.ctx != null) { const c = $("span", "tag"); c.append(meter(a.ctx), a.ctx + "% context"); tags.append(c); }
  if (a.tokens != null) tags.append($("span", "tag", human(a.tokens) + " tokens"));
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

function showList() {
  const logo = Object.assign($("img", "logo"), {src: "/icon.svg", alt: ""}), status = $("div", "subtitle");
  status.append($("i", "live" + (failures > 1 || !info ? " off" : "")), $("span", "", !info ? "Connecting…" : failures > 1 ? "Reconnecting…" : info.host));
  const actions = [];
  if (installer) actions.push(iconButton("download", "Install the app", async () => { installer.prompt(); installer = null; showList(); }));
  actions.push(iconButton("more", "Settings", openSettings));
  appbar([logo], [$("h1", "", "plexonator"), status], actions);

  const all = groups(info ? info.agents : []), nodes = [];
  if (info && info.app && !secure) {  // the plain address: send this phone on to the installable app
    const promo = $("div", "promo"), pi = $("span", "pi"), t = $("div", "grow");
    pi.append(icon("phone"));
    t.append($("b", "", "Get the plexonator app"), $("span", "", "Its own icon, full screen, and alerts."));
    promo.append(pi, t, button("btn primary", "Open", handoff));
    nodes.push(promo);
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
      const fab = Object.assign($("a", "fab"), {href: "#new", onclick: () => { startFolder = ""; }});
      fab.append(icon("plus"), "New agent");
      nodes.push($("div", "spacer"), fab);
    }
  }
  const scroll = main.scrollTop;
  main.replaceChildren(...nodes);
  main.scrollTop = scroll;
  dock.replaceChildren();
  setDock(info && info.launch && all.length ? 76 : 0);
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
  let current = null, tab = "chat", sig = "", infoSig = "", sent = [];
  const msgs = $("div", "msgs"), jump = button("jump", null, () => toBottom());
  jump.append(icon("arrowDown"));
  jump.ariaLabel = "Latest messages";
  jump.hidden = true;

  // header: back, agent, name and state; tabs below
  const face = $("span"), title = $("h1"), sub = $("div", "subtitle"), tabs = $("div", "tabs"), tabButtons = {};
  for (const [k, label, ic] of [["chat", "Chat", "chat"], ["term", "Terminal", "terminal"], ["info", "Details", "info"]]) {
    const b = button("tab", null, () => {
      if (tab === k) return;
      tab = k;
      sig = infoSig = "";
      draw(true);
      main.scrollTop = k === "chat" ? main.scrollHeight : 0;
    });
    b.append(icon(ic), $("span", "", label));
    b.setAttribute("role", "tab");
    tabButtons[k] = b;
    tabs.append(b);
  }
  tabs.setAttribute("role", "tablist");
  const more = iconButton("more", "Agent menu", () => current && agentMenu(current));
  more.hidden = true;
  appbar([iconLink("back", "Back", "#"), face], [title, sub], [more], tabs);

  // the dock
  const ask = $("div", "ask"), askHead = $("div", "ask-head"), askText = $("p", "ask-text");
  askHead.append(icon("alert"), $("span", "", "Waiting for your answer"));
  const yes = button("btn approve", "Approve", () => key("enter", "Approved"));
  const no = button("btn deny", "Deny", () => key("escape", "Denied"));
  const up = button("key", null, () => key("up")), down = button("key", null, () => key("down"));
  up.append(icon("up")); down.append(icon("down"));
  up.ariaLabel = "Previous option"; down.ariaLabel = "Next option";
  const answer = $("div", "row"), pick = $("div", "pick");
  answer.append(no, yes);
  pick.append($("span", "grow", "Approve takes the highlighted option"), up, down);
  ask.append(askHead, askText, answer, pick);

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

  function draw(force) {
    const a = current;
    if (!a) return;
    for (const k in tabButtons) { tabButtons[k].classList.toggle("on", k === tab); tabButtons[k].ariaSelected = String(k === tab); }
    const can = a.control && info && info.level !== "view";
    // a sent message shows until the log has it (or a minute passes)
    const said = (a.chat || []).filter(m => m.role === "you").slice(-5).map(m => m.text);
    sent = sent.filter(s => !said.includes(s.text) && Date.now() - s.at < 60000);
    if (tab === "chat") drawChat(a, force);
    else { jump.hidden = true; if (tab === "term") drawTerm(a); else drawInfo(a); }
    askText.textContent = a.message || "The agent is asking something. The Terminal tab shows its options.";
    ro.replaceChildren(icon("lock"), $("span", "", a.sub ? "Subagents take instructions from their main agent." : !a.control
      ? "plexonator can't type into this agent's pane." : "This phone can only watch. Pair it with plexonator --pair=reply to write."));
    stop.hidden = a.state !== "working";
    const parts = [];
    if (can && a.state === "needs") parts.push(ask);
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

// ── starting an agent ──
function showLaunch() {
  const options = (info && info.launch) || {agents: [], recent: [], home: "~"};
  let agent = options.agents[0], folder = "";
  appbar([iconLink("close", "Cancel", "#")], [$("h1", "", "New agent"), $("div", "subtitle", info ? "On " + info.host : "")], []);
  const agents = $("div", "opts"), recent = $("div", "chips"), dirs = $("div", "rows"), path = $("span", "p");
  const parent = iconButton("parent", "Parent folder", null);
  const where = $("div", "pathcard");
  where.append(icon("folder", "accent"), path, parent);
  const go = button("btn primary block", null, start), box = $("textarea"), field = $("div", "field prompt");
  const label = () => {
    const name = folder.replace(/\/$/, "").split("/").pop() || folder;
    go.replaceChildren("Start " + (agent || "agent"), ...(folder ? [$("span", "sub", "in " + name)] : []));
    go.disabled = !agent || !folder;
  };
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
  async function browse(to, fallback = true) {
    dirs.classList.add("loading");
    try {
      const d = await api("folders", {path: to});
      folder = d.path;
      path.textContent = home(d.path);
      parent.disabled = !d.parent;
      parent.onclick = () => browse(d.parent);
      dirs.replaceChildren(...(d.dirs.length ? d.dirs.map(name => {
        const r = button("rowbtn", null, () => browse(d.path.replace(/\/$/, "") + "/" + name));
        r.append(icon("folder", "accent"), $("span", "grow", name), icon("right", "chev"));
        return r;
      }) : [$("p", "none", "No folders in here")]));
      for (const c of recent.children) c.classList.toggle("on", c.title === d.path);
      label();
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
  const heading = text => $("div", "label", text);
  main.replaceChildren(
    ...(options.agents.length ? [] : [$("p", "warn", "None of the agents in this computer's settings is installed.")]),
    heading("Agent"), agents,
    ...(options.recent.length ? [heading("Where your agents work"), recent] : []),
    heading("Folder"), where, dirs, $("div", "spacer"));
  browse(startFolder || options.recent[0] || options.home);

  Object.assign(box, {rows: 1, placeholder: "What should it do? (optional)", enterKeyHint: "go", ariaLabel: "First prompt"});
  box.oninput = () => { box.style.height = "auto"; box.style.height = box.scrollHeight + "px"; setDock(); };
  box.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); start(); } };
  async function start() {
    if (go.disabled) return;
    go.disabled = true;
    go.replaceChildren($("span", "spin"), "Starting " + agent);
    try {
      const r = await api("launch", {folder, agent, prompt: box.value.replace(/\s*\n\s*/g, " ").trim()});
      say(r.message);
      startFolder = "";
      location.hash = "";
    } catch (e) {
      say(e.message, true);
      label();
    }
  }
  field.append(box);
  label();
  dock.replaceChildren(field, go);
  setDock();
}

// ── routing and polling ──
function route() {
  view = null;
  main.onscroll = null;
  onSheetClose = null;
  closeSheet();
  const hash = location.hash;
  if (!paired) showPair();
  else if (hash.startsWith("#a/")) view = showAgent(decodeURIComponent(hash.slice(3)));
  else if (hash === "#new") showLaunch();
  else showList();
  enter();
  renderBanner();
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
      } else if (!location.hash) showList();
    } catch (e) {
      if (e.network) failures++;
      else if (e.message) say(e.message, true);
      if (paired && !view && !location.hash) showList();
    }
    renderBanner();
  }
  timer = setTimeout(tick, document.hidden ? 10000 : failures ? 3000 : 2000);
}

if (secure && navigator.serviceWorker) navigator.serviceWorker.register("/sw.js").catch(() => {});
window.addEventListener("beforeinstallprompt", e => { e.preventDefault(); installer = e; if (paired && !location.hash) showList(); });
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
