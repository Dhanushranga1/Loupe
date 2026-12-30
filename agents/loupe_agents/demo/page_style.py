"""Styles for the dashboard. Light by default, dark with the viewer's theme."""

STYLE = """
:root{--bg:#fff;--fg:#1c1f24;--dim:#667085;--card:#f5f6f8;--line:#dde1e7;--acc:#2563eb;--ok:#15803d;--bad:#b91c1c;--warn:#b45309;
--code:#eef0f4;--sys:#7c3aed;--usr:#0f766e;--ast:#2563eb;--tool:#b45309;--prompt:#93b4f8;--reply:#2563eb;--glow:#2563eb33}
@media (prefers-color-scheme:dark){:root{--bg:#14161a;--fg:#e6e8ec;--dim:#98a2b3;--card:#1c1f25;--line:#2d323b;--acc:#7aa2ff;
--ok:#5fd08a;--bad:#ff8a8a;--warn:#f0b25e;--code:#23272f;--sys:#b69cff;--usr:#5fd3c6;--ast:#7aa2ff;--tool:#f0b25e;--prompt:#4a5f8f;--reply:#7aa2ff;--glow:#7aa2ff33}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif}
.top{max-width:1240px;margin:0 auto;padding:20px 16px 0}h1{font-size:21px;margin:0 0 8px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.pill{font-size:12px;font-weight:700;border-radius:999px;padding:2px 10px;border:1px solid var(--line);color:var(--dim)}
.pill.running{color:var(--acc);border-color:var(--acc);animation:pulse 1.2s infinite}.pill.ok{color:var(--ok);border-color:var(--ok)}
.pill.bad{color:var(--bad);border-color:var(--bad)}@keyframes pulse{50%{box-shadow:0 0 0 4px var(--glow)}}
.task{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;word-break:break-word}
.layout{max-width:1240px;margin:0 auto;padding:0 16px 64px;display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:20px}
@media (max-width:900px){.layout{grid-template-columns:1fr}.side{order:-1}}
.side{align-self:start;position:sticky;top:12px;display:grid;gap:12px}@media (max-width:900px){.side{position:static}}
.panel{border:1px solid var(--line);border-radius:12px;padding:10px 14px;background:var(--card)}
.panel h3{margin:0 0 8px;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--dim)}
h2{font-size:13px;margin:24px 0 8px;letter-spacing:.06em;text-transform:uppercase;color:var(--dim)}
.now{border:1px solid var(--acc);border-radius:12px;padding:10px 14px;background:var(--glow);margin-top:14px;font-weight:600}
.now small{display:block;font-weight:400;color:var(--dim)}
.stat{display:flex;justify-content:space-between;font-size:14px;padding:2px 0}.stat b{font-variant-numeric:tabular-nums}
.bar{height:8px;background:var(--line);border-radius:4px;overflow:hidden;margin:4px 0 8px}.bar i{display:block;height:100%;background:var(--acc);transition:width .4s}
ol.pipe{list-style:none;margin:0;padding:0;display:grid;gap:6px}
.node{border:1px solid var(--line);border-radius:8px;padding:6px 10px;background:var(--bg);transition:all .25s;font-size:13px}
.node b{display:block}.node span{color:var(--dim);font-size:12px}.node.active{border-color:var(--acc);box-shadow:0 0 0 3px var(--glow)}
.node.later{opacity:.55;border-style:dashed}
.trow{display:grid;grid-template-columns:44px 1fr 44px;gap:6px;align-items:center;font-size:12px;color:var(--dim)}
.tbar{display:flex;height:10px;border-radius:3px;overflow:hidden;background:var(--line)}
.tbar i:first-child{background:var(--prompt)}.tbar i:last-child{background:var(--reply)}
.card{border:1px solid var(--line);border-radius:12px;margin:0 0 12px;overflow:hidden;animation:in .3s}
@keyframes in{from{opacity:0;transform:translateY(6px)}}
.card.pending{border-color:var(--acc)}.card.err{border-color:var(--bad)}
.card>header{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline;padding:8px 14px;background:var(--card)}
.meta{color:var(--dim);font-size:12px}.body{padding:2px 14px 12px}
.label{font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--dim);margin:10px 0 4px}
.role{display:inline-block;font-size:11px;font-weight:700;text-transform:uppercase;border-radius:4px;padding:0 6px;color:#fff}
.r-system{background:var(--sys)}.r-user{background:var(--usr)}.r-assistant{background:var(--ast)}.r-tool{background:var(--tool)}
.tag{display:inline-block;background:var(--acc);color:var(--bg);border-radius:5px;padding:0 7px;font-size:12px;font-weight:600}
.chip{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:0 9px;font-size:12px;margin:0 4px 4px 0}
.why{border-left:3px solid var(--warn);padding:2px 10px;margin:6px 0;color:var(--dim);font-size:13px}
code,pre{font:12.5px/1.45 ui-monospace,monospace}pre{background:var(--code);border-radius:8px;padding:8px 10px;overflow-x:auto;margin:4px 0;white-space:pre-wrap;word-break:break-word}
.banner{border:1px solid var(--line);border-radius:10px;padding:10px 14px;font-weight:600;margin-bottom:8px}
.banner.ok{border-color:var(--ok);color:var(--ok)}.banner.bad{border-color:var(--bad);color:var(--bad)}
table{width:100%;border-collapse:collapse;display:block;overflow-x:auto}td,th{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--dim);font-size:12px}.bad{color:var(--bad)}details{margin-top:6px}summary{cursor:pointer;color:var(--dim);font-size:13px}
.learn p{margin:6px 0;font-size:13px}.learn b{color:var(--fg)}
"""
