from pathlib import Path
import unittest

from tools.revision import compare, digest, read_json

EX = Path("examples/compiler")


class Revision(unittest.TestCase):
    def setUp(self):
        self.old = (EX / "revision-before.egl").read_bytes()
        self.new = (EX / "revision-after.egl").read_bytes()
        self.plan = read_json(EX / "revision.json")
        self.sample = self.plan["cases"][1]
        self.facts = self.sample["facts"]

    def result(self):
        return compare(self.old, self.new, self.plan)

    def replace_after(self, text):
        self.new = text.encode()
        self.plan["after"]["sha256"] = digest(self.new)

    def test_boundaries(self):
        result = self.result()
        cases = result["cases"]
        self.assertEqual([c["selected"] for c in cases.values()],
                         ["before", "after", "after", "before", None, "after"])
        self.assertEqual(cases["경과규정"]["selectionReason"], "TRANSITION")
        self.assertEqual(cases["시행후"]["comparison"], "BASIS_ONLY")
        self.assertEqual(cases["접수일미상"]["comparison"], "DECISION_CHANGED")
        self.assertEqual(cases["흠결미상"]["comparison"], "NOT_COMPARABLE")
        self.assertEqual(result["pending"], ["접수일미상", "흠결미상"])

    def test_impacts(self):
        result = self.result()
        self.assertEqual([v["kind"] for v in result["changes"].values()],
                         ["MODIFIED", "MODIFIED", "REMOVED", "ADDED"])
        case = result["cases"]["시행일"]
        self.assertEqual(case["affected"]["R3"], {"before": True, "after": None})
        self.assertEqual(case["affected"]["R4"], {"before": None, "after": True})
        self.assertIn("사건/담당자/보완요청/의무", case["before"]["outputs"])
        self.assertIn("사건/담당자/대면심사/의무", case["after"]["outputs"])

    def test_pre_amendment_and_no_transition(self):
        self.facts.update(접수일="2026-02-28", 판단일="2026-02-28")
        self.plan["transition"] = None
        cases = self.result()["cases"]
        self.assertEqual(cases["시행일"]["selectionReason"], "PRE_AMENDMENT")
        self.assertEqual(cases["경과규정"]["selected"], "after")
        self.assertEqual(cases["접수일미상"]["selected"], "after")

    def test_unknown_dates(self):
        self.facts["판단일"] = None
        self.plan["effective"] = None
        cases = self.result()["cases"]
        self.assertEqual(cases["시행일"]["selectionReason"], "UNKNOWN_DATE")
        self.assertEqual(cases["시행후"]["selectionReason"], "UNKNOWN_EFFECTIVE_DATE")

    def test_invalid_order(self):
        self.facts["접수일"] = "2026-04-02"
        row = self.result()["cases"]["시행일"]
        self.assertIsNone(row["selected"])
        self.assertEqual(row["comparison"], "NOT_COMPARABLE")
        self.assertNotIn("before", row)

    def test_same_effect_and_inactive_change(self):
        self.replace_after(self.old.decode().replace("가상_구판", "가상_신판").replace("별도기록", "검토"))
        self.assertEqual(self.result()["cases"]["시행전"]["comparison"], "UNCHANGED")

    def test_outside(self):
        self.replace_after(self.new.decode().replace("규칙 R1", "제약 NOT(긴급)\n규칙 R1"))
        row = self.result()["cases"]["시행일"]
        self.assertEqual(row["reason"], "OUTSIDE")
        self.assertEqual(row["comparison"], "NOT_COMPARABLE")

    def test_changed_definition(self):
        self.replace_after(self.new.decode().replace("신청에 흠결", "다른 신청에 흠결"))
        self.assertEqual(self.result()["cases"]["시행일"]["reason"], "MODEL_MISMATCH")

    def test_reject_untrusted_or_invalid_policy(self):
        for row, key, value in [(self.plan, "effective", "2026-02-01"),
                                (self.plan, "dateFact", "긴급"),
                                (self.plan["after"], "edition", "다른판"),
                                (self.plan["before"], "sha256", "x"),
                                (self.facts, "접수일", "2026-02-29"),
                                (self.sample, "id", "시행전")]:
            old = row[key]
            row[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.result()
            row[key] = old

    def test_deadline_change(self):
        self.old = (EX / "deadlines.egl").read_bytes()
        self.plan["before"].update(edition="가상_제출기한", sha256=digest(self.old))
        self.replace_after(self.old.decode().replace("가상_제출기한", "가상_신판").replace("1 개월", "2 개월"))
        self.plan.update(transition=None, dateFact="제출일", cases=[self.sample])
        self.sample["facts"] = dict(통지일="2024-01-31", 제출일="2024-02-06", 항수=2)
        row = self.result()["cases"]["시행일"]
        self.assertEqual(row["before"]["outputs"], row["after"]["outputs"])
        self.assertEqual(row["comparison"], "DECISION_CHANGED")
        self.sample["facts"]["통지일"] = None
        self.assertEqual(self.result()["pending"], ["시행일"])
