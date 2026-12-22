"""Validate the progress series and render the charts, the site data and the README blocks, offline."""
import argparse
from datetime import date
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/jackal092927/awesome-ramsey-numbers"
# The public address of the website. Change it here when the site moves, then run --write.
SITE = "https://jackal092927.github.io/awesome-ramsey-numbers/"
# Piecewise time axis: each era is linear and gets a fixed share of the width.
ERAS = [
    {"start": "1932-01-01", "end": "2023-01-01", "share": 0.16, "label": "1935–2022"},
    {"start": "2023-01-01", "end": "2026-09-01", "share": 0.24, "label": "2023 – Aug 2026"},
    {"start": "2026-09-01", "end": "2026-12-01", "share": 0.20, "label": "Sep – Nov 2026"},
    {"start": "2026-12-01", "end": "2026-12-22", "share": 0.40, "label": "December 2026"},
]
TICKS = ["1950-01-01", "2000-01-01", "2024-01-01", "2025-01-01", "2026-01-01", "2026-10-01", "2026-11-01",
         "2026-12-08", "2026-12-15"]
# The small multiples share a coarser axis, since their histories start at different times.
MEET_ERAS = [
    {"start": "1930-01-01", "end": "2013-01-01", "share": 0.26, "label": "1930–2012"},
    {"start": "2013-01-01", "end": "2026-01-01", "share": 0.30, "label": "2013–2025"},
    {"start": "2026-01-01", "end": "2026-12-22", "share": 0.44, "label": "2026"},
]
MEET_TICKS = ["1950-01-01", "1980-01-01", "2013-01-01", "2020-01-01", "2026-01-01", "2026-07-01", "2026-12-01"]
SERIES_KIND = {"diagonal-upper": ("diagonal", "upper"), "diagonal-lower": ("diagonal", "lower"),
               "r3t-lower": ("off-diagonal", "lower"), "r3t-upper": ("off-diagonal", "upper"),
               "r4t-lower": ("off-diagonal", "lower"), "r4t-upper": ("off-diagonal", "upper")}
# One panel per problem: the upper series falls, the lower series rises, and the panel asks whether they meet.
MEET = [
    {"id": "diagonal", "upper": "diagonal-upper", "lower": "diagonal-lower", "title": "Diagonal: R(k,k) ≈ Cᵏ",
     "axis": "C", "domain": (0.85, 4.25), "ticks": [(1, "1"), (2, "2"), (3, "3"), (4, "4")], "before": 1.0},
    {"id": "r3t", "upper": "r3t-upper", "lower": "r3t-lower", "title": "R(3,t) ≈ c · t²/log t",
     "axis": "c", "domain": (0, 1.15), "ticks": [(0, "0"), (0.25, "¼"), (0.5, "½"), (0.75, "¾"), (1, "1")]},
    {"id": "r4t", "upper": "r4t-upper", "lower": "r4t-lower", "title": "R(4,t) ≈ t³/(log t)ᵃ",
     "axis": "a", "domain": (4.45, 1.55), "ticks": [(2, "2"), (3, "3"), (4, "4")]},
]
# The main tables and charts list a diagonal result only once it is refereed or has a pinned Lean proof.
# Other claims are listed under the README tables until one of the two happens.
CHECKED_ONLY = {"diagonal-upper", "diagonal-lower"}
PUB = {"preprint": "Preprint", "project": "Project", "journal": "Journal", "database": "Graph database"}
TRUST = {"standard": "Standard axioms", "native (8)": "Standard + 8 native checks", "unspecified": "Unclassified"}
RED, BLUE, OURS, BG = "#ff5a4e", "#4c8dff", "#ffc857", "#0f1115"
FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"


def check(test, msg):
    if not test:
        raise ValueError(msg)


def day(text):
    """Parse YYYY, YYYY-MM or YYYY-MM-DD as the first day of that period."""
    return date.fromisoformat(text + "-01" * (2 - text.count("-")))


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))


def load():
    return read("data/progress.json"), read("data/results.json"), read("data/lean.json")


def validate(progress, results, lean):
    rows = {r["id"]: r for r in results}
    pins = {p["id"]: p for p in lean}
    check(set(SERIES_KIND) == {s["id"] for s in progress["series"]}, "unexpected series")
    date.fromisoformat(progress["updated"])
    out = []
    for s in progress["series"]:
        section, kind = SERIES_KIND[s["id"]]
        check(s["better"] in ("lower", "higher"), s["id"])
        sign = 1 if s["better"] == "lower" else -1
        best, points, pending, last = None, [], [], None
        for p in s["points"]:
            ref = p["ref"]
            check(ref in rows, f"{s['id']}: unknown result {ref}")
            r = rows[ref]
            check((r["section"], r["kind"]) == (section, kind), f"{ref}: series mismatch")
            first = day(p["first"])
            cited = r["date"]
            # First appearance cannot postdate the cited version, compared at the cited precision.
            check(p["first"][:len(cited)] <= cited, f"{ref}: first appearance after cited version")
            check(last is None or first >= last, f"{s['id']}: points out of order at {ref}")
            check(first <= date.fromisoformat(progress["updated"]), f"{ref}: future date")
            check(isinstance(p["value"], (int, float)) and p["value"] > 0, ref)
            check(p.get("slack", False) in (True, False), f"{ref}: slack")
            for field in ("text", "short"):
                check(isinstance(p[field], str) and p[field].strip(), f"{ref}: {field}")
            last = first
            r = rows[ref]
            if s["id"] in CHECKED_ONLY and r["publication"] != "journal" and ref not in pins:
                pending.append({"id": ref, "first": p["first"], "value": p["value"], "text": p["text"],
                                "short": p["short"], "authors": r["authors"], "url": r["url"],
                                "publication": PUB[r["publication"]], "conditional": r.get("status") == "conditional"})
                continue
            # A bound with an o(1) in the exponent loses a tie against the exact bound.
            # A conditional result is shown but never counted as a record.
            conditional = r.get("status") == "conditional"
            key = (sign * p["value"], int(p.get("slack", False)))
            record = not conditional and (best is None or key < best)
            if record:
                best = key
            item = {
                "id": ref, "first": p["first"], "value": p["value"], "text": p["text"], "tex": p.get("tex", p["text"]),
                "short": p["short"], "gain": p.get("gain", ""), "slack": bool(p.get("slack")),
                "record": record, "conditional": conditional, "ours": bool(r.get("ours")),
                "dating": p.get("dating", ""), "authors": r["authors"], "title": r["title"],
                "url": r["url"], "also": r.get("also", ""), "cited": cited, "publication": PUB[r["publication"]],
                "claim": r["claim"], "note": r["note"], "lean": None,
            }
            if ref in pins:
                q = pins[ref]
                item["lean"] = {"declaration": q["declaration"], "trust": TRUST[q["trust"]], "review": q["review"],
                                "url": "https://github.com/{}/blob/{}/{}".format(q["repository"], q["commit"], q["path"])}
            elif "lean" in r:
                q = r["lean"]
                item["lean"] = {"declaration": q["declaration"], "trust": TRUST[q["trust"]], "review": q["status"],
                                "url": r["url"], "pending": True}
            points.append(item)
        out.append({"id": s["id"], "title": s["title"], "better": s["better"], "points": points, "pending": pending})
    return {"updated": progress["updated"], "series": out}


