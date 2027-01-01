from copy import deepcopy
from pathlib import Path
import unittest

from tools.batches import (advance, dataset, fingerprint, kr7_plan, KR7, LIMIT, read)
from tools.corpus_validation import coverage, reconcile

FIX = Path("tests/fixtures/resume")


class Inventory(unittest.TestCase):
    def setUp(self):
        self.plan = read(FIX / "plan.json")
        self.digest = fingerprint(FIX / "source.txt")
        self.inv = read(FIX / "inventory.json")
        self.rows = [read(FIX / f"B00{i}.json") for i in (1, 2, 3)]

    def report(self, rows, previous=None):
        state = advance(self.plan, self.digest, rows, previous, self.inv)
        reconciled = reconcile(self.plan, self.inv, state["entries"])
        return state, coverage(state, self.inv, reconciled, dataset(self.digest), LIMIT)

    def test_incomplete_resume(self):
        cut, first = self.report(self.rows[2:])
        self.assertEqual(first["totals"]["missing"], 2)
        self.assertEqual(first["totals"]["notRun"], 3)
        self.assertEqual(self.report(self.rows[:2], cut), self.report(self.rows))
        _, report = self.report(self.rows)
        self.assertEqual(report["dataset"], "PUBLIC_SYNTHETIC")
        self.assertEqual(report["totals"], dict(expected=4, missing=0, unreadable=1,
                                                limited=0, checked=2, excluded=1, notRun=1))
        self.assertEqual(report["wholeDocument"], "NOT_RUN")

    def test_missing_overrides_done(self):
        self.inv["batches"]["B001"]["S05"] = [1, 1]
        state, report = self.report(self.rows)
        self.assertEqual(state["reviewedPages"]["count"], 2)
        self.assertEqual(report["next"], "B001")
        self.assertEqual(report["batches"]["B001"]["status"], "partial")
        self.assertEqual(report["batches"]["B001"]["missing"], ["S05"])

    def test_limit(self):
        self.rows[0]["facts"].update({f"사실{i}": f"정의{i}" for i in range(13)})
        _, report = self.report(self.rows)
        self.assertEqual(report["totals"]["limited"], 2)
        self.assertEqual(report["totals"]["notRun"], 3)
        self.assertEqual(report["totals"]["checked"], 0)

    def test_no_downgrade(self):
        cut, _ = self.report(self.rows[:1])
        with self.assertRaises(ValueError):
            advance(self.plan, self.digest, previous=cut)
        self.inv["batches"]["B002"]["S05"] = [2, 2]
        with self.assertRaises(ValueError):
            self.report(self.rows, cut)

    def test_invalid_inventory(self):
        for key, vals in [("B001", {"S01": [1, 1]}), ("B001", {"S02": [1, 2]}),
                          ("B003", {"S03": [3, 3]}), ("B002", {})]:
            altered = deepcopy(self.inv)
            altered["batches"][key] = vals
            with self.subTest(key=key, vals=vals), self.assertRaises(ValueError):
                advance(self.plan, self.digest, self.rows, inventory=altered)
        self.inv["sourceSha256"] = "0"*64
        with self.assertRaises(ValueError):
            self.report([])

    def test_inventory_without_submissions(self):
        _, report = self.report([])
        self.assertEqual(report["totals"]["notRun"], 4)
        del self.inv["batches"]["B003"]["S04"]
        with self.assertRaisesRegex(ValueError, "마지막 쪽"):
            self.report([])

    def test_hold_must_be_located(self):
        self.rows[1]["unreadable"] = ["S01"]
        with self.assertRaises(ValueError):
            self.report(self.rows)
        self.rows[1]["unreadable"] = ["S02"]
        self.rows[1]["status"] = "done"
        with self.assertRaises(ValueError):
            self.report(self.rows)

    def test_cannot_relabel_source(self):
        self.assertEqual(dataset(KR7), "PRIVATE_KR7")
        self.assertEqual(dataset("a"*64), "PRIVATE_UNVERIFIED")
        plan = kr7_plan("1", "A")
        plan["sourceSha256"] = self.digest
        with self.assertRaisesRegex(ValueError, "KR7"):
            advance(plan, self.digest)
        plan["edition"] = "가상"
        with self.assertRaisesRegex(ValueError, "KR7"):
            advance(plan, self.digest)
