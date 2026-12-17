#!/usr/bin/env python3
"""Build a self-contained interactive star chart: 50 problems x all model-agent configurations.

Source data: https://openrsi.foundation/openrsi-physics/data/{tasks,site}.json
Task order and grouping follow the homepage: problem number 1..50, grouped by subfield.
"""
from __future__ import annotations

import json
from pathlib import Path

ANALYSIS = Path(__file__).resolve().parent
tasks_all = json.loads((ANALYSIS / "tasks.json").read_text())
site = json.loads((ANALYSIS / "site.json").read_text())

full = sorted((t for t in tasks_all if t.get("set") == "full"), key=lambda t: t["no"])
assert [t["no"] for t in full] == list(range(1, len(full) + 1)), "problem numbers must be 1..N"

domain_names = site["domains"]
LABELS = {
    "Quantum information & codes": "Quantum information",
    "Condensed matter & statistical physics": "Condensed matter",
    "Packings, foams & spherical geometry": "Packings & geometry",
    "Classical dynamics & mathematical physics": "Dynamics & math. physics",
    "Fluids, plasmas & gravitation": "Fluids, plasmas & gravity",
    "Atomic, optical & field theory": "Atomic, optical & fields",
    "Formal proofs (Lean 4)": "Formal proofs (Lean)",
}
COLORS = {
    "Quantum information & codes": "#5fa6a6",
    "Condensed matter & statistical physics": "#6f93c0",
    "Packings, foams & spherical geometry": "#b89f6f",
    "Classical dynamics & mathematical physics": "#8a7447",
    "Fluids, plasmas & gravitation": "#8f88b8",
    "Atomic, optical & field theory": "#4d8382",
    "Formal proofs (Lean 4)": "#7fb07f",
}
# groups must be contiguous in problem order, as on the homepage
seen: list[str] = []
for t in full:
    if not seen or seen[-1] != t["domain"]:
        seen.append(t["domain"])
assert len(seen) == len(domain_names), f"domains are not contiguous: {seen}"

domain_index = {name: i for i, name in enumerate(domain_names)}
domains = [
    {
        "name": name,
        "label": LABELS[name],
        "color": COLORS[name],
        "count": sum(1 for t in full if t["domain"] == name),
    }
    for name in domain_names
]
tasks = [
    {
        "no": t["no"],
        "id": t["id"],
        "topic": t.get("topic") or t["short"],
        "title": t["title"],
        "short": t["short"],
        "domain": domain_index[t["domain"]],
        "lite": t.get("lite") or "",
        "repro": bool(t.get("repro_task")),
    }
    for t in full
]

model_meta = sorted(site["models"], key=lambda m: m["mean_full"], reverse=True)
models = []
for m in model_meta:
    points, milestones = [], []
    for t in full:
        cell = t["models"].get(m["key"])
        points.append(round(float(cell["mean_points"]), 2) if cell else 0.0)
        milestones.append((cell or {}).get("best_milestone") or "-")
    models.append(
        {
            "key": m["key"],
            "name": m["name"],
            "provider": m["provider"],
            "harness": m["harness"],
            "effort": m["effort"],
            "cost": m["cost_per_task"],
            "mean_full": m["mean_full"],
            "mean_lite": m["mean_lite"],
            "points": points,
            "milestones": milestones,
        }
    )

# sanity check against the site's published means
for m in models:
    assert abs(sum(m["points"]) / len(full) - m["mean_full"]) < 0.02, m["key"]

data = {"generated": site.get("generated", ""), "domains": domains, "tasks": tasks, "models": models}

HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>OpenPhysics-Bench · 50 题星图（21 个模型 agent）</title>
<style>
  :root { --bg:#0d1014; --panel:#141920; --line:#252c36; --text:#e6e9ee; --muted:#8a94a3; }
  * { box-sizing: border-box; }
  html, body { margin:0; background:var(--bg); color:var(--text);
    font-family: system-ui, -apple-system, "Segoe UI", "Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei", sans-serif; }
  header { padding:18px 24px 6px; }
  h1 { font-size:20px; margin:0 0 4px; font-weight:650; letter-spacing:.2px; }
  .sub { color:var(--muted); font-size:13px; line-height:1.5; }
  .wrap { display:flex; align-items:flex-start; gap:18px; padding:8px 18px 28px; }
  .chart { flex:1 1 auto; min-width:0; }
  svg { width:100%; height:auto; display:block; max-width:1640px; margin:0 auto; }
  .side { flex:0 0 420px; max-width:420px; background:var(--panel); border:1px solid var(--line);
    border-radius:12px; padding:14px 14px 10px; position:sticky; top:12px; max-height:calc(100vh - 24px); overflow:auto; }
  .controls { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:10px; }
  .controls select { flex:1 1 100%; }
  button, select { background:#1d242e; color:var(--text); border:1px solid var(--line); border-radius:7px;
    padding:5px 10px; font-size:12.5px; cursor:pointer; }
  button:hover, select:hover { border-color:#3a4553; }
  .controls label { font-size:12.5px; color:var(--muted); display:inline-flex; align-items:center; gap:5px; cursor:pointer; }
  .controls input[type=range] { width:90px; }
  .legend { display:flex; flex-direction:column; gap:2px; }
  .row { display:grid; grid-template-columns:18px 14px 1fr auto; align-items:center; gap:8px;
    padding:5px 6px; border-radius:7px; cursor:pointer; font-size:13px; }
  .row:hover { background:#1c232d; }
  .row.pinned { background:#212b38; outline:1px solid #3b4a5e; }
  .row.off { opacity:.38; }
  .sw { width:12px; height:12px; border-radius:3px; }
  .nm { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; line-height:1.25; }
  .meta { color:var(--muted); font-size:11px; display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .sc { font-variant-numeric:tabular-nums; font-weight:600; }
  .hint { color:var(--muted); font-size:12px; margin:8px 2px 2px; line-height:1.55; }
  #tip { position:fixed; z-index:20; pointer-events:none; display:none; min-width:300px; max-width:380px;
    background:#10151b; border:1px solid #2c3644; border-radius:10px; padding:10px 12px; box-shadow:0 10px 30px rgba(0,0,0,.55); }
  #tip .t1 { font-size:13.5px; font-weight:650; margin-bottom:2px; }
  #tip .t2 { font-size:12px; color:var(--muted); line-height:1.45; margin-bottom:6px; }
  #tip .tag { display:inline-block; border:1px solid #33404f; border-radius:5px; padding:0 5px; margin-right:5px; font-size:11px; color:#b7c2d0; }
  #tip .tr { display:grid; grid-template-columns:10px 1fr auto 46px; gap:7px; align-items:center; font-size:12px; padding:1.5px 0; }
  #tip .bar { height:5px; border-radius:3px; background:#1c232d; overflow:hidden; }
  #tip .bar i { display:block; height:100%; border-radius:3px; }
  #tip .ms { color:var(--muted); font-size:11px; text-align:right; white-space:nowrap; }
  #tip .val { text-align:right; font-variant-numeric:tabular-nums; }
  .glabel { cursor:pointer; font-size:15px; font-weight:650; }
  .glabel:hover { fill:#fff; }
  .tlabel { font-size:10.5px; fill:#9aa5b4; pointer-events:none; }
  .ring { fill:none; stroke:#232b35; stroke-width:1; }
  .ring.key { stroke:#39465a; stroke-dasharray:3 4; }
  .ringtxt { font-size:10px; fill:#6f7b8c; }
  .spoke { stroke-width:1; opacity:.28; }
  .hit { fill:transparent; cursor:crosshair; }
  .tile { opacity:.82; }
  .tile.hot { opacity:1; stroke:#fff; stroke-width:1.2; }
  .foot { color:#66707f; font-size:11.5px; padding:0 24px 22px; line-height:1.6; }
  @media (max-width: 1100px) { .wrap { flex-direction:column; } .side { position:static; max-width:none; width:100%; flex-basis:auto; } }
</style>
</head>
<body>
<header>
  <h1>OpenPhysics-Bench · 50 题星图（21 个模型 agent 配置）</h1>
  <div class="sub">题目顺序与分组同主页：从 12 点方向顺时针，按题号 1–50 排列；每条辐条是一道题，同心圆为 0–100 分。
    单题得分为该模型在该题多次 run 的平均（不取最好一次）。</div>
</header>
<div class="wrap">
  <div class="chart"><svg id="chart" viewBox="-840 -840 1680 1680" role="img" aria-label="OpenPhysics-Bench star chart"></svg></div>
  <aside class="side">
    <div class="controls">
      <button id="bAll">全选</button><button id="bNone">清空</button><button id="bTop5">Top 5</button><button id="bTop10">Top 10</button>
      <select id="selFocus"></select>
      <label><input type="checkbox" id="cLabels" checked>题目名</label>
      <label><input type="checkbox" id="cMean">平均轮廓</label>
      <label title="每道题的辐条以可见模型中的最高分为外圈"><input type="checkbox" id="cRescale">按最高分缩放</label>
      <label title="把 50 条题目辐条合并为 7 个领域轴（领域内题目平均）"><input type="checkbox" id="cDomain">按领域平均</label>
      <label>填充<input type="range" id="rFill" min="0" max="0.3" step="0.01" value="0.04"></label>
    </div>
    <div class="legend" id="legend"></div>
    <div class="hint">悬停图例高亮一个模型，点击可固定；点击外圈领域名只统计该领域（再次点击取消）。
      把鼠标移到某条辐条上可查看该题所有模型得分，点击可固定该题面板；靠近某条折线时也会高亮对应模型。按 Esc 取消固定与筛选。<br>勾选“按最高分缩放”后，每道题的辐条以可见模型中的最高分为外圈（100%），便于比较相对差距；参考环随之变为 25/50/75/100%。<br>勾选“按领域平均”会把 50 条题目辐条合并为 7 个领域轴（领域内各题平均）；此时图例分数是各领域均值的简单平均，不按题数加权。</div>
  </aside>
</div>
<div class="foot" id="foot"></div>
<div id="tip"></div>
<script type="application/json" id="data">__DATA__</script>
<script>
(function () {
  const D = JSON.parse(document.getElementById('data').textContent);
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.getElementById('chart');
  const N = D.tasks.length, G = D.domains.length;
  const R0 = 85, R1 = 450, RB0 = R1 + 16, RB1 = R1 + 34, RL = R1 + 44, RG = R1 + 200;
  const GAP = 3.2, SLOT = (360 - G * GAP) / N;

  const state = {
    visible: new Set(D.models.map(m => m.key)),
    pin: null, hoverModel: null, focus: null, labels: true, mean: false, fill: 0.04,
    taskPin: null, rescale: false, byDomain: false
  };
  let hotTask = null;            // hovered / pinned axis index in the current structure

  // ---- problem layout: clockwise from 12 o'clock, one slot per problem, gap between subfields ----
  const layout = new Array(N);
  const groups = D.domains.map((d, gi) => {
    const a0 = layout._ang || 0;
    const idx = [];
    D.tasks.forEach((t, i) => {
      if (t.domain !== gi) return;
      layout[i] = { a0: a0 + idx.length * SLOT, a1: a0 + (idx.length + 1) * SLOT };
      layout[i].ac = (layout[i].a0 + layout[i].a1) / 2;
      idx.push(i);
    });
    const a1 = a0 + idx.length * SLOT;
    layout._ang = a1 + GAP;
    return Object.assign({}, d, { a0, a1, ac: (a0 + a1) / 2, idx });
  });
  delete layout._ang;

  const pol = (deg, r) => {
    const rad = (deg - 90) * Math.PI / 180;
    return [r * Math.cos(rad), r * Math.sin(rad)];
  };
  const rOf = s => R0 + (R1 - R0) * Math.max(0, Math.min(100, s)) / 100;
  const fmt = (x, y) => x.toFixed(1) + ',' + y.toFixed(1);
  const wedge = (a0, a1, rIn, rOut) => {
    const [x0, y0] = pol(a0, rOut), [x1, y1] = pol(a1, rOut), [x2, y2] = pol(a1, rIn), [x3, y3] = pol(a0, rIn);
    const large = (a1 - a0) > 180 ? 1 : 0;
    return `M${fmt(x0, y0)} A${rOut},${rOut} 0 ${large} 1 ${fmt(x1, y1)} L${fmt(x2, y2)} A${rIn},${rIn} 0 ${large} 0 ${fmt(x3, y3)} Z`;
  };
  const el = (tag, attrs, parent, text) => {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    (parent || svg).appendChild(e);
    return e;
  };

  // ---- layers ----
  const gBack = el('g', {}), gRings = el('g', {}), gSpokes = el('g', {}), gFocus = el('g', { 'pointer-events': 'none' }),
        gPoly = el('g', { 'pointer-events': 'none' }), gDots = el('g', { 'pointer-events': 'none' }),
        gBand = el('g', {}), gLabels = el('g', { 'pointer-events': 'none' }), gRingTxt = el('g', { 'pointer-events': 'none' }),
        gGroups = el('g', {}), gHit = el('g', {});

  let ringMode = null;
  function drawRings() {
    if (ringMode === state.rescale) return;
    ringMode = state.rescale;
    gRings.textContent = ''; gRingTxt.textContent = '';
    const label = (r, txt) => {
      const [x, y] = pol(-GAP / 2, r);
      el('text', { x, y: y - 2, class: 'ringtxt', 'text-anchor': 'middle',
                   style: 'paint-order:stroke;stroke:#0d1014;stroke-width:5px' }, gRingTxt, txt);
    };
    if (!state.rescale) {
      [20, 40, 50, 60, 80, 100].forEach(v => {
        const key = (v === 20 || v === 50 || v === 100);
        el('circle', { r: rOf(v), class: 'ring' + (key ? ' key' : '') }, gRings);
        if (key) label(rOf(v), v === 20 ? '20 纪录线' : v === 50 ? '50 超越线' : '100 目标');
      });
    } else {
      [25, 50, 75, 100].forEach(pc => {
        el('circle', { r: rOf(pc), class: 'ring' + (pc === 100 ? ' key' : '') }, gRings);
        label(rOf(pc), pc === 100 ? '100% = 该题最高分' : pc + '%');
      });
    }
  }

  // ---- structure: 50 problem axes or 7 domain axes (rebuilt when the mode changes) ----
  let spokes = [], tiles = [], groupLabels = [], axes = [], structKey = null;
  function buildStructure() {
    if (structKey === state.byDomain) return;
    structKey = state.byDomain;
    [gBack, gSpokes, gBand, gLabels, gGroups, gHit, gFocus, gDots].forEach(g => { g.textContent = ''; });
    spokes = []; tiles = []; groupLabels = []; axes = [];
    hotTask = null; state.taskPin = null; hideTip();

    const addAxis = (a0, a1, color, label, kind, ref, gi) => {
      const ac = (a0 + a1) / 2, i = axes.length;
      const [x0, y0] = pol(ac, R0), [x1, y1] = pol(ac, R1);
      spokes.push(el('line', { x1: x0, y1: y0, x2: x1, y2: y1, class: 'spoke', stroke: color }, gSpokes));
      const pad = kind === 'task' ? 0.25 : 0.8;
      tiles.push(el('path', { d: wedge(a0 + pad, a1 - pad, RB0, RB1), fill: color, class: 'tile' }, gBand));
      if (label) {
        const flip = ac > 180, [tx, ty] = pol(ac, RL);
        el('text', { x: tx, y: ty, class: 'tlabel', 'text-anchor': flip ? 'end' : 'start',
                     'dominant-baseline': 'middle',
                     transform: `rotate(${flip ? ac + 90 : ac - 90} ${tx} ${ty})` }, gLabels, label);
      }
      const hit = el('path', { d: wedge(a0, a1, 40, RB1 + 6), class: 'hit' }, gHit);
      hit.addEventListener('mouseenter', ev => { if (state.taskPin !== null) return; setTask(i); moveTip(ev); });
      hit.addEventListener('mousemove', ev => { if (state.taskPin !== null) return; moveTip(ev); nearestModel(i, ev); });
      hit.addEventListener('mouseleave', () => {
        if (state.taskPin !== null) return;
        setTask(null); state.hoverModel = null; applyStyles(); hideTip();
      });
      hit.addEventListener('click', ev => {
        if (state.taskPin === i) { state.taskPin = null; setTask(null); }
        else { state.taskPin = i; setTask(i); moveTip(ev); }
      });
      axes.push({ a0, a1, ac, kind, ref, gi });
    };
    const addGroupLabel = (g, gi) => {
      const [x, y] = pol(g.ac, RG);
      const t = el('text', { x, y, class: 'glabel', 'text-anchor': 'middle', 'dominant-baseline': 'middle',
                             fill: g.color }, gGroups, g.label + '  ');
      el('tspan', { 'font-size': 12, 'font-weight': 400, fill: '#7c8797' }, t, String(g.count));
      t.addEventListener('click', () => toggleFocus(gi));
      groupLabels.push(t);
    };

    if (!state.byDomain) {
      groups.forEach(g => el('path', { d: wedge(g.a0, g.a1, R0, R1), fill: g.color, opacity: 0.055 }, gBack));
      D.tasks.forEach((t, i) => addAxis(layout[i].a0, layout[i].a1, groups[t.domain].color, t.topic, 'task', t, t.domain));
      groups.forEach(addGroupLabel);
    } else {
      const slot = (360 - G * GAP) / G;
      let a = 0;
      groups.forEach((g, gi) => {
        const a0 = a, a1 = a + slot, ac = (a0 + a1) / 2;
        el('path', { d: wedge(a0, a1, R0, R1), fill: g.color, opacity: 0.055 }, gBack);
        addAxis(a0, a1, g.color, '', 'domain', g, gi);
        addGroupLabel(Object.assign({}, g, { ac }), gi);
        a = a1 + GAP;
      });
    }
  }

  // ---- model polygons ----
  const paths = {};
  D.models.forEach((m, mi) => {
    const hue = (mi * 137.508 + 20) % 360;
    const color = `hsl(${hue.toFixed(1)}, 72%, ${mi % 2 ? 66 : 56}%)`;
    paths[m.key] = el('path', { fill: color, stroke: color, 'stroke-width': 1.4, 'stroke-linejoin': 'round' }, gPoly);
    paths[m.key].dataset.color = color;
  });
  const meanPath = el('path', { fill: 'none', stroke: '#f2f4f7', 'stroke-width': 1.6, 'stroke-dasharray': '6 5', display: 'none' }, gPoly);

  // values per axis: per-problem points, or the mean of each domain's problems
  let valsKey = null, valsMap = {};
  function axisVals(m) {
    if (valsKey !== state.byDomain) {
      valsKey = state.byDomain; valsMap = {};
      D.models.forEach(mm => {
        valsMap[mm.key] = state.byDomain
          ? groups.map(g => g.idx.reduce((a, i) => a + mm.points[i], 0) / g.idx.length)
          : mm.points;
      });
    }
    return valsMap[m.key];
  }
  // radius of value v on axis i; in rescale mode the outer ring is the best value among visible models
  const taskMax = i => {
    let mx = 0;
    D.models.forEach(m => { if (state.visible.has(m.key) && axisVals(m)[i] > mx) mx = axisVals(m)[i]; });
    return mx;
  };
  const radOf = (i, v) => {
    if (!state.rescale) return rOf(v);
    const mx = taskMax(i);
    return mx > 0 ? rOf(v / mx * 100) : R0;
  };
  const pathD = vals => 'M' + vals.map((v, i) => { const [x, y] = pol(axes[i].ac, radOf(i, v)); return fmt(x, y); }).join('L') + 'Z';
  let geomKey = '';
  function rebuildGeometry() {
    const key = state.byDomain + '|' + state.rescale + '|' + [...state.visible].sort().join(',');
    if (key === geomKey) return;
    geomKey = key;
    D.models.forEach(m => paths[m.key].setAttribute('d', pathD(axisVals(m))));
  }

  // ---- state helpers ----
  const scopeIdx = () => state.focus === null ? D.tasks.map((_, i) => i) : groups[state.focus].idx;
  const score = m => {
    const v = axisVals(m);
    if (state.byDomain) {
      const s = state.focus === null ? v : [v[state.focus]];
      return s.reduce((a, b) => a + b, 0) / s.length;
    }
    const idx = scopeIdx();
    return idx.reduce((a, i) => a + v[i], 0) / idx.length;
  };
  const activeKey = () => state.hoverModel || state.pin;

  function applyStyles() {
    buildStructure();
    drawRings();
    rebuildGeometry();
    const act = activeKey();
    D.models.forEach(m => {
      const p = paths[m.key], vis = state.visible.has(m.key);
      p.setAttribute('display', vis ? 'inline' : 'none');
      if (!vis) return;
      const isAct = act === m.key;
      p.setAttribute('stroke-width', isAct ? 3 : 1.4);
      p.setAttribute('stroke-opacity', act ? (isAct ? 1 : 0.12) : 0.62);
      p.setAttribute('fill-opacity', isAct ? 0.16 : state.fill);
      if (isAct) gPoly.appendChild(p);
    });
    if (state.mean && state.visible.size) {
      const vis = D.models.filter(m => state.visible.has(m.key));
      const mean = axes.map((_, i) => vis.reduce((a, m) => a + axisVals(m)[i], 0) / vis.length);
      meanPath.setAttribute('d', pathD(mean));
      meanPath.setAttribute('display', 'inline');
      gPoly.appendChild(meanPath);
    } else meanPath.setAttribute('display', 'none');

    // focus overlay
    gFocus.textContent = '';
    if (state.focus !== null) {
      const ranges = state.byDomain ? axes.map(ax => [ax.a0, ax.a1]) : groups.map(g => [g.a0, g.a1]);
      ranges.forEach(([a0, a1], gi) => {
        if (gi === state.focus) return;
        el('path', { d: wedge(a0 - GAP / 2, a1 + GAP / 2, 40, RB1 + 2), fill: '#0d1014', opacity: 0.78 }, gFocus);
      });
    }
    groupLabels.forEach((t, gi) => t.setAttribute('opacity', (state.focus === null || state.focus === gi) ? 1 : 0.35));
    gLabels.setAttribute('display', state.labels ? 'inline' : 'none');
    renderLegend();
    drawDots();
    if (hotTask !== null) renderTip(hotTask);
  }

  // Legend rows are built once and only updated in place: rebuilding them on hover would replace
  // the checkbox between mousedown and mouseup, so the browser sends the click to the row instead.
  const legendRows = {};
  let legendOrder = '';
  function buildLegend() {
    const box = document.getElementById('legend');
    D.models.forEach(m => {
      const row = document.createElement('div');
      row.className = 'row';
      const cb = document.createElement('input'); cb.type = 'checkbox'; cb.setAttribute('aria-label', m.name);
      cb.addEventListener('click', ev => ev.stopPropagation());
      cb.addEventListener('change', () => { cb.checked ? state.visible.add(m.key) : state.visible.delete(m.key); applyStyles(); });
      const sw = document.createElement('span'); sw.className = 'sw'; sw.style.background = paths[m.key].dataset.color;
      const nm = document.createElement('span'); nm.className = 'nm'; nm.textContent = m.name;
      const meta = document.createElement('span'); meta.className = 'meta';
      meta.textContent = `${m.harness} · ${m.effort} · $${m.cost.toFixed(2)}/题`;
      nm.appendChild(meta);
      const sc = document.createElement('span'); sc.className = 'sc';
      row.append(cb, sw, nm, sc);
      row.addEventListener('mouseenter', () => { state.hoverModel = m.key; applyStyles(); });
      row.addEventListener('mouseleave', () => { state.hoverModel = null; applyStyles(); });
      row.addEventListener('click', () => { state.pin = (state.pin === m.key) ? null : m.key; applyStyles(); });
      box.appendChild(row);
      legendRows[m.key] = { row, cb, sc };
    });
  }
  function renderLegend() {
    const box = document.getElementById('legend');
    const rows = D.models.map(m => ({ key: m.key, s: score(m) })).sort((a, b) => b.s - a.s);
    const order = rows.map(r => r.key).join(',');
    if (order !== legendOrder) {            // reorder only when the ranking changes, never on hover
      rows.forEach(r => box.appendChild(legendRows[r.key].row));
      legendOrder = order;
    }
    rows.forEach(r => {
      const L = legendRows[r.key], vis = state.visible.has(r.key);
      if (L.cb.checked !== vis) L.cb.checked = vis;
      L.sc.textContent = r.s.toFixed(1);
      L.row.classList.toggle('off', !vis);
      L.row.classList.toggle('pinned', state.pin === r.key);
    });
  }
  buildLegend();

  // ---- hover on an axis ----
  function setTask(i) {
    if (hotTask !== null && spokes[hotTask]) {
      tiles[hotTask].classList.remove('hot');
      spokes[hotTask].setAttribute('stroke-width', 1);
    }
    hotTask = i;
    if (i !== null) { tiles[i].classList.add('hot'); spokes[i].setAttribute('stroke-width', 2.4); }
    drawDots();
    if (i !== null) renderTip(i); else hideTip();
  }
  function drawDots() {
    gDots.textContent = '';
    if (hotTask === null) return;
    const ac = axes[hotTask].ac, act = activeKey();
    D.models.forEach(m => {
      if (!state.visible.has(m.key)) return;
      if (act && act !== m.key) return;
      const [x, y] = pol(ac, radOf(hotTask, axisVals(m)[hotTask]));
      el('circle', { cx: x, cy: y, r: act ? 5 : 3.4, fill: paths[m.key].dataset.color, stroke: '#0d1014', 'stroke-width': 1 }, gDots);
    });
  }
  function renderTip(i) {
    const ax = axes[i], tip = document.getElementById('tip');
    tip.textContent = '';
    const add = (cls, txt) => { const d = document.createElement('div'); d.className = cls; d.textContent = txt; tip.appendChild(d); return d; };
    const mk = (parent, txt) => { const s = document.createElement('span'); s.className = 'tag'; s.textContent = txt; parent.appendChild(s); };
    let rows;
    if (ax.kind === 'task') {
      const t = ax.ref;
      add('t1', `#${t.no} · ${t.topic}`);
      add('t2', t.title);
      const tags = add('t2', '');
      tags.textContent = groups[t.domain].label;
      if (t.lite) mk(tags, 'Lite: ' + t.lite);
      if (t.repro) mk(tags, '复现题');
      rows = D.models.map(m => ({ m, p: m.points[i], extra: m.milestones[i] }));
    } else {
      const g = ax.ref;
      add('t1', `${g.label} · ${g.count} 题平均`);
      add('t2', g.name);
      const tags = add('t2', '');
      tags.textContent = '按领域平均';
      rows = D.models.map(m => ({ m, p: axisVals(m)[i], extra: '单题最高 ' + Math.max(...g.idx.map(k => m.points[k])).toFixed(1) }));
    }
    const mx = taskMax(i);
    if (state.rescale) {
      const tags = tip.querySelectorAll('.t2')[tip.querySelectorAll('.t2').length - 1];
      mk(tags, '缩放基准（可见最高）' + mx.toFixed(1));
    }
    rows = rows.filter(r => state.visible.has(r.m.key)).sort((a, b) => b.p - a.p);
    rows.forEach(({ m, p, extra }) => {
      const r = document.createElement('div'); r.className = 'tr';
      const sw = document.createElement('span'); sw.className = 'sw'; sw.style.width = '9px'; sw.style.height = '9px';
      sw.style.background = paths[m.key].dataset.color;
      const nm = document.createElement('span'); nm.textContent = m.name;
      const ms = document.createElement('span'); ms.className = 'ms'; ms.textContent = extra;
      const val = document.createElement('span'); val.className = 'val'; val.textContent = p.toFixed(1);
      const bar = document.createElement('div'); bar.className = 'bar'; bar.style.gridColumn = '2 / 5';
      const fill = document.createElement('i');
      fill.style.width = Math.max(0, Math.min(100, state.rescale && mx > 0 ? p / mx * 100 : p)) + '%';
      fill.style.background = paths[m.key].dataset.color; bar.appendChild(fill);
      r.append(sw, nm, ms, val, bar);
      tip.appendChild(r);
    });
    tip.style.display = 'block';
  }
  function moveTip(ev) {
    const tip = document.getElementById('tip');
    const w = tip.offsetWidth, h = tip.offsetHeight;
    let x = ev.clientX + 18, y = ev.clientY + 14;
    if (x + w > innerWidth - 8) x = ev.clientX - w - 18;
    if (y + h > innerHeight - 8) y = Math.max(8, innerHeight - h - 8);
    tip.style.left = x + 'px'; tip.style.top = y + 'px';
  }
  function hideTip() { document.getElementById('tip').style.display = 'none'; }
  function nearestModel(i, ev) {
    const pt = svg.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY;
    const c = pt.matrixTransform(svg.getScreenCTM().inverse());
    const r = Math.hypot(c.x, c.y);
    let best = null, bd = 7;
    D.models.forEach(m => {
      if (!state.visible.has(m.key)) return;
      const d = Math.abs(radOf(i, axisVals(m)[i]) - r);
      if (d < bd) { bd = d; best = m.key; }
    });
    if (best !== state.hoverModel) { state.hoverModel = best; applyStyles(); }
  }

  // ---- controls ----
  function toggleFocus(gi) {
    state.focus = (state.focus === gi) ? null : gi;
    document.getElementById('selFocus').value = state.focus === null ? '' : String(gi);
    applyStyles();
  }
  const sel = document.getElementById('selFocus');
  sel.append(new Option('全部领域（50 题）', ''));
  groups.forEach((g, gi) => sel.append(new Option(`${g.label}（${g.count} 题）`, String(gi))));
  sel.addEventListener('change', () => { state.focus = sel.value === '' ? null : Number(sel.value); applyStyles(); });
  const topN = n => { const keys = D.models.slice().sort((a, b) => score(b) - score(a)).slice(0, n).map(m => m.key); state.visible = new Set(keys); applyStyles(); };
  document.getElementById('bAll').addEventListener('click', () => { state.visible = new Set(D.models.map(m => m.key)); applyStyles(); });
  document.getElementById('bNone').addEventListener('click', () => { state.visible = new Set(); applyStyles(); });
  document.getElementById('bTop5').addEventListener('click', () => topN(5));
  document.getElementById('bTop10').addEventListener('click', () => topN(10));
  document.getElementById('cLabels').addEventListener('change', e => { state.labels = e.target.checked; applyStyles(); });
  document.getElementById('cMean').addEventListener('change', e => { state.mean = e.target.checked; applyStyles(); });
  document.getElementById('cRescale').addEventListener('change', e => { state.rescale = e.target.checked; applyStyles(); });
  document.getElementById('cDomain').addEventListener('change', e => { state.byDomain = e.target.checked; applyStyles(); });
  document.getElementById('rFill').addEventListener('input', e => { state.fill = Number(e.target.value); applyStyles(); });
  addEventListener('keydown', e => {
    if (e.key === 'Escape') {
      state.pin = null; state.hoverModel = null; state.focus = null; state.taskPin = null;
      sel.value = ''; setTask(null); applyStyles();
    }
  });

  // ---- URL params for reproducible states ----
  const q = new URLSearchParams(location.search);
  if (q.get('domains') === '1') { state.byDomain = true; document.getElementById('cDomain').checked = true; }
  if (q.get('rescale') === '1') { state.rescale = true; document.getElementById('cRescale').checked = true; }
  if (q.has('top')) topN(Number(q.get('top')) || 5);
  if (q.has('focus')) { state.focus = Number(q.get('focus')); sel.value = String(state.focus); }
  if (q.has('pin')) state.pin = q.get('pin');
  if (q.get('labels') === '0') { state.labels = false; document.getElementById('cLabels').checked = false; }
  if (q.get('mean') === '1') { state.mean = true; document.getElementById('cMean').checked = true; }
  document.getElementById('foot').textContent =
    `数据来源 openrsi.foundation/openrsi-physics（site.json / tasks.json，生成于 ${D.generated}）。` +
    `21 个模型 × 50 题；环形外圈颜色对应 7 个子领域。`;
  applyStyles();
  // deep link to one axis (problem number, or domain number in domain mode); needs the structure
  if (q.has('task')) {
    const i = state.byDomain ? Number(q.get('task')) - 1 : D.tasks.findIndex(t => t.no === Number(q.get('task')));
    if (i >= 0 && i < axes.length) {
      state.taskPin = i; setTask(i);
      const [sx, sy] = pol(axes[i].ac, R1), pt = svg.createSVGPoint();
      pt.x = sx; pt.y = sy;
      const c = pt.matrixTransform(svg.getScreenCTM());
      moveTip({ clientX: c.x, clientY: c.y });
    }
  }
})();
</script>
</body>
</html>
"""

out = ANALYSIS / "star_chart_50.html"
out.write_text(HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":"))), encoding="utf-8")

# CSV of the 50-problem matrix as well
import csv
with (ANALYSIS / "score_matrix_50_tasks.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["no", "task_id", "topic", "domain", "lite", "repro"] + [m["name"] for m in models])
    for i, t in enumerate(tasks):
        w.writerow([t["no"], t["id"], t["topic"], domains[t["domain"]]["name"], t["lite"], int(t["repro"])]
                   + [m["points"][i] for m in models])
print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB) and score_matrix_50_tasks.csv")