def series(data, sid):
    return next(s for s in data["series"] if s["id"] == sid)["points"]


def stats(data):
    up, lo = series(data, "diagonal-upper"), series(data, "diagonal-lower")
    recs = [p for p in up if p["record"]]
    floor = [p for p in lo if p["record"]][-1]
    start, now = recs[0], recs[-1]
    since = [p for p in up if p["first"] >= "2023"]
    year = data["updated"][:4]
    return {
        "start": start["value"], "current": now["value"], "current_text": now["text"], "current_first": now["first"],
        "current_by": now["authors"], "current_short": now["short"], "current_ours": now["ours"],
        "lower": floor["value"], "lower_first": floor["first"], "lower_by": floor["authors"],
        "years_flat": day(recs[1]["first"]).year - day(start["first"]).year,
        "since_2023": len(since), "records_since_2023": sum(p["record"] for p in since),
        "this_year": sum(p["first"].startswith(year) for p in up), "year": year,
        "lean": sum(p["lean"] is not None for p in up), "results": len(up),
        "exponent": math.log2(now["value"]), "gap_closed": (start["value"] - now["value"]) / (start["value"] - floor["value"]),
        "drop": (start["value"] - now["value"]) / start["value"],
    }


def meet_status(data, spec):
    """Where a problem stands: the best bounds on each side and whether they have met."""
    hi = [p for p in series(data, spec["upper"]) if p["record"]][-1]
    lo = [p for p in series(data, spec["lower"]) if p["record"]][-1]
    met = math.isclose(hi["value"], lo["value"]) and not lo["slack"] and not hi["slack"]
    met_at = None
    if met:
        met_at = next(p for p in series(data, spec["lower"])
                      if p["record"] and not p["slack"] and math.isclose(p["value"], hi["value"]))
    if spec["id"] == "diagonal":
        text = f"Open: √2 ≤ C ≤ {up4(hi['value'])}"
    elif met:
        text = f"Met in {day(met_at['first']).year}, up to a constant factor"
    else:
        text = f"Within a factor of {hi['value'] / lo['value']:g}"
    return {"upper": hi, "lower": lo, "met": met, "met_at": met_at, "text": text}


# ---------------------------------------------------------------- SVG helpers

def x_of(d, x0, width, eras=ERAS):
    """Map a date to a piecewise era axis."""
    acc = 0.0
    for e in eras:
        a, b = date.fromisoformat(e["start"]), date.fromisoformat(e["end"])
        if d <= b or e is eras[-1]:
            f = min(max((d - a).days / (b - a).days, 0), 1)
            return x0 + width * (acc + e["share"] * f)
        acc += e["share"]
    raise AssertionError


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def up4(v):
    """Round an upper bound up to four decimals, so the label never overstates the result."""
    return f"{math.ceil(v * 10**4 - 1e-9) / 10**4:.4f}".rstrip("0").rstrip(".")


def fmt_day(text):
    d = day(text)
    if text.count("-") == 0:
        return text
    if text.count("-") == 1:
        return d.strftime("%b %Y")
    return f"{d.day} {d.strftime('%b %Y')}"


def steps(points, x_of_point, y_of_value, x_end):
    """Vertices of a step line through record points, held flat to x_end."""
    pts = []
    for p in points:
        x, y = x_of_point(p), y_of_value(p["value"])
        if pts:
            pts.append((x, pts[-1][1]))
        pts.append((x, y))
    pts.append((x_end, pts[-1][1]))
    return pts


def path_d(pts):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def level_at(pts, x):
    """Height of a step line at horizontal position x."""
    y = pts[0][1]
    for px, py in pts:
        if px <= x + 1e-9:
            y = py
    return y


def marker(p, x, y, color, filled, size=1.0, extra=""):
    """Diamond for a Lean proof, circle otherwise. Hollow marks a non-record, dashes a conditional result."""
    fill = color if filled else BG
    stroke = BG if filled else ("#9aa1ab" if color == RED else color)
    sw = 2.5 if filled else 1.6
    dash = ' stroke-dasharray="2.5 2"' if p.get("conditional") else ""
    if p.get("lean"):
        r = (7.5 if filled else 6) * size
        shape = f'<path d="M{x:.1f},{y-r:.1f} L{x+r:.1f},{y:.1f} L{x:.1f},{y+r:.1f} L{x-r:.1f},{y:.1f} Z"'
    else:
        shape = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{(6 if filled else 4.5) * size:g}"'
    return f'{shape} fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash}{extra}/>'


def halo(x, y, r=12.5, extra=""):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="none" stroke="{OURS}" stroke-width="2"{extra}/>'


