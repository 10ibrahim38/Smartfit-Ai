/** All widget CSS lives inside the closed shadow root, so the host page's styles never leak in or out (WG-01). */
export const CSS = `
:host { all: initial; }
* { box-sizing: border-box; }
.sf { --ink:#151515; --muted:#5f5b55; --line:#dedad3; --soft:#f3f1ec; --ok:#1f7a4d; --okbg:#e5f1e8; --err:#b3261e;
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: var(--ink);
  font-size: 15px; line-height: 1.45; -webkit-font-smoothing: antialiased; }
.launch { display:inline-flex; align-items:center; gap:8px; padding:12px 20px; border-radius:999px; border:0;
  background:var(--ink); color:#fff; font:600 15px/1 inherit; font-family:inherit; cursor:pointer; box-shadow:0 6px 20px rgba(0,0,0,.18); }
.launch:hover { background:#000; }
.launch .dot { width:8px; height:8px; border-radius:50%; background:#5fd08f; }
.floating { position:fixed; right:20px; bottom:20px; z-index:2147483000; }
.overlay { position:fixed; inset:0; z-index:2147483001; background:rgba(20,18,16,.45); display:flex; align-items:flex-end; justify-content:center; }
@media (min-width: 640px) { .overlay { align-items:center; } .sheet { border-radius:20px !important; } }
.sheet { width:100%; max-width:440px; max-height:92vh; overflow:auto; background:#fff; border-radius:20px 20px 0 0; padding:12px 20px 22px; box-shadow:0 -10px 40px rgba(0,0,0,.18); }
.grab { width:40px; height:4px; border-radius:4px; background:var(--line); margin:0 auto 12px; }
.top { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px; }
.brand { display:flex; align-items:center; gap:8px; font-weight:700; }
.brand .dot { width:8px; height:8px; border-radius:50%; background:var(--ok); }
.brand small { font-weight:400; color:var(--muted); font-size:13px; }
.x { border:0; background:none; font-size:22px; line-height:1; cursor:pointer; color:var(--muted); padding:4px 6px; border-radius:8px; }
.x:hover { background:var(--soft); }
.step { font-size:12px; color:var(--muted); letter-spacing:.02em; margin:2px 0 4px; }
.badge { display:inline-flex; align-items:center; gap:6px; background:var(--okbg); color:#174d33; font-size:13px; font-weight:600; padding:5px 10px; border-radius:999px; }
h2 { font-family: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; font-weight:400; font-size:28px; line-height:1.15; margin:12px 0 8px; letter-spacing:-.01em; }
p { margin:0 0 14px; color:#3b3833; }
.btn { display:block; width:100%; padding:15px 16px; border-radius:12px; font:600 16px/1 inherit; font-family:inherit; cursor:pointer; margin-top:10px; border:1px solid var(--ink); }
.primary { background:var(--ink); color:#fff; }
.primary:disabled { background:#bdb9b2; border-color:#bdb9b2; cursor:not-allowed; }
.secondary { background:#fff; color:var(--ink); border-color:var(--line); }
.note { display:flex; gap:10px; background:var(--soft); border-radius:12px; padding:12px 14px; font-size:13px; color:#3b3833; margin-top:16px; }
.opt { display:flex; gap:12px; align-items:flex-start; padding:12px 14px; border:1px solid var(--line); border-radius:12px; margin-bottom:8px; }
.opt.on { border-color:var(--ink); box-shadow:inset 0 0 0 1px var(--ink); }
.opt.off { opacity:.55; }
.opt b { display:block; font-size:15px; }
.opt span { font-size:13px; color:var(--muted); }
.radio { width:18px; height:18px; flex:none; border-radius:50%; border:2px solid var(--line); margin-top:2px; }
.on .radio { border:5px solid var(--ink); }
.tag { margin-left:auto; flex:none; font-size:11px; font-weight:600; background:var(--soft); color:var(--muted); border-radius:999px; padding:3px 8px; }
.check { display:flex; gap:10px; align-items:flex-start; margin:14px 0 4px; cursor:pointer; }
.check input { width:18px; height:18px; margin:2px 0 0; accent-color:var(--ink); flex:none; }
.check small { display:block; color:var(--muted); font-size:12px; margin-top:2px; }
.seg { display:inline-flex; background:var(--soft); border-radius:10px; padding:3px; margin-bottom:12px; }
.seg button { border:0; background:none; padding:7px 12px; border-radius:8px; font:500 13px/1 inherit; font-family:inherit; cursor:pointer; color:var(--muted); }
.seg button.on { background:#fff; color:var(--ink); box-shadow:0 1px 3px rgba(0,0,0,.12); }
label.f { display:block; font-size:13px; font-weight:600; margin:12px 0 6px; }
.row { display:flex; gap:8px; }
.inp { display:flex; align-items:center; border:1px solid var(--line); border-radius:10px; padding:0 12px; gap:8px; flex:1; background:#fff; }
.inp.bad { border-color:var(--err); }
.inp input { border:0; outline:0; width:100%; padding:12px 0; font:500 16px/1 inherit; font-family:inherit; background:none; color:var(--ink); }
.inp em { font-style:normal; color:var(--muted); font-size:14px; white-space:nowrap; }
.err { color:var(--err); font-size:12px; margin-top:4px; }
.chips { display:flex; flex-wrap:wrap; gap:6px; }
.chip { border:1px solid var(--line); background:#fff; border-radius:999px; padding:8px 13px; font:500 14px/1 inherit; font-family:inherit; cursor:pointer; color:var(--ink); }
.chip.on { background:var(--ink); color:#fff; border-color:var(--ink); }
.alert { background:#fdecea; color:#7a1c16; border-radius:10px; padding:10px 12px; font-size:13px; margin:8px 0; }
.ok { width:48px; height:48px; border-radius:50%; background:var(--okbg); color:var(--ok); display:flex; align-items:center; justify-content:center; font-size:24px; margin-top:8px; }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size:12px; color:var(--muted); }

.spin { width:32px; height:32px; border-radius:50%; border:3px solid var(--soft); border-top-color:var(--ink); animation:sfspin .8s linear infinite; margin:8px 0 14px; }
@keyframes sfspin { to { transform:rotate(360deg); } }
.result { display:flex; gap:14px; align-items:flex-start; border:1px solid var(--line); border-radius:16px; padding:14px; margin:6px 0 16px; }
.size { flex:none; width:84px; height:84px; border-radius:12px; background:var(--ink); color:#fff; display:flex; align-items:center; justify-content:center;
  font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif; font-size:40px; }
.size.long { font-size:22px; padding:0 6px; text-align:center; }
.why { min-width:0; }
.why b { display:block; font-size:16px; margin-bottom:6px; }
.why p { font-size:13px; margin:8px 0 0; }
.why .alt { color:var(--muted); }
.pills { display:flex; flex-wrap:wrap; gap:6px; }
.pill { font-size:12px; font-weight:600; padding:4px 9px; border-radius:999px; background:var(--soft); color:#3b3833; }
.pill.high { background:var(--okbg); color:#174d33; }
.pill.medium { background:#fdf3dc; color:#6b4a00; }
.pill.low { background:#fdecea; color:#7a1c16; }
.mhead { font-size:14px; font-weight:600; margin:16px 0 8px; }
.tiles { display:grid; grid-template-columns:repeat(4, 1fr); gap:6px; }
@media (max-width: 360px) { .tiles { grid-template-columns:repeat(2, 1fr); } }
.tile { background:var(--soft); border-radius:10px; padding:10px; min-width:0; }
.tile span { display:block; font-size:12px; color:var(--muted); }
.tile b { display:block; font-size:18px; margin-top:4px; }
.tile em { font-style:normal; font-size:12px; color:var(--muted); }
.small { font-size:12px; color:var(--muted); margin:10px 0 0; }
/* WG-04: mode choice (PID2) and the guided camera scan (PID4) */
button.opt { width:100%; background:#fff; text-align:left; font:inherit; color:inherit; cursor:pointer; }
.tips { margin:0 0 12px; padding-left:18px; font-size:14px; color:#3b3833; }
.tips li { margin:3px 0; }
.linkbtn { display:block; margin:14px auto 0; border:0; background:none; color:var(--muted); font:500 14px inherit; font-family:inherit; text-decoration:underline; cursor:pointer; }
.shot { display:block; width:100%; max-height:52vh; object-fit:contain; background:var(--soft); border-radius:14px; margin:4px 0 10px; }
.live { position:fixed; inset:0; z-index:2147483002; background:rgba(0,0,0,.85); display:flex; align-items:center; justify-content:center; }
.cam { position:relative; width:100%; height:100%; background:#000; overflow:hidden; color:#fff; }
@media (min-width: 640px) { .cam { width:min(480px, 100%); height:min(860px, 96vh); border-radius:24px; } }
.cam video { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.cam video.mirror { transform:scaleX(-1); }
.ctop { position:absolute; top:14px; left:14px; right:14px; display:flex; align-items:center; justify-content:space-between; z-index:2; }
.cbtn { width:44px; height:44px; border-radius:50%; border:0; background:rgba(40,40,40,.6); color:#fff; font-size:18px; cursor:pointer; }
.cbtn-space { width:44px; }
.cpill { display:inline-flex; align-items:center; gap:8px; background:rgba(40,40,40,.6); padding:9px 14px; border-radius:999px; font-size:14px; font-weight:500; }
.cpill i { width:8px; height:8px; border-radius:50%; background:#ff4d4d; }
.bubble { position:absolute; top:72px; left:50%; transform:translateX(-50%); z-index:2; background:#fff; color:var(--ink); padding:10px 16px;
  border-radius:999px; font-size:15px; font-weight:600; box-shadow:0 4px 18px rgba(0,0,0,.25); max-width:88%; text-align:center; display:flex; gap:8px; align-items:center; }
.bubble .tick { width:22px; height:22px; flex:none; border-radius:50%; background:#1f5c43; color:#fff; font-size:13px; display:inline-flex; align-items:center; justify-content:center; }
.frame { position:absolute; top:120px; bottom:190px; left:12%; right:12%; border:2px solid rgba(255,255,255,.55); border-radius:18px; pointer-events:none;
  -webkit-mask: linear-gradient(#000 0 0) top/100% 40px no-repeat, linear-gradient(#000 0 0) bottom/100% 40px no-repeat; mask: linear-gradient(#000 0 0) top/100% 40px no-repeat, linear-gradient(#000 0 0) bottom/100% 40px no-repeat; }
.count { position:absolute; left:50%; top:50%; transform:translate(-50%,-50%); width:96px; height:96px; border-radius:50%; border:3px solid #fff;
  display:flex; align-items:center; justify-content:center; font:400 54px/1 "Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif; text-shadow:0 2px 8px rgba(0,0,0,.4); }
.cbottom { position:absolute; left:0; right:0; bottom:0; padding:40px 16px 14px; background:linear-gradient(transparent, rgba(0,0,0,.85) 30%); z-index:2; }
.checks { display:flex; justify-content:center; flex-wrap:wrap; gap:6px; margin-bottom:12px; }
.checks span { background:rgba(60,60,60,.75); color:#cfcac2; padding:7px 12px; border-radius:999px; font-size:13px; font-weight:500; }
.checks span.on { color:#fff; }
.controls { display:grid; grid-template-columns:1fr auto 1fr; align-items:center; gap:10px; }
.up { justify-self:start; display:flex; flex-direction:column; align-items:center; gap:4px; border:0; background:none; color:#fff; font:500 13px inherit; font-family:inherit; cursor:pointer; }
.up span { width:48px; height:48px; border-radius:12px; background:rgba(60,60,60,.85); display:flex; align-items:center; justify-content:center; font-size:20px; }
.shutter { width:72px; height:72px; border-radius:50%; border:5px solid rgba(255,255,255,.45); background:#fff; background-clip:padding-box; cursor:pointer; }
.shutter:disabled { opacity:.45; cursor:not-allowed; }
.viewpick { justify-self:end; text-align:center; }
.viewpick small { display:block; font-size:12px; color:#cfcac2; margin-top:4px; }
.vseg { display:inline-flex; background:rgba(60,60,60,.85); border-radius:999px; padding:3px; }
.vseg button { border:0; background:none; color:#fff; padding:7px 12px; border-radius:999px; font:600 13px/1 inherit; font-family:inherit; cursor:pointer; }
.vseg button.on { background:#fff; color:var(--ink); }
.lock { text-align:center; font-size:12px; color:#cfcac2; margin:12px 0 0; }
/* WG-05: language switch, Urdu font and right-to-left layout */
.tools { display:flex; align-items:center; gap:4px; }
.lang { border:1px solid var(--line); background:#fff; color:var(--ink); border-radius:999px; padding:6px 11px; font:600 13px/1.2 inherit; font-family:inherit; cursor:pointer; }
.lang:hover { background:var(--soft); }
[lang=ur] { font-family:"Noto Nastaliq Urdu","Jameel Noori Nastaleeq","Urdu Typesetting","Noto Naskh Arabic","Segoe UI",Tahoma,sans-serif; }
.sheet[lang=ur] { line-height:1.9; }
[lang=ur] h2 { font-family:inherit; font-size:24px; line-height:1.7; }
[lang=ur] .btn, [lang=ur] .chip, [lang=ur] .seg button, [lang=ur] .vseg button, .launch[lang=ur], [lang=ur] .launch { line-height:1.7; padding-top:9px; padding-bottom:9px; }
[lang=ur] .size, [lang=ur] .count { font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif; }
[dir=rtl] button.opt { text-align:right; }
[dir=rtl] .tag { margin-left:0; margin-right:auto; }
[dir=rtl] .tips { padding-left:0; padding-right:18px; }
[dir=rtl] .inp input { text-align:right; }
`;
