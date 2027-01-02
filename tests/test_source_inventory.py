from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import inventory as inv


D = Path("examples/inventory")


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.plan = inv.parse((D/"plan.json").read_bytes())
        self.ledger = (D/"ledger.json").read_bytes()
        self.raw = (D/"units.jsonl").read_bytes()
        self.review = inv.parse((D/"review.json").read_bytes())
        self.units = inv.parse(self.raw, "units.jsonl")
        self.rows = inv.parse((D/"source-map.jsonl").read_bytes(), "map.jsonl")
        self.lock = inv.freeze(self.ledger, self.raw, self.review, self.plan)

    def test_export(self):
        report = inv.report(self.lock, self.rows)
        self.assertEqual(report["connected"], ["S01", "S02"])
        self.assertEqual(report["excluded"], ["S03"])
        self.assertEqual(report["missingCount"], 0)
        exported = inv.export(self.lock)
        self.assertEqual(exported["batches"]["B001"], {"S01": [1, 2]})
        inv.batches.reconcile(self.plan, exported, {})

    def test_draft(self):
        draft = inv.freeze(self.ledger, self.raw, None, self.plan)
        self.assertIsNone(inv.export(draft))
        self.assertIsNone(inv.report(draft, [])["missingCount"])
        self.assertEqual(inv.report(draft, self.rows)["status"], "partial")

    def test_subset(self):
        raw = inv.encode(self.units[1:], True)
        reviewed = dict(self.review, pages=[2], unitsSha256=inv.digest(raw))
        lock = inv.freeze(self.ledger, raw, reviewed, self.plan)
        self.assertIsNone(inv.export(lock))
        self.assertEqual(inv.report(lock, self.rows[1:])["outsidePages"], [1])

    def test_held(self):
        self.units[0]["holdReason"] = "재판독"
        raw = inv.encode(self.units, True)
        lock = inv.freeze(self.ledger, raw, dict(self.review, unitsSha256=inv.digest(raw)), self.plan)
        self.assertIsNone(inv.export(lock))
        with self.assertRaises(ValueError):
            inv.report(lock, self.rows)
        result = inv.report(lock, self.rows[1:])
        self.assertEqual(result["followup"]["S01"]["action"], "원문 재판독")
        self.assertIsNone(result["missingCount"])

    def test_tamper(self):
        with TemporaryDirectory(dir=".") as root:
            path = Path(root).resolve().relative_to(Path.cwd())
            raw = inv.encode(self.lock)
            (path/"lock.json").write_bytes(raw+b" ")
            args = inv.argparse.Namespace(out=path.parent/(path.name+"-audit"), command="check",
                                          inventory=path, sha256=inv.digest(raw))
            with self.assertRaisesRegex(ValueError, "해시"):
                inv.run(args)

            (path/"lock.json").write_bytes(raw)
            (path/"inventory.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "내보내기"):
                inv.run(args)

    def test_invalid_ledger(self):
        ledger = inv.parse(self.ledger)
        for bad in (dict(ledger, edition="other"), dict(ledger, sourceSha256="f"*64),
                    dict(ledger, pages=ledger["pages"]*2), dict(ledger, excerptSha256="c"*64),
                    dict(ledger, pages=ledger["pages"][::-1])):
            with self.assertRaises(ValueError):
                inv.freeze(inv.encode(bad), self.raw, None, self.plan)

    def test_invalid_units(self):
        u = self.units[0]
        for rows in ([u, u], [dict(u, locations=u["locations"][::-1])],
                     [dict(u, locations=[])], [dict(u, previousIds=["S01"])]):
            with self.assertRaises(ValueError):
                inv.freeze(self.ledger, inv.encode(rows, True), None, self.plan)
        with self.assertRaises(ValueError):
            inv.freeze(self.ledger, self.raw+b"\n", self.review, self.plan)

    def test_invalid_map(self):
        u = self.rows[0]
        for rows in ([u, u], [dict(u, location="기타")], [dict(u, quote="수정")],
                     [dict(u, unitId="S99")], [dict(u, ruleIds=[])],
                     [dict(self.rows[2], factIds=["접수"])]):
            with self.assertRaises(ValueError):
                inv.report(self.lock, rows)

    def test_unlinked(self):
        self.rows[0].update(ruleIds=[], interpretationIds=[])
        result = inv.report(self.lock, self.rows)
        self.assertEqual(result["unlinked"], ["S01"])
        self.assertEqual(result["status"], "partial")