class Labels:
    """Greedy label placement: try four spots around a mark and keep the first that collides with nothing."""

    def __init__(self, x0, x1, y0, y1):
        self.bounds, self.boxes = (x0, x1, y0, y1), []

    def free(self, b):
        x0, x1, y0, y1 = self.bounds
        if b[0] < x0 or b[1] > x1 or b[2] < y0 or b[3] > y1:
            return False
        return all(b[1] < c[0] or b[0] > c[1] or b[3] < c[2] or b[2] > c[3] for c in self.boxes)

    def block(self, b):
        self.boxes.append(b)

    def inside(self, b):
        x0, x1, y0, y1 = self.bounds
        return b[0] >= x0 and b[1] <= x1 and b[2] >= y0 and b[3] <= y1

    def place(self, x, y, lines, spots=("br", "bl", "tr", "tl"), force=False, gap=10):
        """lines: (text, size, css class, width factor). Returns SVG text or ''.
        gap clears the mark; force keeps the first spot inside the bounds when every spot collides."""
        w = max(len(t) * s * k for t, s, _, k in lines)
        h = sum(s for _, s, _, _ in lines) + 5 * (len(lines) - 1)

        def box(spot):
            top = y + gap if spot[0] == "b" else y - gap - h
            return top, ((x + 9, x + 10 + w, top, top + h + 2) if spot[1] == "r" else (x - 10 - w, x - 9, top, top + h + 2))
        pick = next((sp for sp in spots if self.free(box(sp)[1])), None)
        if pick is None and force:
            pick = next((sp for sp in spots if self.inside(box(sp)[1])), spots[0])
        if pick is None:
            return ""
        top, b = box(pick)
        self.block(b)
        right = pick[1] == "r"
        tx, anchor, out, base = (x + 10 if right else x - 10), ("start" if right else "end"), [], top
        for t, s, cls, _ in lines:
            base += s
            out.append(f'<text x="{tx:.1f}" y="{base:.1f}" text-anchor="{anchor}" class="{cls}" '
                       f'style="font-size:{s}px">{esc(t)}</text>')
            base += 5
        return "".join(out)


# ---------------------------------------------------------------- hero chart

