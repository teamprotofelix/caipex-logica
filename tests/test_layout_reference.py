"""P52 geometry, pinned evidence and indirect holds."""
from hashlib import sha256
from pathlib import Path
import unittest

from tools.source_audit import blocked_layout_units, layout_problems
from tools.source_map import check_layout, compare_reference, read_json, read_units


class Reference(unittest.TestCase):
    def setUp(self):
        root = Path("examples/layout")
        self.raw = (root/"layout.json").read_bytes()
        self.pin = sha256(self.raw).hexdigest()
        self.ledger = read_json(root/"ledger.json")
        self.progress = read_json(root/"progress.json")
        self.rows = self.progress["inventory"]
        self.units = read_units(root)

    def check(self):
        check_layout(self.units, self.progress, self.ledger)
        compare_reference(self.progress, self.raw, self.pin)

    def test_complete(self):
        self.check()

    def test_remove_from_both_copies(self):
        for i in (5, 4, 10):
            with self.subTest(i=i):
                uid = self.rows.pop(i)["unitId"]
                self.units.pop(i)
                self.progress["units"].pop(uid)
                with self.assertRaisesRegex(ValueError, uid):
                    self.check()
                self.setUp()

    def test_reverse_in_both_copies(self):
        for rows in [self.rows, self.units]:
            rows[8]["layout"]["refs"].reverse()
        with self.assertRaisesRegex(ValueError, "S09 화살표 방향"):
            self.check()

    def test_changed_pin(self):
        self.raw += b" "
        with self.assertRaisesRegex(ValueError, "해시"):
            self.check()

    def test_changed_scope(self):
        self.progress["next"] = "다시 판독"
        with self.assertRaisesRegex(ValueError, "진행"):
            self.check()

    def test_missing_row_reference(self):
        for rows in [self.rows, self.units]:
            rows[3]["layout"]["refs"] = ["S02"]
        with self.assertRaisesRegex(ValueError, "머리글"):
            self.check()

    def test_short_row_span(self):
        for rows in [self.rows, self.units]:
            rows[2]["layout"]["cell"]["rowSpan"] = 1
            rows[4]["layout"]["refs"] = ["S02"]
        with self.assertRaisesRegex(ValueError, "행 머리글 범위"):
            self.check()

    def test_indirect_hold(self):
        for blocker, affected in [("S01", ["S01", "S03", "S04", "S05", "S06"]),
                                  ("S06", ["S04", "S06"]), ("S11", ["S10", "S11"]),
                                  ("S07", ["S07", "S09"])]:
            with self.subTest(blocker=blocker):
                self.progress["units"][blocker] = "blocked"
                self.assertEqual(blocked_layout_units(self.progress), affected)
                result = check_layout(self.units, self.progress, self.ledger)
                self.assertEqual(result["status"], "partial")
                self.assertEqual(result["blockedRuleUnits"], affected)
                self.units[int(affected[-1][1:])-1]["ruleIds"] = ["R1"]
                self.assertIn(affected[-1], layout_problems(self.units, self.progress))
                self.setUp()

    def test_note_blocks_parent_rule(self):
        self.rows[5]["holdReason"] = "미판독"
        self.units[3]["ruleIds"] = ["R1"]
        self.assertIn("S04", layout_problems(self.units, self.progress))
