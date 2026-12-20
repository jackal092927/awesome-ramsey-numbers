import re
import unittest
from itertools import combinations
from scripts import catalogue, witness


class Catalogue(unittest.TestCase):
    def setUp(self):
        self.data = catalogue.load()

    def test_generated_pages(self):
        for path, body in catalogue.pages(*catalogue.validate(*self.data)).items():
            self.assertEqual(path.read_text(encoding="utf-8"), body)

    def test_duplicate_id(self):
        self.data[0].append(self.data[0][0].copy())
        with self.assertRaises(ValueError):
            catalogue.validate(*self.data)

    def test_wrong_order(self):
        r = next(x for x in self.data[0] if "graph" in x)
        r["value"] += 1
        r["claim"] = r["claim"].replace("61", "62")
        with self.assertRaises(ValueError):
            catalogue.validate(*self.data)

    def test_contradictory_bounds(self):
        r = next(x for x in self.data[0] if x["id"] == "am")
        r.update(value=42, claim=r"R(5,5)\le42")
        with self.assertRaises(ValueError):
            catalogue.validate(*self.data)

    def test_unpinned_lean(self):
        self.data[1][0]["commit"] = "main"
        with self.assertRaises(ValueError):
            catalogue.validate(*self.data)

    def test_unsupported_replay(self):
        self.data[1][0]["replayed"] = True
        with self.assertRaises(ValueError):
            catalogue.validate(*self.data)

    def test_local_links(self):
        for md in catalogue.ROOT.rglob("*.md"):
            for url in re.findall(r"\]\(([^)\n]+)\)", md.read_text(encoding="utf-8")):
                if url.startswith(("https://", "#")):
                    continue
                target = (md.parent / url.split("#")[0]).resolve()
                self.assertTrue(target.is_relative_to(catalogue.ROOT) and target.is_file(), (md, url))


class Graphs(unittest.TestCase):
    def test_cycle(self):
        # Dhc encodes the 5-cycle 0-1-2-3-4-0.
        facts = witness.evaluate("3-3-5-1", b"Dhc")
        self.assertEqual(facts["edges"], 5)
        self.assertEqual(facts, witness.evaluate("3-3-5-1", b"Dhc\r\n", expected=facts))
        with self.assertRaisesRegex(ValueError, "pinned"):
            witness.evaluate("3-3-5-1", b"Dhc", expected=dict(facts, sha256="0"*64))

    def test_both_colours(self):
        for raw, reason in [(b"Bw", "clique"), (b"B?", "independent set")]:
            with self.subTest(raw=raw):
                # Three vertices need three bits plus zero padding.
                with self.assertRaisesRegex(ValueError, reason):
                    witness.evaluate("3-3-3-1", raw)

    def test_graph6_rejections(self):
        for bad in (b"", b"D", b"Dhc!", b"Dhd", b"Dhc\nDhc", b"~??Dhc", b"B~", b"~~"):
            with self.subTest(raw=bad), self.assertRaises(ValueError):
                witness.decode(bad)

    def test_extended_header(self):
        graph, _ = witness.decode(b"~??~" + b"?" * 326)
        self.assertEqual(graph, [0]*63)

    def test_timeout(self):
        with self.assertRaises(TimeoutError):
            witness.clique([0, 0, 0], 3, deadline=-1)

    def test_all_graphs_through_five(self):
        for n in range(1, 6):
            edges = list(combinations(range(n), 2))
            for mask in range(1 << len(edges)):
                adj = [0]*n
                for j, (a, b) in enumerate(edges):
                    if mask & (1 << j):
                        adj[a] |= 1 << b
                        adj[b] |= 1 << a
                self.assertEqual(witness.complement(witness.complement(adj)), adj)
                for k in range(1, n+2):
                    def complete(vs):
                        return all(adj[a] & (1 << b) for a, b in combinations(vs, 2))
                    found = witness.clique(adj, k)
                    expected = any(complete(vs) for vs in combinations(range(n), k))
                    self.assertEqual(expected, found is not None, (adj, k))
                    if found is not None:
                        self.assertEqual(len(set(found)), k)
                        self.assertTrue(complete(found))


if __name__ == "__main__":
    unittest.main()
