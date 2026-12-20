"""Validate the progress series and render the record chart, the site data and the README table, offline."""
import argparse
from datetime import date
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/jackal092927/awesome-ramsey-numbers"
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
SERIES_KIND = {"diagonal-upper": ("diagonal", "upper"), "diagonal-lower": ("diagonal", "lower"),
               "r3t-lower": ("off-diagonal", "lower"), "r3t-upper": ("off-diagonal", "upper"),
               "r4t-lower": ("off-diagonal", "lower"), "r4t-upper": ("off-diagonal", "upper")}
PUB = {"preprint": "Preprint", "project": "Project", "journal": "Journal", "database": "Graph database"}
TRUST = {"standard": "Standard axioms", "native (8)": "Standard + 8 native checks", "unspecified": "Unclassified"}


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
        best, points, last = None, [], None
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
            for field in ("text", "short"):
                check(isinstance(p[field], str) and p[field].strip(), f"{ref}: {field}")
            last = first
            lower = s["better"] == "lower"
            record = best is None or (p["value"] < best if lower else p["value"] > best)
            if record:
                best = p["value"]
            item = {
                "id": ref, "first": p["first"], "value": p["value"], "text": p["text"], "tex": p.get("tex", p["text"]),
                "short": p["short"],
                "record": record, "dating": p.get("dating", ""), "authors": r["authors"], "title": r["title"],
                "url": r["url"], "also": r.get("also", ""), "cited": cited, "publication": PUB[r["publication"]],
                "claim": r["claim"], "note": r["note"], "lean": None,
            }
            if ref in pins:
                q = pins[ref]
                item["lean"] = {"declaration": q["declaration"], "trust": TRUST[q["trust"]], "review": q["review"],
                                "url": "https://github.com/{}/blob/{}/{}".format(q["repository"], q["commit"], q["path"])}
            points.append(item)
        out.append({"id": s["id"], "title": s["title"], "better": s["better"], "points": points})
    return {"updated": progress["updated"], "series": out}


def stats(data):
    up = next(s for s in data["series"] if s["id"] == "diagonal-upper")["points"]
    lo = next(s for s in data["series"] if s["id"] == "diagonal-lower")["points"]
    recs = [p for p in up if p["record"]]
    start, now, floor = recs[0], recs[-1], max(p["value"] for p in lo)
    since = [p for p in up if p["first"] >= "2023"]
    year = data["updated"][:4]
    return {
        "start": start["value"], "current": now["value"], "current_text": now["text"], "current_first": now["first"],
        "current_by": now["authors"], "lower": floor,
        "years_flat": day(recs[1]["first"]).year - day(start["first"]).year,
        "since_2023": len(since), "records_since_2023": sum(p["record"] for p in since),
        "this_year": sum(p["first"].startswith(year) for p in up), "year": year,
        "lean": sum(p["lean"] is not None for p in up), "results": len(up),
        "exponent": math.log2(now["value"]), "gap_closed": (start["value"] - now["value"]) / (start["value"] - floor),
        "drop": (start["value"] - now["value"]) / start["value"],
    }


# ---------------------------------------------------------------- SVG chart

def x_of(d, x0, width):
    """Map a date to the piecewise era axis."""
    acc = 0.0
    for e in ERAS:
        a, b = date.fromisoformat(e["start"]), date.fromisoformat(e["end"])
        if d <= b or e is ERAS[-1]:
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


def svg_chart(data, animate=True, W=1280, H=640):
    st = stats(data)
    up = next(s for s in data["series"] if s["id"] == "diagonal-upper")["points"]
    L, R, T, B = 72, W - 64, 214, H - 96
    pw, ph = R - L, B - T
    y_lo, y_hi = 2.86, 4.1

    def X(text):
        return x_of(day(text), L, pw)

    def Y(v):
        return B - (v - y_lo) / (y_hi - y_lo) * ph

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
           f'aria-labelledby="t d" font-family="Inter, -apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif">',
           f'<title id="t">Diagonal Ramsey record: the base C in R(k,k) ≤ C^k fell from 4 to {up4(st["current"])}</title>',
           f'<desc id="d">Step chart of the best known upper bound on the limsup of R(k,k)^(1/k), from Erdős and Szekeres (1935) '
           f'to {esc(st["current_by"])} ({fmt_day(st["current_first"])}). The lower bound √2 lies below the chart.</desc>']
    css = """
.ink{fill:#eef0f3}.sub{fill:#9aa1ab}.dim{fill:#6c727c}.grid{stroke:#232730;stroke-width:1}
.v{font-weight:700;font-size:16px;fill:#eef0f3}.n{font-size:13px;fill:#9aa1ab}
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
    out.append("""<defs>
