from itertools import product
import unittest
from pathlib import Path

from tools.concepts import inspect_graph, review, read_json


class Concepts(unittest.TestCase):
    def setUp(self):
        self.data = read_json(Path("examples/concepts.json"))
        self.edges = self.data["relations"]
        self.terms = self.data["concepts"]

    def run_review(self):
        return review(Path("examples/translation"), self.data)

    def test_scoped_homonyms_and_conflict(self):
        result = self.run_review()
        self.assertEqual(result["homonyms"], {"접수": ["C1", "C4"]})
        self.assertEqual(result["pending"], ["R2"])
        self.assertEqual(result["anchors"]["S09"]["location"], "9행")
        self.assertEqual(result["findings"], [dict(code="EMPTY_CONCEPT", concept="C2",
                                                   left=[], right=["R1"], disjoint="R3")])

    def test_no_implicit_merge(self):
        self.edges[2]["from"] = "C3"
        self.assertFalse(self.run_review()["findings"])
        self.edges[1].update(kind="equivalent")
        with self.assertRaises(ValueError):
            self.run_review()
        self.edges[1]["approvedBy"] = "가상 검토자"
        result = self.run_review()
        self.assertFalse(result["pending"])
        self.assertEqual([f["concept"] for f in result["findings"]], ["C1", "C2", "C3"])
        self.assertIn("C3", result["concepts"])

    def test_indirect_empty(self):
        self.edges[1].update(kind="subset", to="C2")
        self.edges[2]["from"] = "C3"
        self.assertEqual(self.run_review()["findings"][0]["right"], ["R2", "R1"])

    def test_cycle(self):
        self.edges[0].update(kind="depends", to="C3")
        self.edges[2].update(kind="depends", **{"from": "C1", "to": "C2"})
        self.assertFalse(self.run_review()["findings"])
        self.edges[1].update(kind="equivalent", approvedBy="가상 검토자")
        self.assertEqual(self.run_review()["findings"][0],
                         dict(code="DEFINITION_CYCLE", concept="C1", path=["R3", "R1", "R2"]))

    def test_pure_definition_cycle(self):
        self.edges[0]["kind"] = "depends"
        self.edges[2].update(kind="depends", **{"from": "C1", "to": "C2"})
        self.assertEqual(len(self.run_review()["findings"]), 2)

    def test_wrong_edition(self):
        for key in ("edition", "sourceId", "mapSha256"):
            original = self.data[key]
            self.data[key] = "other"
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.run_review()
            self.data[key] = original

    def test_reject_invalid_links(self):
        for row, key, value in [
                (self.terms[0], "id", "C2"), (self.terms[0], "factId", "F02"),
                (self.terms[0], "definition", "변경"), (self.edges[0], "unitId", "S999"),
                (self.edges[0], "to", "C4"), (self.edges[0], "to", "C9"),
                (self.edges[0], "kind", "other"), (self.edges[0], "id", "R3")]:
            original = row[key]
            row[key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.run_review()
            row[key] = original

    def test_clean(self):
        del self.edges[1:]
        del self.terms[2:]
        self.assertEqual(self.run_review()["status"], "CHECKED")

    def test_against_membership_enumeration(self):
        # Independently try all memberships for a single hypothetical object.
        nodes = "ABC"
        terms = {n: dict(scope="x") for n in nodes}
        pairs = [(a, b) for a in nodes for b in nodes if a != b]
        predicates = {
            "subset": lambda x, y: not x or y,
            "equivalent": lambda x, y: x == y,
            "disjoint": lambda x, y: not (x and y),
            "candidate": lambda x, y: True,
        }
        for kinds in product(predicates, repeat=len(pairs)):
            edges = {str(i): {"kind": kind, "from": a, "to": b}
                     for i, ((a, b), kind) in enumerate(zip(pairs, kinds))}
            found = {f["concept"] for f in inspect_graph(terms, edges)[0]}
            possible = set()
            for bits in product([False, True], repeat=len(nodes)):
                member = dict(zip(nodes, bits))
                if all(predicates[k](member[a], member[b]) for (a, b), k in zip(pairs, kinds)):
                    possible.update(n for n in nodes if member[n])
            self.assertEqual(found, set(nodes) - possible, kinds)
