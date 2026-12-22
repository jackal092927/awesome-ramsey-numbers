{
const D = window.RAMSEY;
const $ = s => document.querySelector(s);
const NS = "http://www.w3.org/2000/svg";
const series = id => D.series.find(s => s.id === id).points;
const up = series("diagonal-upper"), lo = series("diagonal-lower");
const recs = up.filter(p => p.record), lrecs = lo.filter(p => p.record);
const RED = "#ff5a4e", BLUE = "#4c8dff", OURS = "#ffc857";
const st = D.stats;
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

const esc = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const ms = t => { const [y, m = "01", d = "01"] = t.split("-"); return Date.UTC(+y, +m - 1, +d); };
const fmtDay = t => {
  const [y, m, d] = t.split("-");
  if (!m) return y;
  if (!d) return `${MONTHS[+m - 1]} ${y}`;
  return `${+d} ${MONTHS[+m - 1]} ${y}`;
};
// Round an upper bound up, so a label never overstates a result.
const up4 = v => (Math.ceil(v * 1e4 - 1e-9) / 1e4).toFixed(4).replace(/0+$/, "").replace(/\.$/, "");
const tex = (src, display) => {
  if (window.katex) try { return katex.renderToString(src, {throwOnError: false, displayMode: !!display}); } catch (e) { /* fall through */ }
  return esc(src);
};
// Prose with inline $...$ math.
const rich = t => String(t).split("$").map((part, i) => i % 2 ? tex(part) : esc(part)).join("");

// ---------------------------------------------------------------- hero
const linkFix = () => {
  for (const [id, path] of [["gh", ""], ["f-repo", ""], ["f-data", "/blob/main/data/results.json"], ["f-contrib", "/blob/main/CONTRIBUTING.md"]])
    $("#" + id).href = D.repo + path;
};
linkFix();
const now = recs[recs.length - 1];
$("#kicker").textContent = `Diagonal Ramsey numbers · updated ${fmtDay(D.updated)}`;
$("#updated").textContent = `Data updated ${fmtDay(D.updated)}. Dates on this page mark the first public appearance of each bound.`;
const whoText = `${now.short}, ${fmtDay(now.first)}`;
$("#count").textContent = up4(now.value);
$("#who").textContent = whoText;
$("#low").textContent = `Lower bound √2 ≈ ${st.lower.toFixed(4)}, unchanged since ${lrecs[0].first.slice(0, 4)}`;
const figs = [
  [`−${(st.drop * 100).toFixed(1)}%`, `fall in C since Erdős and Szekeres in 1935`],
  [`${st.this_year}`, `new upper bounds in ${st.year}, ${st.records_since_2023} records since 2023`],
  [`${Math.floor(st.gap_closed * 100)}%`, `of the distance from 4 down to the lower bound √2 now closed`],
  [`${st.lean} of ${st.results}`, `upper bounds with a Lean proof`],
];
$("#figs").innerHTML = figs.map(([b, s]) => `<div class="fig"><b>${esc(b)}</b><span>${esc(s)}</span></div>`).join("");

// ---------------------------------------------------------------- chart
const svg = $("#chart"), tip = $("#tip"), wrap = $("#wrap");
const eraFrac = t => {
  let acc = 0;
  for (const [i, e] of D.eras.entries()) {
    const a = ms(e.start), b = ms(e.end);
    if (t <= b || i === D.eras.length - 1) return acc + e.share * Math.min(Math.max((t - a) / (b - a), 0), 1);
    acc += e.share;
  }
};
const LIN_A = ms("1932-01-01"), LIN_B = ms(D.eras[D.eras.length - 1].end);
const linFrac = t => (t - LIN_A) / (LIN_B - LIN_A);
const view = {eras: true, gap: true};
const target = () => ({f: view.eras ? eraFrac : linFrac, y0: view.gap ? 0.9 : svg.clientWidth < 600 ? 2.72 : 2.86, y1: 4.1});
let from = target(), to = from, k = 1, progress = reduce ? 1 : 0;

const frame = () => {
  const w = svg.clientWidth, h = svg.clientHeight, narrow = w < 600;
  const m = {l: narrow ? 42 : 58, r: narrow ? 14 : 96, t: 40, b: 34};
  const pw = w - m.l - m.r, ph = h - m.t - m.b;
  const e = k < 1 ? 1 - (1 - k) ** 3 : 1;
  const X = t => m.l + pw * (from.f(ms(t)) * (1 - e) + to.f(ms(t)) * e);
  const XT = t => m.l + pw * (from.f(t) * (1 - e) + to.f(t) * e);
  const y0 = from.y0 * (1 - e) + to.y0 * e, y1 = from.y1 * (1 - e) + to.y1 * e;
  const Y = v => m.t + ph * (1 - (v - y0) / (y1 - y0));
  return {w, h, m, pw, ph, X, XT, Y, narrow, y0, y1};
};

let geo = null;
const draw = () => {
  const g = frame();
  const {w, h, m, ph, X, XT, Y, narrow} = g;
  if (w < 10) return;
  const right = w - m.r, bottom = m.t + ph;
  const o = [];
  o.push(`<defs><clipPath id="cp"><rect x="${m.l - 12}" y="${m.t - 30}" width="${w - m.l - m.r + 24}" height="${ph + 30}"/></clipPath>
<linearGradient id="fall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff5a4e" stop-opacity=".26"/><stop offset="1" stop-color="#ff5a4e" stop-opacity="0"/></linearGradient>
<linearGradient id="gapg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff5a4e" stop-opacity=".2"/><stop offset="1" stop-color="#4c8dff" stop-opacity=".2"/></linearGradient></defs>`);
  // Era bands, only meaningful in the zoomed view.
  if (view.eras) {
    let acc = 0;
    D.eras.forEach((e, i) => {
      const xa = XT(ms(e.start)), xb = XT(ms(e.end));
      if (i % 2) o.push(`<rect x="${xa}" y="${m.t - 30}" width="${Math.max(xb - xa, 0)}" height="${ph + 30}" fill="#fff" fill-opacity=".03"/>`);
      if (i) o.push(`<line x1="${xa}" y1="${m.t - 30}" x2="${xa}" y2="${bottom}" stroke="#2c313b" stroke-dasharray="2 4"/>`);
      if (xb - xa > 70 || !narrow) o.push(`<text x="${(xa + xb) / 2}" y="${m.t - 12}" text-anchor="middle" class="t" font-size="${narrow ? 11 : 13}">${esc(narrow ? e.label.replace(" – ", "–").replace(/ 20(\d\d)/g, " ’$1") : e.label)}</text>`);
      acc += e.share;
    });
  }
  // Y grid
  const step = view.gap ? 0.5 : 0.25;
  for (let v = Math.ceil(g.y0 / step) * step; v <= g.y1 + 1e-9; v += step) {
    const y = Y(v);
    o.push(`<line x1="${m.l}" y1="${y}" x2="${right}" y2="${y}" stroke="#232730"/><text x="${m.l - 10}" y="${y + 4}" text-anchor="end" class="t" font-size="12">${+v.toFixed(2)}</text>`);
  }
  o.push(`<line x1="${m.l}" y1="${bottom}" x2="${right}" y2="${bottom}" stroke="#3a3f4a"/>`);
  // X ticks
  const ticks = view.eras
    ? (narrow ? ["1950-01-01", "2024-01-01", "2026-01-01", "2026-10-01", "2026-12-08", "2026-12-15"]
              : ["1950-01-01", "2000-01-01", "2024-01-01", "2025-01-01", "2026-01-01", "2026-10-01", "2026-11-01", "2026-12-08", "2026-12-15"])
    : (narrow ? ["1940", "1980", "2020"] : ["1940", "1960", "1980", "2000", "2020"]);
  let lastTick = -1e9;
  for (const t of ticks) {
    const x = X(t), [yy, mm, dd] = t.split("-");
    const lab = !mm || (mm === "01" && dd === "01") ? yy : dd === "01" ? MONTHS[+mm - 1] : `${+dd} ${MONTHS[+mm - 1]}`;
    if (x - lastTick < 34) continue;
    lastTick = x;
    o.push(`<line x1="${x}" y1="${bottom}" x2="${x}" y2="${bottom + 5}" stroke="#3a3f4a"/><text x="${x}" y="${bottom + 21}" text-anchor="middle" class="t" font-size="12">${lab}</text>`);
  }
  // Staircase through the records.
  const pts = [];
  recs.forEach((p, i) => {
    const x = X(p.first), y = Y(p.value);
    if (i) pts.push([x, pts[pts.length - 1][1]]);
    pts.push([x, y]);
  });
  pts.push([right, pts[pts.length - 1][1]]);
  const seg = pts.slice(1).map((b, i) => Math.hypot(b[0] - pts[i][0], b[1] - pts[i][1]));
  const total = seg.reduce((a, b) => a + b, 0);
  const d = "M" + pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" L");
  // Partial path up to the drawing head.
  let head = pts[0], cut = [pts[0]], left = total * progress;
  for (let i = 0; i < seg.length; i++) {
    if (left >= seg[i]) { cut.push(pts[i + 1]); left -= seg[i]; head = pts[i + 1]; continue; }
    const f = seg[i] ? left / seg[i] : 0;
    head = [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f];
    cut.push(head);
    break;
  }
  const dc = "M" + cut.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" L");
  const lp = [];
  lrecs.forEach((p, i) => { const x = X(p.first), y = Y(p.value); if (i) lp.push([x, lp[lp.length - 1][1]]); lp.push([x, y]); });
  lp.push([right, lp[lp.length - 1][1]]);
  const lowAt = x => { let y = lp[0][1]; for (const [px, py] of lp) if (px <= x + 1e-6) y = py; return y; };
  const lowY = lp[lp.length - 1][1];
  o.push(`<g clip-path="url(#cp)">`);
  if (view.gap) {
    const x47 = lp[0][0];
    const levelAt = x => { let y = pts[0][1]; for (const [px, py] of pts) if (px <= x + 1e-6) y = py; return y; };
    const top = [[x47, levelAt(x47)], ...pts.filter(([x]) => x > x47)];
    const base = lp.filter(([x]) => x > x47).reverse();
    o.push(`<path d="M${[...top, ...base, lp[0]].map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" L")} Z" fill="url(#gapg)"/>`);
    const x35 = X(up[0].first), y1 = Y(1);
    o.push(`<path d="M${x35},${y1} L${x47},${y1}" stroke="${BLUE}" stroke-width="2" stroke-dasharray="2 5" stroke-linecap="round"/>`);
    o.push(`<path d="M${x47},${y1} L${lp.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" L")}" fill="none" stroke="${BLUE}" stroke-width="2.5" stroke-linejoin="round"/>`);
    if (x47 - x35 > 60) o.push(`<text x="${x35 + 4}" y="${y1 - 8}" class="t" font-size="12">before 1947: C ≥ 1</text>`);
    o.push(`<text x="${x47 + 10}" y="${lowY - 10}" class="b" font-size="${narrow ? 12 : 13}">Lower bound √2 ≈ 1.4142 · ${esc(lrecs[0].authors)} ${lrecs[0].first.slice(0, 4)}</text>`);
    const xm = X("2026-12-12"), ym = (Y(now.value) + lowY) / 2;
    o.push(`<text x="${Math.min(xm, right - 8)}" y="${ym}" text-anchor="end" class="n" font-size="${narrow ? 12 : 15}">C lies somewhere in here</text>`);
  }
  if (progress >= 1 && !view.gap) o.push(`<path d="${d} L${right},${bottom} L${pts[0][0]},${bottom} Z" fill="url(#fall)"/>`);
  for (const [sw, op] of [[12, .08], [6, .18], [2.5, 1]])
    o.push(`<path d="${dc}" fill="none" stroke="#ff5a4e" stroke-opacity="${op}" stroke-width="${sw}" stroke-linejoin="round" stroke-linecap="round"/>`);
  o.push(`</g>`);
  // Markers and labels
  const shown = p => progress >= 1 || X(p.first) <= head[0] + 0.5;
  const marker = (p, x, y, filled, color = RED) => {
    const fill = filled ? color : "#151820", stroke = filled ? "#151820" : color === RED ? "#9aa1ab" : color, sw = filled ? 2.5 : 1.6;
    const dash = p.conditional ? ` stroke-dasharray="2.5 2"` : "";
    const ring = p.ours ? `<circle cx="${x}" cy="${y}" r="${filled ? 12.5 : 11}" fill="none" stroke="${OURS}" stroke-width="2"/>` : "";
    if (p.lean) { const r = filled ? 7.5 : 6; return `<path d="M${x},${y - r}L${x + r},${y}L${x},${y + r}L${x - r},${y}Z" fill="${fill}" stroke="${stroke}" stroke-width="${sw}"${dash}/>` + ring; }
    return `<circle cx="${x}" cy="${y}" r="${filled ? 6 : 4.5}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}"${dash}/>` + ring;
  };
  const hits = [];
  // Points that would sit on top of another mark move right until both can be seen and hovered.
  const taken = recs.filter(shown).map(p => [X(p.first), Y(p.value)]);
  const dodge = (x, y) => { while (taken.some(([a, b]) => Math.hypot(a - x, b - y) < 9)) x += 9; taken.push([x, y]); return x; };
  for (const p of up.filter(p => !p.record)) {
    if (!shown(p)) continue;
    const y = Y(p.value), x = dodge(X(p.first), y);
    o.push(marker(p, x, y, false));
    hits.push({p, x, y});
  }
  if (view.gap) for (const p of lo) { const x = X(p.first), y = lowAt(x); o.push(marker(p, x, y, p.record, BLUE)); hits.push({p, x, y, lower: true}); }
  // Labels try four spots around a mark and keep the first that collides with nothing.
  const box = (p, x, y) => { const r = p.ours ? 13 : 7; return {x0: x - r, x1: x + r, y0: y - r, y1: y + r}; };
  const boxes = hits.map(({p, x, y}) => box(p, x, y));
  for (const p of recs) if (shown(p)) boxes.push(box(p, X(p.first), Y(p.value)));
  const free = b => b.x0 >= 2 && b.x1 <= w - 4 && b.y0 >= m.t - 26 && b.y1 <= bottom - 2 && boxes.every(c => b.x1 < c.x0 || b.x0 > c.x1 || b.y1 < c.y0 || b.y0 > c.y1);
  const inside = b => b.x0 >= 2 && b.x1 <= w - 4 && b.y0 >= m.t - 26 && b.y1 <= bottom - 2;
  // gap clears the mark (and its project ring); force keeps the first spot inside the chart when every spot collides.
  const place = (x, y, lines, spots, force, gap = 10) => {
    const bw = Math.max(...lines.map(([t, s, , k]) => t.length * s * k)), bh = lines.reduce((a, [, s]) => a + s, 0) + 5 * (lines.length - 1);
    const at = spot => { const right = spot[1] === "r", top = spot[0] === "b" ? y + gap : y - gap - bh;
      return {right, top, b: right ? {x0: x + 9, x1: x + 10 + bw, y0: top, y1: top + bh + 2} : {x0: x - 10 - bw, x1: x - 9, y0: top, y1: top + bh + 2}}; };
    const pick = spots.find(sp => free(at(sp).b)) || (force ? spots.find(sp => inside(at(sp).b)) || spots[0] : null);
    for (const spot of pick ? [pick] : []) {
      const {right, top, b} = at(spot);
      boxes.push(b);
      let base = top;
      return lines.map(([t, s, cls]) => { base += s; const out = `<text x="${right ? x + 10 : x - 10}" y="${base}" text-anchor="${right ? "start" : "end"}" class="${cls}" font-size="${s}">${esc(t)}</text>`; base += 5; return out; }).join("");
    }
    return "";
  };
  let plateau = "";
  if (progress >= 1 && recs.length > 1) {
    const xa = X(recs[0].first), xb = X(recs[1].first), tx = (xa + xb) / 2 + 8, ty = Y(4) + 24, t = `${st.years_flat} years at 4ᵏ`;
    if (xb - xa > 120) { plateau = `<text x="${tx}" y="${ty}" text-anchor="middle" class="n" font-size="${narrow ? 12 : 14}">${t}</text>`; boxes.push({x0: tx - t.length * 4.2, x1: tx + t.length * 4.2, y0: ty - 16, y1: ty + 4}); }
  }
  // Place the newest record's label first so it always wins.
  const labels = [];
  for (const p of [...recs].reverse()) {
    if (!shown(p)) continue;
    const x = X(p.first), y = Y(p.value), last = p === now;
    const vs = last ? (narrow ? 20 : 26) : (narrow ? 13 : 16), ns = narrow ? 11 : 12.5;
    const name = last ? `${p.short}, ${fmtDay(p.first).replace(/ \d{4}$/, "")}` : p.short;
    const lines = [[up4(p.value), vs, "v", .6]];
    if (last || !narrow) lines.push([name, ns, p.ours ? "o" : "n", .56]);
    // In linear time the steps are nearly vertical, so labels prefer the left of the line.
    const spots = last ? ["bl", "br", "tl", "tr"] : view.eras ? ["br", "tr", "bl", "tl"] : ["bl", "tl", "br", "tr"];
    labels.push(place(x, y, lines, spots, last, p.ours ? 15 : 10));
  }
  for (const p of recs) {
    if (!shown(p)) continue;
    const x = X(p.first), y = Y(p.value);
    o.push(marker(p, x, y, true));
    hits.push({p, x, y});
  }
  o.push(...labels, plateau);
  o.push(`<line id="cross" x1="0" x2="0" y1="${m.t - 30}" y2="${bottom}" stroke="#eef0f3" stroke-opacity=".25" visibility="hidden"/>`);
  o.push(`<circle id="ring" r="12" fill="none" stroke="#eef0f3" stroke-width="1.5" visibility="hidden"/>`);
  svg.innerHTML = `<title id="chart-t">Step chart of the best known upper bound on C since 1935</title>` + o.join("");
  geo = {hits, g, head};
  // Live readout tracks the drawing head.
  if (progress < 1) $("#count").textContent = (g.y0 + (g.y1 - g.y0) * (1 - (head[1] - m.t) / ph)).toFixed(4);
};