def svg_chart(data, animate=True, W=1280, H=640):
    st = stats(data)
    up, lo = series(data, "diagonal-upper"), series(data, "diagonal-lower")
    L, R, T, B = 72, W - 56, 214, H - 92
    pw, ph = R - L, B - T
    y_lo, y_hi = 0.9, 4.1

    def X(text):
        return x_of(day(text), L, pw)

    def Y(v):
        return B - (v - y_lo) / (y_hi - y_lo) * ph

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
           f'aria-labelledby="t d" font-family="{FONT}">',
           f'<title id="t">Diagonal Ramsey bounds: the best upper bound on C fell from 4 to {up4(st["current"])}, '
           f'the lower bound is √2</title>',
           f'<desc id="d">Step chart of the best known upper and lower bounds on the limsup of R(k,k)^(1/k). The upper '
           f'bound falls from 4 (Erdős and Szekeres, 1935) to {up4(st["current"])} ({esc(st["current_short"])}, '
           f'{fmt_day(st["current_first"])}). The lower bound √2 dates from Erdős in 1947.</desc>']
    css = """
.ink{fill:#eef0f3}.sub{fill:#9aa1ab}.dim{fill:#6c727c}.grid{stroke:#232730;stroke-width:1}
.v{font-weight:700;fill:#eef0f3}.n{fill:#9aa1ab}.b{fill:#8fb6ff}.o{fill:#ffd88a}
"""
    if animate:
        css += """
@keyframes draw{from{stroke-dashoffset:var(--len)}to{stroke-dashoffset:0}}
@keyframes pop{from{opacity:0;transform:scale(.2)}to{opacity:1;transform:scale(1)}}
@keyframes fade{from{opacity:0}to{opacity:1}}
.trace{stroke-dasharray:var(--len);animation:draw 3.6s linear .4s both}
.pop{transform-box:fill-box;transform-origin:center;animation:pop .45s cubic-bezier(.3,1.6,.5,1) both}
.fade{animation:fade .8s ease-out both}
@media (prefers-reduced-motion:reduce){.trace,.pop,.fade{animation:none}}
"""
    out.append(f"<style>{css}</style>")
    out.append(f"""<defs>
<radialGradient id="g1" cx="0.12" cy="0.1" r="0.7"><stop offset="0" stop-color="{RED}" stop-opacity=".16"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>
<radialGradient id="g2" cx="0.95" cy="1" r="0.6"><stop offset="0" stop-color="{BLUE}" stop-opacity=".14"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>
<linearGradient id="gap" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{RED}" stop-opacity=".2"/><stop offset="1" stop-color="{BLUE}" stop-opacity=".2"/></linearGradient>
</defs>""")
    out.append(f'<rect width="{W}" height="{H}" rx="20" fill="{BG}"/><rect width="{W}" height="{H}" rx="20" fill="url(#g1)"/>'
               f'<rect width="{W}" height="{H}" rx="20" fill="url(#g2)"/>')
    # Header
    out.append(f'<text x="{L}" y="62" class="sub" font-size="17">Awesome Ramsey Numbers · diagonal Ramsey bounds</text>')
    out.append(f'<text x="{L}" y="108" class="ink" font-size="38" font-weight="700">√2 ≤ C ≤ {up4(st["current"])}. '
               f'The upper bound is falling fast</text>')
    out.append(f'<text x="{L}" y="144" class="sub" font-size="18">C = lim sup R(k,k)^1/k. The upper bound stood at 4 for '
               f'{st["years_flat"]} years and has fallen {st["records_since_2023"]} times since 2023. '
               f'The lower bound √2 dates from 1947.</text>')
    # Era bands and labels
    acc = 0.0
    for i, e in enumerate(ERAS):
        xa, xb = L + pw * acc, L + pw * (acc + e["share"])
        if i % 2:
            out.append(f'<rect x="{xa:.1f}" y="{T-30}" width="{xb-xa:.1f}" height="{B-T+30}" fill="#ffffff" fill-opacity=".028"/>')
        out.append(f'<text x="{(xa+xb)/2:.1f}" y="{T-10}" text-anchor="middle" class="dim" font-size="13">{e["label"]}</text>')
        if i:
            out.append(f'<line x1="{xa:.1f}" y1="{T-30}" x2="{xa:.1f}" y2="{B}" stroke="#2c313b" stroke-dasharray="2 4"/>')
        acc += e["share"]
    # Y grid
    for v in (1, 1.5, 2, 2.5, 3, 3.5, 4):
        out.append(f'<line x1="{L}" y1="{Y(v):.1f}" x2="{R}" y2="{Y(v):.1f}" class="grid"/>')
        out.append(f'<text x="{L-12}" y="{Y(v)+4:.1f}" text-anchor="end" class="dim" font-size="13">{v:g}</text>')
    out.append(f'<line x1="{L}" y1="{B}" x2="{R}" y2="{B}" stroke="#3a3f4a"/>')
    for t in TICKS:
        d = date.fromisoformat(t)
        lab = str(d.year) if d.month == 1 and d.day == 1 else (d.strftime("%b") if d.day == 1 else f"{d.day} Dec")
        x = x_of(d, L, pw)
        out.append(f'<line x1="{x:.1f}" y1="{B}" x2="{x:.1f}" y2="{B+5}" stroke="#3a3f4a"/>'
                   f'<text x="{x:.1f}" y="{B+22}" text-anchor="middle" class="dim" font-size="13">{lab}</text>')
    # Both step lines
    recs = [p for p in up if p["record"]]
    lrecs = [p for p in lo if p["record"]]
    pts = steps(recs, lambda p: X(p["first"]), Y, R)
    lpts = steps(lrecs, lambda p: X(p["first"]), Y, R)
    x47, y_low = lpts[0][0], lpts[0][1]
    # Before 1947 nobody could show C > 1: draw that as a dotted rise into the first lower bound.
    lpath = [(X(up[0]["first"]), Y(1)), (x47, Y(1))] + lpts
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    lseg = [math.dist(a, b) for a, b in zip(lpath, lpath[1:])]
    total, ltotal = sum(seg), sum(lseg)

    def at(path, lens, tot, x):
        """Seconds until a trace drawn from .4s to 4s first reaches horizontal position x."""
        run = 0.0
        for (a, b), s in zip(zip(path, path[1:]), lens):
            if b[0] >= x - .05:
                f = 0 if b[0] == a[0] else (x - a[0]) / (b[0] - a[0])
                return .4 + 3.6 * (run + s * min(max(f, 0), 1)) / tot
            run += s
        return 4.0

    def corner(x, y):
        """Seconds until the upper trace reaches the corner at (x, y)."""
        run = 0.0
        for (a, b), s in zip(zip(pts, pts[1:]), seg):
            run += s
            if math.isclose(b[0], x, abs_tol=.05) and math.isclose(b[1], y, abs_tol=.05):
                return .4 + 3.6 * run / total
        return .4

    def anim(cls, delay):
        return f' class="{cls}" style="animation-delay:{delay:.2f}s"' if animate else ""

    gap = [(x47, level_at(pts, x47))] + [q for q in pts if q[0] > x47] + [(R, y_low), (x47, y_low)]
    out.append(f'<path d="{path_d(gap)} Z" fill="url(#gap)"{anim("fade", 3.6)}/>')
    ltrace = f' class="trace" style="--len:{ltotal:.0f}"' if animate else ""
    out.append(f'<path d="{path_d(lpath[1:])}" fill="none" stroke="{BLUE}" stroke-width="2.5" stroke-linejoin="round"{ltrace}/>')
    out.append(f'<path d="{path_d(lpath[:2])}" fill="none" stroke="{BLUE}" stroke-width="2" stroke-dasharray="2 5" '
               f'stroke-linecap="round"{anim("fade", .4)}/>')
    trace = f' class="trace" style="--len:{total:.0f}"' if animate else ""
    for w, o in ((12, .08), (6, .18)):
        out.append(f'<path d="{path_d(pts)}" fill="none" stroke="{RED}" stroke-opacity="{o}" stroke-width="{w}" '
                   f'stroke-linejoin="round" stroke-linecap="round"{trace}/>')
    out.append(f'<path d="{path_d(pts)}" fill="none" stroke="{RED}" stroke-width="2.5" stroke-linejoin="round" '
               f'stroke-linecap="round"{trace}/>')
    # Markers: hollow and lower-bound marks first, so record markers sit on top.
    marks, labels = [], Labels(L - 40, W - 12, T - 26, B - 4)
    # Points that would sit on top of another mark move right until both can be seen.
    taken, moved = [(X(p["first"]), Y(p["value"])) for p in recs], {}

    def dodge(x, y):
        while any(math.hypot(a - x, b - y) < 9 for a, b in taken):
            x += 9
        taken.append((x, y))
        return x

    for p in up:
        if not p["record"]:
            y = Y(p["value"])
            x = moved[p["id"]] = dodge(X(p["first"]), y)
            marks.append(marker(p, x, y, RED, False, extra=anim("pop", at(pts, seg, total, x) + .2)))
            if p["ours"]:
                marks.append(halo(x, y, 11, anim("pop", at(pts, seg, total, x) + .2)))
    for p in lo:
        x = X(p["first"])
        marks.append(marker(p, x, y_low, BLUE, p["record"], extra=anim("pop", at(lpath, lseg, ltotal, x))))
    for p in recs:
        x, y = X(p["first"]), Y(p["value"])
        delay = .4 if p is recs[0] else corner(x, y)
        marks.append(marker(p, x, y, RED, True, extra=anim("pop", delay)))
        if p["ours"]:
            marks.append(halo(x, y, extra=anim("pop", delay + .1)))
    # Reserve the space of every mark before placing any label.
    for p in up + lo:
        x, y = moved.get(p["id"], X(p["first"])), (y_low if p in lo else Y(p["value"]))
        r = 13 if p["ours"] else 7
        labels.block((x - r, x + r, y - r, y + r))
    xa, xb = X(recs[0]["first"]), X(recs[1]["first"])
    plateau = f'{st["years_flat"]} years at 4ᵏ'
    px, py = (xa + xb) / 2 + 10, Y(recs[0]["value"]) + 24
    labels.block((px - len(plateau) * 4.2, px + len(plateau) * 4.2, py - 16, py + 4))
    text = []
    now = recs[-1]
    for p in reversed(recs):
        x, y = X(p["first"]), Y(p["value"])
        last = p is now
        name = f'{p["short"]}, {day(p["first"]).day} {day(p["first"]).strftime("%b")}' if last else p["short"]
        lines = [(up4(p["value"]), 24 if last else 16, "v", .6), (name, 13, "o" if p["ours"] else "n", .56)]
        spots = ("bl", "br", "tl", "tr") if last else ("br", "tr", "bl", "tl")
        placed = labels.place(x, y, lines, spots, force=last, gap=15 if p["ours"] else 10)
        if placed:
            text.append(f'<g{anim("fade", .1 + (.4 if p is recs[0] else corner(x, y)))}>{placed}</g>')
    out.extend(marks)
    out.extend(text)
    # Annotations
    fin = 4.1
    def later(delay, element):
        """Fade an element in. The wrapper keeps the element's own class attribute."""
        return f'<g{anim("fade", delay)}>{element}</g>' if animate else element

    out.append(later(fin, f'<text x="{px:.1f}" y="{py:.1f}" text-anchor="middle" class="sub" font-size="14">{plateau}</text>'))
    low = lrecs[-1]
    out.append(later(1, f'<text x="{x47 + 12:.1f}" y="{y_low - 12:.1f}" class="b" font-size="14">'
                        f'Lower bound √2 ≈ 1.4142 · {esc(low["authors"])} {low["first"][:4]}</text>'))
    out.append(later(.6, f'<text x="{X(up[0]["first"]) + 2:.1f}" y="{Y(1) - 8:.1f}" class="dim" font-size="12">'
                         f'before: C ≥ 1</text>'))
    mid = (level_at(pts, R) + y_low) / 2
    out.append(later(fin, f'<text x="{X("2026-12-12"):.1f}" y="{mid + 5:.1f}" text-anchor="end" class="sub" '
                          f'font-size="16">C lies somewhere in here</text>'))
    # Legend
    ly, lx = H - 30, L
    items = [({"lean": True}, RED, True, "Lean proof"), ({}, RED, True, "Paper or project"),
             ({}, RED, False, "Not a record when it appeared"), ({"conditional": True}, RED, False, "Conditional"),
             ("ours", OURS, False, "This project"), ({}, BLUE, True, "Lower bound")]
    for p, color, filled, label in items:
        out.append(halo(lx + 7, ly - 5, 7.5) if p == "ours" else marker(p, lx + 7, ly - 5, color, filled))
        out.append(f'<text x="{lx+20}" y="{ly}" class="sub" font-size="14">{label}</text>')
        lx += 36 + 7.9 * len(label)
    out.append("</svg>")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- small multiples