<radialGradient id="g1" cx="0.12" cy="0.1" r="0.7"><stop offset="0" stop-color="#ff5a4e" stop-opacity=".16"/><stop offset="1" stop-color="#ff5a4e" stop-opacity="0"/></radialGradient>
<radialGradient id="g2" cx="0.95" cy="1" r="0.6"><stop offset="0" stop-color="#4c8dff" stop-opacity=".14"/><stop offset="1" stop-color="#4c8dff" stop-opacity="0"/></radialGradient>
<linearGradient id="fall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff5a4e" stop-opacity=".22"/><stop offset="1" stop-color="#ff5a4e" stop-opacity="0"/></linearGradient>
</defs>""")
    out.append(f'<rect width="{W}" height="{H}" rx="20" fill="#0f1115"/><rect width="{W}" height="{H}" rx="20" fill="url(#g1)"/>'
               f'<rect width="{W}" height="{H}" rx="20" fill="url(#g2)"/>')
    # Header
    out.append(f'<text x="{L}" y="62" class="sub" font-size="17">Awesome Ramsey Numbers · diagonal record</text>')
    out.append(f'<text x="{L}" y="108" class="ink" font-size="38" font-weight="700">R(k,k) ≤ Cᵏ. The best C fell from 4 to {up4(st["current"])}</text>')
    out.append(f'<text x="{L}" y="144" class="sub" font-size="18">The record stood at 4 for {st["years_flat"]} years. '
               f'{st["since_2023"]} results since 2023, {st["this_year"]} of them in {st["year"]}. '
               f'{st["lean"]} of the {st["results"]} upper bounds have Lean proofs.</text>')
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
    for v in (3.0, 3.25, 3.5, 3.75, 4.0):
        out.append(f'<line x1="{L}" y1="{Y(v):.1f}" x2="{R}" y2="{Y(v):.1f}" class="grid"/>')
        out.append(f'<text x="{L-12}" y="{Y(v)+4:.1f}" text-anchor="end" class="dim" font-size="13">{v:g}</text>')
    out.append(f'<line x1="{L}" y1="{B}" x2="{R}" y2="{B}" stroke="#3a3f4a"/>')
    for t in TICKS:
        d = date.fromisoformat(t)
        lab = str(d.year) if d.month == 1 and d.day == 1 else (d.strftime("%b") if d.day == 1 else f"{d.day} Dec")
        x = x_of(d, L, pw)
        out.append(f'<line x1="{x:.1f}" y1="{B}" x2="{x:.1f}" y2="{B+5}" stroke="#3a3f4a"/>'
                   f'<text x="{x:.1f}" y="{B+22}" text-anchor="middle" class="dim" font-size="13">{lab}</text>')
    # Staircase
    recs = [p for p in up if p["record"]]
    end = R
    pts = []
    for i, p in enumerate(recs):
        x, y = X(p["first"]), Y(p["value"])
        if i:
            pts.append((x, pts[-1][1]))
        pts.append((x, y))
    pts.append((end, pts[-1][1]))
    d_path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    total = sum(seg)
    area = d_path + f" L{end:.1f},{B} L{pts[0][0]:.1f},{B} Z"
    fade = ' class="fade" style="animation-delay:3.2s"' if animate else ""
    out.append(f'<path d="{area}" fill="url(#fall)"{fade}/>')
    trace = f' class="trace" style="--len:{total:.0f}"' if animate else ""
    for w, o in ((12, .08), (6, .18)):
        out.append(f'<path d="{d_path}" fill="none" stroke="#ff5a4e" stroke-opacity="{o}" stroke-width="{w}" '
                   f'stroke-linejoin="round" stroke-linecap="round"{trace}/>')
    out.append(f'<path d="{d_path}" fill="none" stroke="#ff5a4e" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"{trace}/>')

    def delay_at(x, y):
        """Seconds until the trace reaches the corner at (x, y)."""
        acc_len = 0.0
        for (a, b), s in zip(zip(pts, pts[1:]), seg):
            if math.isclose(b[0], x, abs_tol=.05) and math.isclose(b[1], y, abs_tol=.05):
                return .4 + 3.6 * (acc_len + s) / total
            acc_len += s
        return .4

    def marker(p, x, y, filled, delay):
        anim = f' class="pop" style="animation-delay:{delay:.2f}s"' if animate else ""
        color = "#ff5a4e" if filled else "none"
        stroke = "#0f1115" if filled else "#9aa1ab"
        sw = 2.5 if filled else 1.6
        if p["lean"]:
            r = 7.5 if filled else 6
            shape = f'<path d="M{x:.1f},{y-r:.1f} L{x+r:.1f},{y:.1f} L{x:.1f},{y+r:.1f} L{x-r:.1f},{y:.1f} Z"'
        else:
            shape = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{6 if filled else 4.5}"'
        return f'{shape} fill="{color}" stroke="{stroke}" stroke-width="{sw}"{anim}/>'

    # Non-records first so record markers sit on top.
    for p in up:
        if not p["record"]:
            x, y = X(p["first"]), Y(p["value"])
            out.append(marker(p, x, y, False, 3.9))
    for i, p in enumerate(recs):
        x, y = X(p["first"]), Y(p["value"])
        delay = .4 if i == 0 else delay_at(x, y)
        out.append(marker(p, x, y, True, delay))
        anim = f' class="fade" style="animation-delay:{delay+.1:.2f}s"' if animate else ""
        value = up4(p["value"])
        last = p is recs[-1]
        lx = x + 10
        if last:
            out.append(f'<g{anim}><text x="{lx:.1f}" y="{y+31:.1f}" class="v" style="font-size:24px">{value}</text>'
                       f'<text x="{lx:.1f}" y="{y+49:.1f}" class="n">{esc(p["short"])}, {day(p["first"]).day} Dec</text></g>')
        else:
            out.append(f'<g{anim}><text x="{lx:.1f}" y="{y+22:.1f}" class="v">{value}</text>'
                       f'<text x="{lx:.1f}" y="{y+38:.1f}" class="n">{esc(p["short"])}</text></g>')
    # Plateau annotation
    xa, xb = X(recs[0]["first"]), X(recs[1]["first"])
    yy = Y(recs[0]["value"]) - 14
    out.append(f'<text x="{(xa+xb)/2+10:.1f}" y="{yy:.1f}" text-anchor="middle" class="sub" font-size="14">{st["years_flat"]} years at 4ᵏ</text>')
    # Legend and footer
    ly = H - 34
    lx = L
    items = [("lean", True, "Lean proof"), ("paper", True, "Paper or project"),
             ("paper", False, "Hollow: not a record when it appeared")]
    for kind, filled, label in items:
        p = {"lean": kind == "lean"}
        out.append(marker(p, lx + 7, ly - 5, filled, 0) .replace(' class="pop" style="animation-delay:0.00s"', ""))
        out.append(f'<text x="{lx+20}" y="{ly}" class="sub" font-size="14">{label}</text>')
        lx += 34 + 8.2 * len(label)
    out.append(f'<text x="{R}" y="{ly}" text-anchor="end" class="dim" font-size="14">Lower bound √2 ≈ 1.414 (Erdős 1947) is far below the chart</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- README table

def readme_block(data):
    st = stats(data)
    up = next(s for s in data["series"] if s["id"] == "diagonal-upper")["points"]
    lines = ["<!-- Generated by scripts/progress.py from data/progress.json -->", "",
             "First public | Upper bound on $C$ | Drop | Result | Evidence", "--- | --- | ---: | --- | ---"]
    prev = None
    for p in up:
        if not p["record"]:
            continue
        drop = "" if prev is None else f"−{prev - p['value']:.4f}"
        ev = p["publication"]
        if p["lean"]:
            ev += f' · [Lean]({p["lean"]["url"]})'
        when = fmt_day(p["first"])
        lines.append(f'{when} | ${p["tex"]}$ | {drop} | [{p["authors"]}]({p["url"]}) | {ev}')
        prev = p["value"]
    others = [p for p in up if not p["record"]]
    lines += ["", "Not records when they appeared: " + " · ".join(
        f'[{p["short"]}]({p["url"]}) {p["value"]:.4g} ({fmt_day(p["first"])})' for p in others) + ".",
        "", f'The current record ${up[-1]["tex"] if up[-1]["record"] else st["current_text"]}$ gives $R(k,k)\\le 2^{{({up4(st["exponent"])}+o(1))k}}$. '
        f'It has closed {math.floor(st["gap_closed"] * 100)}% of the distance from 4 down to the lower bound $\\sqrt2$. '
        "Dates mark first public appearance. They may be earlier than the cited version. "
        "[progress.json](data/progress.json) records the source of each date."]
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


def outputs(data):
    site = {"updated": data["updated"], "eras": ERAS, "series": data["series"], "stats": stats(data),
            "finite": finite(), "repo": REPO, "site": SITE}
    js = "// Generated by scripts/progress.py. Edit data/*.json instead.\nwindow.RAMSEY = " + \
        json.dumps(site, ensure_ascii=False, indent=1) + ";\n"
    readme = (ROOT/"README.md").read_text(encoding="utf-8")
    readme = splice(splice(readme, "badges", badges(data)), "progress", readme_block(data))
    return {
        ROOT/"assets/descent.svg": svg_chart(data, animate=True),
        ROOT/"assets/social-card.svg": svg_chart(data, animate=False),
        ROOT/"site/data.js": js,
        ROOT/"README.md": readme,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true", help="regenerate the chart, site data and README table")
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
