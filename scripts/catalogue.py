"""Validate the evidence index and render the GitHub topic pages, offline."""
import argparse
import json
from datetime import date
from pathlib import Path
import re
import sys
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    "diagonal": ("Diagonal Ramsey numbers",
        r"Write $C_R=\limsup_{k\to\infty}R(k,k)^{1/k}$. Bounds with an unspecified threshold apply for sufficiently large $k$. An estimate on the limsup alone need not hold at its endpoint for every large $k$. The symbol $c$ denotes a positive constant that can change between papers.",
        {"upper": "Upper bounds", "lower": "Lower bounds"}),
    "off-diagonal": ("Off-diagonal Ramsey numbers",
        r"Use natural logarithms. For the fixed-parameter bounds, $s$ stays constant and $t$ tends to infinity. In the last section both arguments grow.",
        {"upper": "Fixed-parameter upper bounds", "lower": "Fixed-parameter lower bounds", "ratio": "Fixed ratios"}),
    "finite": ("Finite Ramsey numbers",
        r"An $n$-vertex graph avoiding a clique of size $r$ and an independent set of size $s$ proves $R(r,s)\ge n+1$. The exact-value dates below refer to formalizations. Multiple rows for a pair preserve the history of a bound.",
        {"exact": "Exact values formalized in Lean", "lower": "Lower bounds and witnesses", "upper": "Upper bounds"}),
    "complexity": ("Ramsey complexity",
        "Search takes an input graph. Graph certification fixes a graph and a proof system. Exact evaluation asks for the integer R(k,k) given k. The bounds here concern the models in the cited papers.",
        {"search": "Constructive search", "proof": "Proof complexity", "connection": "Graph products and communication"})
}
PUB = {"preprint":"Preprint", "project":"Project", "journal":"Journal", "database":"Graph database"}
TRUST = {"standard":"Standard axioms", "native (8)":"Standard + 8 native checks", "unspecified":"Unclassified"}


def check(test, msg):
    if not test:
        raise ValueError(msg)


def unique(items, key):
    out = {x[key]: x for x in items}
    check(len(out) == len(items), f"duplicate {key}")
    return out


def valid_path(value):
    return bool(re.fullmatch(r"[a-zA-Z0-9_./-]+", value)) and not value.startswith("/") and ".." not in value


def proofs_by_id(proofs):
    return {p["id"] for p in proofs}


def evidence(r):
    """Labels for a result's status that are not covered by pinned Lean or graph checks."""
    out = []
    if r.get("status") == "conditional":
        out.append("Conditional")
    if "lean" in r:
        out.append("Lean, release pending")
    if r.get("ours"):
        out.append("This project")
    return out


def load():
    def read(name):
        return json.loads((ROOT/name).read_text(encoding="utf-8"))
    return read("data/results.json"), read("data/lean.json"), read("certificates/replays.json")


