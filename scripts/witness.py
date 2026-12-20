"""Check negative clique claims on a graph and its complement. Python 3.10+."""
import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from time import monotonic
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "certificates/replays.json"
MAX_BYTES = 24000


def decode(raw):
    """One headerless graph6 record with optional LF or CRLF. Reject padding errors."""
    data = raw.removesuffix(b"\n").removesuffix(b"\r") if raw.endswith(b"\n") else raw
    if not data or len(data) > MAX_BYTES or any(not 63 <= c <= 126 for c in data):
        raise ValueError("expected one printable graph6 record")
    vals = [c - 63 for c in data]
    n, offset = vals[0], 1
    if n == 63:
        if len(vals) < 4 or vals[1] == 63:
            raise ValueError("unsupported graph6 header")
        n, offset = (vals[1] << 12) + (vals[2] << 6) + vals[3], 4
        if n < 63:
            raise ValueError("nonminimal graph6 header")
    size = n * (n - 1) // 2
    if not 1 <= n <= 512 or len(vals) != offset + (size + 5) // 6:
        raise ValueError("unsupported order or wrong length")
    if vals[-1] & ((1 << (-size % 6)) - 1):
        raise ValueError("nonzero padding")
    adj = [0] * n
    p = 0
    for j in range(n):
        for i in range(j):
            if (vals[offset + p // 6] >> (5 - p % 6)) & 1:
                adj[i] |= 1 << j
                adj[j] |= 1 << i
            p += 1
    return adj, hashlib.sha256(data).hexdigest()


def complement(adj):
    mask = (1 << len(adj)) - 1
    return [mask ^ (1 << i) ^ row for i, row in enumerate(adj)]


def clique(adj, k, deadline=math.inf):
    """Return vertices of one k-clique, or None after exhaustive exclusion."""
    if k < 1:
        raise ValueError("k must be positive")

    def branch(candidates, need):
        if monotonic() >= deadline:
            raise TimeoutError("search budget exhausted")
        if candidates.bit_count() < need:
            return None
        if need == 1:
            return [(candidates & -candidates).bit_length() - 1]
        # Color each successive maximal independent set with a fresh color.
        # Record each vertex with an upper bound on the clique size of its prefix.
        todo, bound, order = candidates, 0, []
        while todo:
            bound += 1
            available = todo
            while available:
                bit = available & -available
                v = bit.bit_length() - 1
                todo ^= bit
                available = (available ^ bit) & ~adj[v]
                if bound >= need:
                    order.append(v)
        # The omitted prefix has < need colors. Branch on the last vertex of
        # each possible clique, retaining exactly its earlier neighbors.
        for v in reversed(order):
            candidates ^= 1 << v
            nodes = branch(candidates & adj[v], need - 1)
            if nodes is not None:
                return nodes + [v]
        return None

    return branch((1 << len(adj)) - 1, k)


def evaluate(gid, raw, seconds=120, expected=None):
    if not re.fullmatch(r"[1-9]\d*-[1-9]\d*-[1-9]\d*-[1-9]\d*", gid):
        raise ValueError("invalid graph id")
    r, s, n, _ = map(int, gid.split("-"))
    adj, digest = decode(raw)
    if len(adj) != n or not 2 <= r <= s <= n:
        raise ValueError("id does not match graph or parameters")
    facts = dict(graph=gid, sha256=digest, edges=sum(row.bit_count() for row in adj) // 2)
    if expected is not None and any(expected[k] != v for k, v in facts.items()):
        raise ValueError("graph differs from the pinned witness")
    if not 0 < seconds < math.inf:
        raise ValueError("budget must be finite and positive")
    deadline = monotonic() + seconds
    for kind, graph, k in [("clique", adj, r), ("independent set", complement(adj), s)]:
        bad = clique(graph, k, deadline)
        if bad is not None:
            raise ValueError(f"forbidden {kind} {bad}")
    return facts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--fetch", action="store_true", help="fetch public graph6 files by graph ID")
    mode.add_argument("--input-dir", type=Path, help="read GRAPH-ID.g6 files offline")
    p.add_argument("--seconds", type=float, default=120, help="budget per graph, both searches combined")
    p.add_argument("graphs", nargs="*", help="graph IDs, default all pinned graphs")
    args = p.parse_args()
    items = {x["graph"]: x for x in json.loads(MANIFEST.read_text())}
    rc = 0
    for gid in args.graphs or items:
        if gid not in items or not re.fullmatch(r"\d+-\d+-\d+-\d+", gid):
            p.error(f"unknown graph {gid}")
        try:
            if args.fetch:
                url = f"https://www.ramseygraphs.org/graph/{gid}/graph6.g6"
                with urlopen(url, timeout=30) as response:
                    raw = response.read(MAX_BYTES + 1)
            else:
                raw = (args.input_dir / (gid + ".g6")).read_bytes()
            evaluate(gid, raw, args.seconds, items[gid])
        except (OSError, TimeoutError) as err:
            print("UNKNOWN", gid, err, file=sys.stderr)
            rc = max(1, rc)
        except (ValueError, KeyError) as err:
            print("REJECT", gid, err, file=sys.stderr)
            rc = 2
        else:
            r, s, n, _ = map(int, gid.split("-"))
            print(f"PASS {gid}  R({r},{s}) >= {n+1}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