def panel_svg(data, spec, w=400, h=270, standalone=True):
    """One problem on the shared coarse time axis: red upper steps, blue lower steps and the gap between them."""
    m = {"l": 40, "r": 18, "t": 14, "b": 30}
    pw, ph = w - m["l"] - m["r"], h - m["t"] - m["b"]
    d0, d1 = spec["domain"]

    def X(text):
        return x_of(day(text), m["l"], pw, MEET_ERAS)

    def Y(v):
        return m["t"] + ph * (1 - (v - d0) / (d1 - d0))

    right, bottom = m["l"] + pw, m["t"] + ph
    up, lo = series(data, spec["upper"]), series(data, spec["lower"])
    recs, lrecs = [p for p in up if p["record"]], [p for p in lo if p["record"]]
    st = meet_status(data, spec)
    o = []
    acc = 0.0
    for i, e in enumerate(MEET_ERAS):
        xa, xb = m["l"] + pw * acc, m["l"] + pw * (acc + e["share"])
        if i % 2:
            o.append(f'<rect x="{xa:.1f}" y="{m["t"]}" width="{xb-xa:.1f}" height="{ph}" fill="#ffffff" fill-opacity=".03"/>')
        acc += e["share"]
    for v, lab in spec["ticks"]:
        o.append(f'<line x1="{m["l"]}" y1="{Y(v):.1f}" x2="{right}" y2="{Y(v):.1f}" stroke="#232730"/>'
                 f'<text x="{m["l"]-8}" y="{Y(v)+4:.1f}" text-anchor="end" fill="#6c727c" font-size="12">{lab}</text>')
    o.append(f'<line x1="{m["l"]}" y1="{bottom}" x2="{right}" y2="{bottom}" stroke="#3a3f4a"/>')
    last = -1e9
    for t in MEET_TICKS:
        d, x = date.fromisoformat(t), x_of(date.fromisoformat(t), m["l"], pw, MEET_ERAS)
        if x - last < 30:
            continue
        last = x
        lab = str(d.year) if d.month == 1 else d.strftime("%b")
        o.append(f'<line x1="{x:.1f}" y1="{bottom}" x2="{x:.1f}" y2="{bottom+4}" stroke="#3a3f4a"/>'
                 f'<text x="{x:.1f}" y="{bottom+18}" text-anchor="middle" fill="#6c727c" font-size="11.5">{lab}</text>')
    pts = steps(recs, lambda p: X(p["first"]), Y, right)
    lpts = steps(lrecs, lambda p: X(p["first"]), Y, right)
    xs = max(pts[0][0], lpts[0][0])
    top = [(xs, level_at(pts, xs))] + [q for q in pts if q[0] > xs]
    base = [q for q in lpts if q[0] > xs]
    o.append(f'<path d="{path_d(top + list(reversed(base)) + [(xs, level_at(lpts, xs))])} Z" '
             f'fill="url(#gap-{spec["id"]})"/>')
    if "before" in spec:
        o.append(f'<path d="{path_d([(X(up[0]["first"]), Y(spec["before"])), (lpts[0][0], Y(spec["before"])), lpts[0]])}" '
                 f'fill="none" stroke="{BLUE}" stroke-width="2" stroke-dasharray="2 4" stroke-linecap="round"/>')
    # Where the lines coincide, nudge the lower one down so both stay visible.
    nudge = 3.5 if st["met"] or math.isclose(recs[-1]["value"], lrecs[-1]["value"]) else 0
    low = [(x, y + (nudge if math.isclose(y, pts[-1][1]) else 0)) for x, y in lpts]
    for a, b in zip(low, low[1:]):
        p = next((q for q in reversed(lrecs) if X(q["first"]) <= a[0] + .05), lrecs[0])
        dash = ' stroke-dasharray="5 4"' if p["slack"] else ""
        o.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{BLUE}" '
                 f'stroke-width="2.5" stroke-linecap="round"{dash}/>')
    o.append(f'<path d="{path_d(pts)}" fill="none" stroke="{RED}" stroke-width="2.5" stroke-linejoin="round"/>')

    def mark(p, x, y, color):
        tip = f'{fmt_day(p["first"])} · {p["authors"]} · {p["text"]}'
        s = marker(p, x, y, color, True, size=.75)
        s = s.replace("/>", f"><title>{esc(tip)}</title></{'path' if p.get('lean') else 'circle'}>", 1)
        return s + (halo(x, y, 9.5) if p["ours"] else "")

    for p in recs:
        o.append(mark(p, X(p["first"]), Y(p["value"]), RED))
    for p in lrecs:
        x = X(p["first"])
        o.append(mark(p, x, level_at(low, x + .01), BLUE))
    # End labels: the current value on each side, or a single badge where they met.
    yr, yb = pts[-1][1], low[-1][1]
    fmt = (lambda p: up4(p["value"])) if spec["id"] == "diagonal" else (lambda p: p["text"])
    lab_lo = "√2" if spec["id"] == "diagonal" else fmt(lrecs[-1])
    if st["met"]:
        xm = X(st["met_at"]["first"])
        o.append(f'<circle cx="{xm:.1f}" cy="{(yr + yb) / 2:.1f}" r="11" fill="none" stroke="#eef0f3" stroke-width="1.6"/>')
        o.append(f'<text x="{xm - 15:.1f}" y="{yr + 26:.1f}" text-anchor="end" fill="#eef0f3" font-size="13" '
                 f'font-weight="600">met</text>')
    else:
        crowded = spec["id"] == "diagonal"
        o.append(f'<text x="{right - (22 if crowded else 2)}" y="{yr + (20 if crowded else -8):.1f}" text-anchor="end" '
                 f'fill="#eef0f3" font-size="13" font-weight="600">{esc(fmt(recs[-1]))}</text>')
        o.append(f'<text x="{right - 2}" y="{yb + 18:.1f}" text-anchor="end" fill="#8fb6ff" font-size="13" '
                 f'font-weight="600">{esc(lab_lo)}</text>')
    defs = (f'<defs><linearGradient id="gap-{spec["id"]}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{RED}" stop-opacity=".22"/>'
            f'<stop offset="1" stop-color="{BLUE}" stop-opacity=".22"/></linearGradient></defs>')
    body = defs + "".join(o)
    if not standalone:
        return body
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" font-family="{FONT}">'
            f'<title>{esc(spec["title"])}: red is the best upper bound over time, blue the best lower bound. '
            f'{esc(st["text"])}.</title>{body}</svg>')