def validate(records, proofs, checks):
    rows, lean, runs = unique(records, "id"), unique(proofs, "id"), unique(checks, "graph")
    check(rows and lean and runs, "empty index")
    seen = set()
    limits = {}
    for key, r in rows.items():
        check(re.fullmatch(r"[a-z0-9-]+", key), key)
        for field in ("date", "claim", "note", "authors", "title", "url", "publication", "kind", "section"):
            t = r[field]
            check(isinstance(t, str) and t.strip() and "\n" not in t and "|" not in t, f"{key}: invalid {field}")
        check(r["publication"] in PUB and r["kind"] in PAGES[r["section"]][2], key)
        check(re.fullmatch(r"\d{4}(-\d\d(-\d\d)?)?", r["date"]), key)
        date.fromisoformat(r["date"] + "-01" * (2 - r["date"].count("-")))
        for url in [r["url"]] + ([r["also"]] if "also" in r else []):
            u = urlparse(url)
            check(u.scheme == "https" and u.hostname and not any(c.isspace() for c in url), key)
        check(r.get("ours", True) is True and r.get("status", "conditional") == "conditional", f"{key}: invalid flag")
        if "lean" in r:
            q = r["lean"]
            check(key not in proofs_by_id(proofs) and r.get("ours") and q["trust"] in TRUST and q["declaration"]
                  and q["status"] == "release pending", f"{key}: unpublished Lean proof")
        if r["section"] == "finite":
            a, b = r["parameters"]
            val = r["value"]
            check(all(type(i) is int for i in (a, b, val)) and 2 <= a <= b <= val, key)
            sign = {"upper":r"\le", "lower":r"\ge", "exact":"="}[r["kind"]]
            check(r["claim"] == f"R({a},{b}){sign}{val}", f"{key}: statement mismatch")
            x = limits.setdefault((a, b), [0, float("inf")])
            if r["kind"] != "upper":
                x[0] = max(x[0], val)
            if r["kind"] != "lower":
                x[1] = min(x[1], val)
            check(x[0] <= x[1], f"{key}: contradictory bounds")
        if "graph" in r:
            gid = r["graph"]
            check(r["section"] == "finite" and r["kind"] == "lower" and gid not in seen, key)
            check(re.fullmatch(r"[1-9]\d*-[1-9]\d*-[1-9]\d*-[1-9]\d*", gid), key)
            check([a,b,val-1] == list(map(int, gid.split("-")[:3])), f"{key}: graph order mismatch")
            check(r["url"] == f"https://www.ramseygraphs.org/graph/{gid}", key)
            seen.add(gid)
    for k, p in lean.items():
        check(k in rows and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", p["repository"]), k)
        check(re.fullmatch("[0-9a-f]{40}", p["commit"]), f"{k}: unpinned revision")
        check(valid_path(p["path"]) and p["path"].endswith(".lean") and p["declaration"], k)
        check(p["trust"] in TRUST and p["replayed"] is False, f"{k}: Lean replay needs a separate receipt")
        check(p["review"] in {"source inspected", "audit script inspected", "audit output inspected", "author report"}, k)
        if p["review"].startswith("audit "):
            check("audit" in p and valid_path(p["audit"]), k)
        if "audit" in p:
            check(valid_path(p["audit"]), k)
    for gid, run in runs.items():
        date.fromisoformat(run["checked"])
        n = int(gid.split("-")[2])
        check(gid in seen and re.fullmatch("[0-9a-f]{64}", run["sha256"]), gid)
        check(type(run["edges"]) is int and 0 <= run["edges"] <= n*(n-1)//2, gid)
    return rows, lean, runs


def link(p, key="path"):
    return "https://github.com/{}/blob/{}/{}".format(p["repository"], p["commit"], p[key])


def page(title, lead):
    return ["<!-- Generated by scripts/catalogue.py -->", "", "[Awesome Ramsey Numbers](../README.md) · [Evidence guide](../CONTRIBUTING.md)","",f"# {title}","",lead,""]


def pages(rows, lean, runs):
    output = {}
    for section, (title, lead, groups) in PAGES.items():
        lines = page(title, lead)
        if section == "finite":
            lines += ["[Reproduce the graph checks](../certificates/README.md)",""]
        for kind, group in groups.items():
            lines += [f"## {group}", "", "Date | Claim | Authors and source | Evidence | Scope",
                      "--- | --- | --- | --- | ---"]
            subset = [r for r in rows.values() if r["section"] == section and r["kind"] == kind]
            def order(r):
                if section == "finite":
                    return (*r["parameters"],r["value"])
                return (r["date"],)
            for r in sorted(subset, key=order):
                ev = PUB[r["publication"]]
                if r["id"] in lean:
                    ev += f' · [Lean]({link(lean[r["id"]])})'
                if r.get("graph") in runs:
                    ev += " · [Replayed](../certificates/README.md)"
                ev = " · ".join([ev] + evidence(r))
                source = f'[{r["authors"]}]({r["url"]})'
                if "also" in r:
                    source += f' · [more]({r["also"]})'
                lines.append(f'{r["date"]} | ${r["claim"]}$ | {source} | {ev} | {r["note"]}')
            lines.append("")
        output[section] = lines
    lines = page("Lean formalizations",
        "Follow a declaration to its source at a fixed commit. Trust information comes from the linked projects. No Lean build has been independently replayed here. A recorded axiom list, an audit script and an author’s description provide different evidence.")
    lines += ["The standard axiom set consists of propext, Classical.choice and Quot.sound. The native checks also trust compiled evaluation. A declaration can use such checks transitively. To establish scope, compare the graph definition and theorem type before inspecting axiom output.", "",
              "Claim | Declaration at pinned commit | Reported dependencies | Evidence", "--- | --- | --- | ---"]
    for key, p in lean.items():
        review = f'[{p["review"]}]({link(p,"audit")})' if "audit" in p else f'[{p["review"]}](https://github.com/{p["repository"]}/tree/{p["commit"]})'
        lines.append(f'${rows[key]["claim"]}$ | [`{p["declaration"]}`]({link(p)}) | {TRUST[p["trust"]]} | {review}')
    lines += ["", "This project's own declaration `Tuned.final_bound` gives $C_R<2.9818636603802120$. Its repository rebuilds it, together with the Swarm Math and Grenfell modules it imports, from the pinned upstream commits. That is the maintainers' own build of their own result, so it is not marked as replayed. See [this project's results](../ours/README.md).",
              "", "## How the proofs are related", "",
              "- Lu and Wang study descent with a retained set. Their method-specific lower certificate concerns the proof system.",
              "- Tanaka’s simultaneous neighbourhoods feed into Grenfell’s row bound. Grenfell’s pooled-prices proof instead imports Swarm Math. These have different upstream dependencies.", "",
              "[Machine-readable pins](../data/lean.json) · [Rebuild tasks](../research-agenda/README.md)", ""]
    output["formalizations"] = lines
    lines = page("Replaying finite lower bounds",
        "These public witnesses passed the local graph checks. Each row pins the public graph6 payload by SHA-256 after removal of a single optional line ending. Graphs remain with the original repository. Full digests and dates are in [replays.json](replays.json).")
    lines += ["Graph | Bound | Edges | SHA-256 prefix | Input", "--- | --- | ---: | --- | ---"]
    for gid, run in runs.items():
        r = next(r for r in rows.values() if r.get("graph") == gid)
        lines.append(f'[{gid}]({r["url"]}) | ${r["claim"]}$ | {run["edges"]:,} | `{run["sha256"][:16]}` | [graph6]({r["url"]}/graph6.g6)')
    lines += ["","## Run the checks","", "Use Python 3.10 or later at the project root. The first command checks one public graph. The second fetches all pinned inputs. The third reads files already saved as GRAPH-ID.g6.", "",
              "```sh", "python3 scripts/witness.py --fetch 6-8-137-1",
              "python3 scripts/witness.py --fetch", "python3 scripts/witness.py --input-dir ./graphs", "```", "",
              "The solver decodes one graph, checks its order and edge count, and searches both colours. Greedy colouring bounds the clique number of each candidate prefix. The search branches on the last vertex in that order. A prefix with fewer colours than vertices required for the clique can be skipped.", "",
              "PASS excludes both forbidden sets. REJECT indicates a pin mismatch, invalid input or a forbidden set. UNKNOWN includes download failures and timeouts. The default budget is 120 seconds per graph, shared by both searches. Change it with `--seconds`. A successful run establishes the lower bound only. It gives no upper bound or priority claim.", ""]
    output["certificates"] = lines
    return {ROOT/name/"README.md": "\n".join(lines) for name, lines in output.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true", help="regenerate topic pages")
    args = ap.parse_args()
    rows, lean, runs = validate(*load())
    for path, text in pages(rows, lean, runs).items():
        if args.write:
            path.parent.mkdir(exist_ok=True)
            path.write_text(text, encoding="utf-8")
        elif not path.exists() or path.read_text(encoding="utf-8") != text:
            sys.exit(f"Missing or stale {path.relative_to(ROOT)}. Run python3 scripts/catalogue.py --write")
    print(f"{len(rows)} records, {len(lean)} Lean declarations, {len(runs)} graph replays")


if __name__ == "__main__":
    main()