// Intro: draw the staircase once, then settle the readout on the record.
const intro = () => {
  if (reduce) { progress = 1; draw(); return; }
  const t0 = performance.now(), dur = 3600;
  $("#who").textContent = "Erdős–Szekeres, 1935";
  const tick = t => {
    progress = Math.min((t - t0) / dur, 1);
    const reached = recs.filter(p => X0(p) <= geo?.head[0] + .5).pop();
    if (reached) $("#who").textContent = `${reached.short}, ${fmtDay(reached.first)}`;
    draw();
    if (progress < 1) requestAnimationFrame(tick);
    else { $("#count").textContent = up4(now.value); $("#who").textContent = whoText; }
  };
  requestAnimationFrame(tick);
};
const X0 = p => frame().X(p.first);

const animateTo = () => {
  // Start the new transition from wherever the current one has got to.
  const g0 = from, g1 = to, e0 = k < 1 ? 1 - (1 - k) ** 3 : 1, cur = frame();
  from = {f: t => g0.f(t) * (1 - e0) + g1.f(t) * e0, y0: cur.y0, y1: cur.y1};
  to = target(); k = 0;
  hideTip();
  if (reduce) { k = 1; draw(); return; }
  const t0 = performance.now();
  const tick = t => { k = Math.min((t - t0) / 700, 1); draw(); if (k < 1) requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
};
const setView = (eras, gap) => {
  view.eras = eras; view.gap = gap;
  $("#v-eras").setAttribute("aria-pressed", eras);
  $("#v-linear").setAttribute("aria-pressed", !eras);
  $("#v-gap").setAttribute("aria-pressed", gap);
  $("#lg-low").hidden = !gap;
  $("#axis-note").textContent = "The chart shows results that are refereed or whose proof is checked in Lean. " + (eras
    ? "In the zoomed view each era gets a fixed share of the width. Dates mark the first public appearance of each bound. Hover or tap a point for its source."
    : "Linear time: 88 flat years, then almost every step lands in the last few months. Hover or tap a point for its source.");
  animateTo();
};
$("#v-eras").addEventListener("click", () => setView(true, view.gap));
$("#v-linear").addEventListener("click", () => setView(false, view.gap));
$("#v-gap").addEventListener("click", () => setView(view.eras, !view.gap));

// Tooltip
let pinned = false;
const tipHTML = (p, lower) => {
  const tags = [p.record ? `<span class="tag rec">${lower ? "Lower bound" : "Record"}</span>` : `<span class="tag">${lower ? "Same base" : p.conditional ? "Conditional" : "Not a record when it appeared"}</span>`, `<span class="tag">${esc(p.publication)}</span>`];
  if (p.lean) tags.push(`<span class="tag lean">Lean · ${esc(p.lean.trust)}${p.lean.pending ? " · release pending" : ""}</span>`);
  if (p.ours) tags.push(`<span class="tag ours">This project</span>`);
  const links = [`<a href="${esc(p.url)}" target="_blank" rel="noopener">Source</a>`];
  if (p.lean && !p.lean.pending) links.push(`<a href="${esc(p.lean.url)}" target="_blank" rel="noopener">Lean file</a>`);
  return `<span class="d">${esc(fmtDay(p.first))}</span><span class="val">C ${lower ? "≥" : "≤"} ${esc(p.text)}</span>
<span class="t2">${esc(p.authors)}</span><span class="d">${esc(p.title)}</span>
<div class="tags">${tags.join("")}</div>${p.gain ? `<span class="more">${esc(p.gain)}.</span>` : ""}${p.dating ? `<span class="more">${esc(p.dating)}</span>` : ""}<span class="more">${rich(p.note)}</span>${links.join("")}`;
};
const showTip = (hit, pin) => {
  pinned = pin;
  tip.innerHTML = tipHTML(hit.p, hit.lower);
  tip.hidden = false;
  tip.classList.toggle("pin", pin);
  const W = wrap.clientWidth, tw = tip.offsetWidth, th = tip.offsetHeight;
  let x = hit.x + 16, y = hit.y - th / 2;
  if (x + tw > W - 8) x = hit.x - tw - 16;
  if (x < 8) x = Math.max(8, Math.min(W - tw - 8, hit.x - tw / 2));
  y = Math.max(8, Math.min(wrap.clientHeight - th - 8, y));
  tip.style.left = x + "px"; tip.style.top = y + "px";
  const c = svg.querySelector("#cross"), r = svg.querySelector("#ring");
  c.setAttribute("x1", hit.x); c.setAttribute("x2", hit.x); c.setAttribute("visibility", "visible");
  r.setAttribute("cx", hit.x); r.setAttribute("cy", hit.y); r.setAttribute("visibility", "visible");
};
const hideTip = () => {
  pinned = false; tip.hidden = true;
  svg.querySelector("#cross")?.setAttribute("visibility", "hidden");
  svg.querySelector("#ring")?.setAttribute("visibility", "hidden");
};
const nearest = ev => {
  if (!geo) return null;
  const r = svg.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top;
  let best = null, bd = 40 ** 2;
  for (const h of geo.hits) { const dd = (h.x - x) ** 2 + ((h.y - y) / 2) ** 2; if (dd < bd) { bd = dd; best = h; } }
  return best;
};
svg.addEventListener("pointermove", ev => { if (ev.pointerType !== "mouse" || pinned) return; const h = nearest(ev); h ? showTip(h, false) : hideTip(); });
svg.addEventListener("pointerleave", () => { if (!pinned) hideTip(); });
svg.addEventListener("click", ev => { const h = nearest(ev); h ? showTip(h, true) : hideTip(); });
document.addEventListener("keydown", ev => { if (ev.key === "Escape") hideTip(); });
document.addEventListener("click", ev => { if (pinned && !wrap.contains(ev.target)) hideTip(); });

const ro = new ResizeObserver(() => draw());
ro.observe(svg);

// ---------------------------------------------------------------- ladder
const span = 4 - st.lower;
$("#ladder").innerHTML = up.map(p => {
  const pct = ((p.value - st.lower) / span * 100).toFixed(1);
  const tags = [p.record ? `<span class="tag rec">Record</span>` : `<span class="tag">${p.conditional ? "Conditional" : "Not a record"}</span>`, `<span class="tag">${esc(p.publication)}</span>`];
  if (p.lean) tags.push(`<a class="tag lean" href="${esc(p.lean.url)}" target="_blank" rel="noopener">Lean · ${esc(p.lean.trust)}${p.lean.pending ? " · release pending" : ""}</a>`);
  if (p.ours) tags.push(`<span class="tag ours">This project</span>`);
  return `<li class="${p.record ? "" : "no"}"><time datetime="${esc(p.first)}">${esc(fmtDay(p.first))}</time>
<div><span class="num">${tex("C\\le " + p.tex.replace(/^C_R\\le/, ""))}</span><div class="bar" role="img" aria-label="${pct}% of the way from √2 to 4"><i style="width:${pct}%"></i></div></div>
<div><a class="who" href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.authors)}</a><span class="ttl">${esc(p.title)}</span><div class="tags">${tags.join("")}</div></div></li>`;
}).join("");

// ---------------------------------------------------------------- where the bounds meet
{
  const date = p => esc(fmtDay(p.first));
  const src = p => `<a href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.authors)}</a>`;
  const row = (p, label, cls, text) => `<div class="row"><span class="k">${tex(p.claim)}</span><span class="tag${cls ? " " + cls : ""}">${esc(label)}</span>
<span class="s">${src(p)}, ${date(p)}. ${rich(text)}</span></div>`;
  const detail = {
    diagonal: () => `<p class="sub">Every improvement since 1947 changed only the factor in front of 2^(k/2).</p><div class="rows">` +
      lo.map(p => row(p, p.record ? "Base √2" : "Same base", p.record ? "low" : "", p.gain + ".")).join("") + `</div>`,
    r3t: () => `<p class="sub">Both sides have the form c·t²/log t. The lower constant has doubled since 2013.</p><div class="rows">` +
      [...series("r3t-upper"), ...series("r3t-lower").filter(p => p.record)].map(p => {
        const lower = p.id !== "shearer", twin = series("r3t-lower").find(q => !q.record && q.value === p.value);
        return row(p, lower ? `Lower · ${p.text}` : `Upper · ${p.text}`, lower ? "low" : "up", twin ? `Found independently by ${twin.authors} a day later.` : p.note);
      }).join("") + `</div>`,
    r4t: () => `<p class="sub">Both sides have the form t³/(log t)ᵃ. The lower bound reached a = 2 in 2026.</p><div class="rows">` +
      [...series("r4t-upper"), ...series("r4t-lower")].map(p => {
        const lower = p.id !== "aks";
        const label = !lower ? "Upper · a = 2" : p.record ? `Lower · a = ${p.text}` : "Same bound";
        return row(p, label, !lower ? "up" : p.record ? "low" : "", p.note);
      }).join("") + `</div>`,
  };
  $("#meet-cards").innerHTML = D.meet.map(m => `<article class="card meet">
<h3>${esc(m.title)}</h3><p class="status${m.met ? " met" : ""}">${esc(m.status)}</p>
<div class="panel">${m.svg}</div>${detail[m.id]()}</article>`).join("");
}

// ---------------------------------------------------------------- this project's results
{
  const label = r => r.lean ? `Lean · ${r.lean.status}` : r.conditional ? "Conditional" : r.publication;
  const where = r => ({"diagonal upper": r.conditional ? "Conditional diagonal upper bound" : "New diagonal upper bound",
    "off-diagonal ratio": r.conditional ? "Conditional fixed-ratio lower bound" : "Fixed-ratio lower bound",
    "complexity search": "Quantum search algorithm"})[r.section + " " + r.kind] || r.section;
  $("#ours-cards").innerHTML = D.ours.map((r, i) => `<article class="card our${i === 0 && r.lean ? " lead" : ""}">
<p class="kick">${esc(where(r))} · ${esc(fmtDay(r.date))}</p>
<div class="claim">${tex(r.claim, i === 0 && r.lean)}</div>
<div class="tags"><span class="tag ${r.lean ? "lean" : ""}">${esc(label(r))}</span><span class="tag ours">This project</span></div>
<p class="sub">${rich(r.note)}</p>
<a class="more" href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.title)} →</a></article>`).join("");
}

// ---------------------------------------------------------------- finite
{
  const F = D.finite;
  const exact = F.filter(r => r.kind === "exact");
  $("#exact").innerHTML = exact.map(r => `<a class="chip" href="${esc(r.lean || r.url)}" target="_blank" rel="noopener"><b>R(${r.parameters.join(",")}) = ${r.value}</b><span>Lean</span></a>`).join("");
  const pairs = {};
  for (const r of F) if (r.kind !== "exact") (pairs[r.parameters.join(",")] ||= []).push(r);
  $("#open").innerHTML = Object.entries(pairs).map(([key, rs]) => {
    const lower = rs.filter(r => r.kind === "lower").sort((a, b) => b.value - a.value)[0];
    const upper = rs.filter(r => r.kind === "upper").sort((a, b) => a.value - b.value)[0];
    const expr = upper ? `${lower.value}\\le R(${key})\\le ${upper.value}` : `R(${key})\\ge ${lower.value}`;
    const src = [lower, upper].filter(Boolean).map(r => `<a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.authors)}</a>`).join(" · ");
    return `<div class="row"><span class="k">${tex(expr)}</span>${lower.replayed ? `<span class="tag lean">Replayed here</span>` : `<span class="tag">${esc(lower.publication)}</span>`}<span class="s">${src}</span></div>`;
  }).join("");
  $("#copy").addEventListener("click", async () => {
    try { await navigator.clipboard.writeText($("#cmd").textContent); $("#copy").textContent = "Copied"; }
    catch (e) { $("#copy").textContent = "Select and copy"; }
    setTimeout(() => { $("#copy").textContent = "Copy"; }, 1800);
  });
}

// ---------------------------------------------------------------- Paley graph
{
  const n = 17, sq = new Set(Array.from({length: n}, (_, i) => (i * i) % n));
  const P = Array.from({length: n}, (_, i) => { const a = -Math.PI / 2 + 2 * Math.PI * i / n; return [180 * Math.cos(a), 180 * Math.sin(a)]; });
  const el = $("#paley"), out = $("#pick-out");
  const edges = [];
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) edges.push([i, j, sq.has((j - i) % n) ? "r" : "b"]);
  el.innerHTML += edges.map(([i, j, c]) => `<line class="${c}" data-a="${i}" data-b="${j}" x1="${P[i][0].toFixed(1)}" y1="${P[i][1].toFixed(1)}" x2="${P[j][0].toFixed(1)}" y2="${P[j][1].toFixed(1)}"/>`).join("") +
    P.map(([x, y], i) => `<circle data-v="${i}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="13" tabindex="0" role="button" aria-label="Vertex ${i}"/><text x="${x.toFixed(1)}" y="${y.toFixed(1)}">${i}</text>`).join("");
  const lines = [...el.querySelectorAll("line")], dots = [...el.querySelectorAll("circle")];
  let sel = [];
  const show = () => {
    el.classList.toggle("focus", sel.length > 0);
    dots.forEach((d, i) => d.classList.toggle("on", sel.includes(i)));
    const set = new Set(sel);
    lines.forEach(l => l.classList.toggle("on", sel.length === 1 ? set.has(+l.dataset.a) || set.has(+l.dataset.b) : set.has(+l.dataset.a) && set.has(+l.dataset.b)));
    if (sel.length === 1) out.textContent = `Vertex ${sel[0]} has 8 red and 8 blue edges.`;
    else if (sel.length > 1) {
      const on = lines.filter(l => l.classList.contains("on"));
      const r = on.filter(l => l.classList.contains("r")).length;
      out.textContent = sel.length === 4 ? `${r} red and ${on.length - r} blue edges: never one colour.` : `${sel.length} vertices chosen: ${r} red, ${on.length - r} blue.`;
    } else out.textContent = "Or tap vertices to choose your own.";
  };
  const toggle = i => { sel = sel.includes(i) ? sel.filter(x => x !== i) : [...sel.slice(sel.length >= 4 ? 1 : 0), i]; show(); };
  dots.forEach((d, i) => {
    d.addEventListener("click", () => toggle(i));
    d.addEventListener("keydown", ev => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); toggle(i); } });
  });
  $("#pick").addEventListener("click", () => {
    const all = Array.from({length: n}, (_, i) => i);
    sel = [];
    while (sel.length < 4) sel.push(all.splice(Math.floor(Math.random() * all.length), 1)[0]);
    show();
  });
}

// Start once fonts are in, so label widths are right.
(document.fonts?.ready || Promise.resolve()).then(() => { draw(); intro(); });
}