def meet_svg(data, W=1280, H=476):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
           f'aria-labelledby="mt md" font-family="{FONT}">',
           '<title id="mt">Upper bounds fall, lower bounds rise</title>',
           '<desc id="md">Three step charts over time. Diagonal Ramsey base: the upper bound fell from 4 to '
           f'{up4(stats(data)["current"])} while the lower bound stayed √2. R(3,t): the lower constant rose from 1/4 '
           'to 1/2 below the upper constant 1. R(4,t): the lower log power fell from 4 to 2 and met the upper bound.</desc>',
           f'<rect width="{W}" height="{H}" rx="20" fill="{BG}"/>',
           f'<text x="48" y="58" fill="#eef0f3" font-size="30" font-weight="700">Upper bounds fall, lower bounds rise</text>',
           f'<text x="48" y="90" fill="#9aa1ab" font-size="17">Red is the best upper bound at each date, blue the best '
           f'lower bound. Where they meet, the order of growth is known.</text>']
    gap, x = 24, 48
    pw = (W - 2 * 48 - 2 * gap) / 3
    for spec in MEET:
        st = meet_status(data, spec)
        color = "#ffd88a" if st["met"] else "#9aa1ab"
        out.append(f'<text x="{x:.1f}" y="142" fill="#eef0f3" font-size="20" font-weight="600">{esc(spec["title"])}</text>')
        out.append(f'<text x="{x:.1f}" y="168" fill="{color}" font-size="15">{esc(st["text"])}</text>')
        h = int(pw * 270 / 400)
        out.append(f'<svg x="{x:.1f}" y="184" width="{pw:.1f}" height="{h}" viewBox="0 0 400 270">'
                   f'{panel_svg(data, spec, standalone=False)}</svg>')
        x += pw + gap
    ly = H - 30
    out.append(f'<line x1="48" y1="{ly-5}" x2="70" y2="{ly-5}" stroke="{RED}" stroke-width="2.5"/>'
               f'<text x="78" y="{ly}" fill="#9aa1ab" font-size="14">Best upper bound</text>'
               f'<line x1="214" y1="{ly-5}" x2="236" y2="{ly-5}" stroke="{BLUE}" stroke-width="2.5"/>'
               f'<text x="244" y="{ly}" fill="#9aa1ab" font-size="14">Best lower bound</text>'
               f'<line x1="378" y1="{ly-5}" x2="400" y2="{ly-5}" stroke="{BLUE}" stroke-width="2.5" stroke-dasharray="5 4"/>'
               f'<text x="408" y="{ly}" fill="#9aa1ab" font-size="14">Up to a factor (log t)^o(1)</text>'
               f'<text x="{W-48}" y="{ly}" text-anchor="end" fill="#6c727c" font-size="14">Time axis: 1930–2012, 2013–2025 '
               f'and 2026 each get a fixed share</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- README blocks

def readme_block(data):
    st = stats(data)
    up, lo = series(data, "diagonal-upper"), series(data, "diagonal-lower")
    lines = ["<!-- Generated by scripts/progress.py from data/progress.json -->", "",
             "First public | Upper bound on $C$ | Drop | Result | Evidence", "--- | --- | ---: | --- | ---"]
    prev = None
    for p in up:
        if not p["record"]:
            continue
        drop = "" if prev is None else f"−{prev - p['value']:.4f}"
        ev = p["publication"]
        if p["lean"]:
            ev += f' · [Lean]({p["lean"]["url"]})' + (", release pending" if p["lean"].get("pending") else "")
        who = f'[{p["authors"]}]({p["url"]})' + (" · this project" if p["ours"] else "")
        lines.append(f'{fmt_day(p["first"])} | ${p["tex"]}$ | {drop} | {who} | {ev}')
        prev = p["value"]
    others = [p for p in up if not p["record"] and not p["conditional"]]
    cond = [p for p in up if p["conditional"]]
    lines += ["", "Not records when they appeared: " + " · ".join(
        f'[{p["short"]}]({p["url"]}) {p["value"]:.4g} ({fmt_day(p["first"])})' for p in others) + "."]
    if cond:
        lines += ["", "Conditional, not counted: " + " · ".join(
            f'[{p["short"]}]({p["url"]}) {p["text"]} ({fmt_day(p["first"])}). {p["note"]}' for p in cond)]
    lines += pending_line(data, "diagonal-upper")
    lines += ["", "The lower bound has a much shorter history. Its base has not moved since 1947.", "",
              "First public | Lower bound on $C$ | What changed | Result | Evidence", "--- | --- | --- | --- | ---"]
    for p in lo:
        ev = p["publication"] + (f' · [Lean]({p["lean"]["url"]})' if p["lean"] else "")
        who = f'[{p["authors"]}]({p["url"]})' + (" · this project" if p["ours"] else "")
        lines.append(f'{fmt_day(p["first"])} | $\\sqrt2$ | {p["gain"]} | {who} | {ev}')
    lines += pending_line(data, "diagonal-lower")
    lines += ["", f'The current record ${up[-1]["tex"] if up[-1]["record"] else st["current_text"]}$ gives '
              f'$R(k,k)\\le 2^{{({up4(st["exponent"])}+o(1))k}}$. '
              f'It has closed {math.floor(st["gap_closed"] * 100)}% of the distance from 4 down to the lower bound $\\sqrt2$. '
              "Dates mark first public appearance. They may be earlier than the cited version. "
              "[progress.json](data/progress.json) records the source of each date."]
    return "\n".join(lines)


def pending_line(data, sid):
    """Claims that are neither refereed nor checked in Lean. Listed here, never charted."""
    rest = next(s for s in data["series"] if s["id"] == sid)["pending"]
    if not rest:
        return []
    return ["", "Not yet refereed or checked in Lean, so not in the table or the charts: " + " · ".join(
        f'[{p["short"]}]({p["url"]}) {p["text"]} ({fmt_day(p["first"])}, {p["publication"].lower()}'
        + (", conditional" if p["conditional"] else "") + ")" for p in rest) + "."]


def meet_block(data):
    lines = ["<!-- Generated by scripts/progress.py from data/progress.json -->", "",
             '<img src="assets/meet.svg" width="100%" alt="Three step charts of the best upper and lower bounds over time, '
             'for the diagonal Ramsey base, for R(3,t) and for R(4,t).">', ""]
    d, r3, r4 = (meet_status(data, s) for s in MEET)
    latest = series(data, "diagonal-lower")[-1]
    lines.append(f'- **Diagonal.** $\\sqrt2\\le C\\le {up4(d["upper"]["value"])}$. Every lower-bound improvement since '
                 f'1947 changed only the factor in front of $2^{{k/2}}$, most recently [{latest["authors"]}]({latest["url"]}) '
                 f'in {latest["first"] if "-" not in latest["first"] else day(latest["first"]).strftime("%B %Y")}.')
    lines.append(f'- **$R(3,t)$.** $({r3["lower"]["tex"]}+o(1))\\,t^2/\\log t\\le R(3,t)\\le({r3["upper"]["tex"]}+o(1))\\,t^2/\\log t$. '
                 f'The lower constant has doubled since 2013. Shearer\'s upper constant has stood since 1983.')
    met = r4["met_at"]
    lines.append(f'- **$R(4,t)$.** The lower bound rose from $t^3/(\\log t)^4$ in 2023 to $t^3/(\\log t)^{{2+o(1)}}$ in '
                 f'October 2026, and [{met["authors"]}]({met["url"]}) reached $\\Omega(t^3/(\\log t)^2)$ on '
                 f'{fmt_day(met["first"])}. That meets the 1980 upper bound of Ajtai, Komlós and Szemerédi up to a constant factor.')
    return "\n".join(lines)


def ours_block(data):
    rows = [r for r in read("data/results.json") if r.get("ours")]
    rows.sort(key=lambda r: r["date"], reverse=True)
    lines = ["<!-- Generated by scripts/progress.py from data/results.json -->", "",
             "Date | Result | Status | Source", "--- | --- | --- | ---"]
    pins = {q["id"]: q for q in read("data/lean.json")}
    for r in rows:
        status = (f'[Lean]({pin_url(pins[r["id"]])}), {TRUST[pins[r["id"]]["trust"]].lower()}' if r["id"] in pins else
                  "Lean-checked, release pending" if "lean" in r else
                  "Conditional" if r.get("status") == "conditional" else PUB[r["publication"]])
        lines.append(f'{fmt_day(r["date"])} | ${r["claim"]}$ | {status} | [{r["title"]}]({r["url"]})')
    return "\n".join(lines)


def badge(label, message, color):
    def part(t):
        return t.replace("-", "--").replace("_", "__").replace(" ", "%20").replace("≤", "%E2%89%A4")
    return (f"![{label}: {message}](https://img.shields.io/badge/{part(label)}-{part(message)}-{color}"
            "?style=for-the-badge&labelColor=1b1e24)")


def badges(data):
    st = stats(data)
    counts = [("results tracked", str(len(read("data/results.json"))), "4c8dff"),
              ("Lean pins", str(len(read("data/lean.json"))), "4c8dff"),
              ("graph replays", str(len(read("certificates/replays.json"))), "4c8dff")]
    return "\n".join([badge("record", f"C ≤ {up4(st['current'])}", "ff5a4e")] + [badge(*c) for c in counts]
                     + [badge("updated", data["updated"], "3a3f4a")])


def splice(text, name, body):
    a, b = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    i, j = text.index(a) + len(a), text.index(b)
    return text[:i] + "\n" + body + "\n" + text[j:]


def meta(data):
    """Share-card tags for the website, so the numbers in a link preview follow the data."""
    st = stats(data)
    cur = up4(st["current"])
    title = f"After {st['years_flat']} years at 4, the Ramsey base is falling"
    desc = (f"The best known C in R(k,k) ≤ C^k stood at 4 for {st['years_flat']} years. Since 2023 it has fallen to "
            f"{cur}, while the lower bound √2 has not moved. Every result, its source and its Lean proof.")
    tags = [("name", "description", desc), ("property", "og:type", "website"), ("property", "og:title", title),
            ("property", "og:description", desc), ("property", "og:url", SITE),
            ("property", "og:image", SITE + "social-card.png"), ("property", "og:image:width", "1280"),
            ("property", "og:image:height", "640"),
            ("property", "og:image:alt", f"Step chart of the diagonal Ramsey bounds: the upper bound falls from 4 in 1935 "
                                         f"to {cur} in {day(st['current_first']).strftime('%B %Y')}, the lower bound "
                                         f"stays at √2."),
            ("name", "twitter:card", "summary_large_image"), ("name", "twitter:title", title),
            ("name", "twitter:description", f"√2 ≤ C ≤ {cur}: the upper bound on the diagonal Ramsey base keeps "
                                            f"falling. Every result, its source and its Lean proof."),
            ("name", "twitter:image", SITE + "social-card.png")]
    return "\n".join(f'<meta {k}="{v}" content="{esc(c).replace(chr(34), "&quot;")}">' for k, v, c in tags)


def finite():
    """Finite bounds for the site, with Lean and replay status."""
    pins = {p["id"]: p for p in read("data/lean.json")}
    runs = {r["graph"] for r in read("certificates/replays.json")}
    out = []
    for r in read("data/results.json"):
        if r["section"] != "finite":
            continue
        q = pins.get(r["id"])
        out.append({"id": r["id"], "kind": r["kind"], "parameters": r["parameters"], "value": r["value"],
                    "authors": r["authors"], "url": r["url"], "date": r["date"], "publication": PUB[r["publication"]],
                    "graph": r.get("graph", ""), "replayed": r.get("graph") in runs,
                    "lean": "https://github.com/{}/blob/{}/{}".format(q["repository"], q["commit"], q["path"]) if q else ""})
    return out


def pin_url(q):
    return "https://github.com/{}/blob/{}/{}".format(q["repository"], q["commit"], q["path"])


def ours_lean(r, pins):
    """A pinned Lean proof, an unpublished one, or none."""
    if r["id"] in pins:
        q = pins[r["id"]]
        return {"status": TRUST[q["trust"]], "url": pin_url(q), "declaration": q["declaration"]}
    return r.get("lean")


def ours():
    """This project's own results for the website."""
    out = []
    pins = {q["id"]: q for q in read("data/lean.json")}
    for r in sorted((r for r in read("data/results.json") if r.get("ours")), key=lambda r: r["date"], reverse=True):
        out.append({"id": r["id"], "date": r["date"], "section": r["section"], "kind": r["kind"], "claim": r["claim"],
                    "title": r["title"], "url": r["url"], "note": r["note"], "publication": PUB[r["publication"]],
                    "conditional": r.get("status") == "conditional", "lean": ours_lean(r, pins)})
    return out


def outputs(data):
    meet = []
    for spec in MEET:
        st = meet_status(data, spec)
        meet.append({"id": spec["id"], "title": spec["title"], "status": st["text"], "met": st["met"],
                     "svg": panel_svg(data, spec)})
    site = {"updated": data["updated"], "eras": ERAS, "series": data["series"], "stats": stats(data),
            "meet": meet, "ours": ours(), "finite": finite(), "repo": REPO, "site": SITE}
    js = "// Generated by scripts/progress.py. Edit data/*.json instead.\nwindow.RAMSEY = " + \
        json.dumps(site, ensure_ascii=False, indent=1) + ";\n"
    readme = (ROOT/"README.md").read_text(encoding="utf-8")
    for name, body in (("badges", badges(data)), ("progress", readme_block(data)), ("meet", meet_block(data)),
                       ("ours", ours_block(data))):
        readme = splice(readme, name, body)
    page = splice((ROOT/"site/index.html").read_text(encoding="utf-8"), "meta", meta(data))
    return {
        ROOT/"assets/descent.svg": svg_chart(data, animate=True),
        ROOT/"assets/social-card.svg": svg_chart(data, animate=False),
        ROOT/"assets/meet.svg": meet_svg(data),
        ROOT/"site/data.js": js,
        ROOT/"site/index.html": page,
        ROOT/"README.md": readme,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true", help="regenerate the charts, site data and README blocks")
    args = ap.parse_args()
    data = validate(*load())
    for path, text in outputs(data).items():
        if args.write:
            path.parent.mkdir(exist_ok=True)
            path.write_text(text, encoding="utf-8")
        elif not path.exists() or path.read_text(encoding="utf-8") != text:
            sys.exit(f"Missing or stale {path.relative_to(ROOT)}. Run python3 scripts/progress.py --write")
    st = stats(data)
    print(f"{sum(len(s['points']) for s in data['series'])} progress points, record C ≤ {st['current']:.6f}")


if __name__ == "__main__":
    main()
