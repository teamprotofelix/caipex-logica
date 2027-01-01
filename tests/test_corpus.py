"""Synthetic chapter boundaries. No source PDF is read or claimed as reviewed."""
import unittest

from tools.batches import advance, kr7_plan, KR7
from tools.corpus import audit


class Corpus(unittest.TestCase):
    def setUp(self):
        self.plan = dict(sourceSha256="a"*64, edition="가상", dictionaryVersion="1",
                         interpretationId="A", pageCount=112, batches=[])
        self.rows = []
        for i in range(1, 113):
            bid = f"B{i:03}"
            self.plan["batches"].append(dict(id=bid, section=f"제{i}장", start=i, end=i))
            unit = dict(unitId=f"S{i}", kind="규범", start=i, end=i, quote="가상 문장")
            mode = "금지" if i == 112 else "의무"
            action = "기록" if i in (1, 112) else f"처리{i}"
            self.rows.append(dict(id=bid, sourceSha256="a"*64, dictionaryVersion="1",
                                  interpretationId="A", status="done", units=[unit], context=[],
                                  facts={"대상": "적용 사건"}, constraints=[], aliases={}, examples=[],
                                  rules=[f"규칙 R{i} 사건 직원 | 대상 | - | {mode} {action} | S{i}"]))
        self.rows[0]["facts"]["접수"] = "접수됨"
        self.rows[0]["rules"] = ["규칙 R1 사건 직원 | 접수 | - | 의무 기록 | S1"]
        self.rows[1]["context"] = ["S1"]
        self.rows[110]["units"][0]["refs"] = ["S2"]
        self.rows[111]["rules"] = ["규칙 R112 사건 직원 | 대상 | NOT(접수) | 금지 기록 | S112 S1"]

    def run_rows(self, rows, old=None):
        return advance(self.plan, self.plan["sourceSha256"], rows, old)

    def test_inventory_112(self):
        from tools.corpus_validation import coverage, reconcile
        from tools.batches import LIMIT

        digest = self.plan["sourceSha256"]
        inventory = dict(sourceSha256=digest, batches={
            b["id"]: {f"S{i}": [i, i]} for i, b in enumerate(self.rows, 1)})
        cut = advance(self.plan, digest, self.rows[:56], inventory=inventory)
        resumed = advance(self.plan, digest, self.rows[56:], cut, inventory)
        once = advance(self.plan, digest, self.rows, inventory=inventory)
        self.assertEqual(resumed, once)
        reports = [coverage(s, inventory, reconcile(self.plan, inventory, s["entries"]),
                            "SYNTHETIC_TEST", LIMIT) for s in (cut, resumed, once)]
        self.assertEqual(reports[0]["totals"]["missing"], 56)
        self.assertEqual(reports[1], reports[2])
        self.assertEqual(reports[1]["totals"]["checked"], 112)
        self.assertEqual(reports[1]["totals"]["notRun"], 0)
        self.assertEqual(reports[1]["wholeDocument"], "ENUMERATED")

    def test_resume_distant_conflict(self):
        cut = self.run_rows(self.rows[1:])
        missing = audit(None, cut)
        self.assertEqual(missing["pendingBatches"], ["B001"])
        self.assertEqual(missing["wholeDocument"], "NOT_RUN")
        self.assertTrue(any(r["owner"] is None for r in missing["references"]))
        final = self.run_rows(self.rows[:1], cut)
        self.assertEqual(final, self.run_rows(self.rows))
        report = audit(cut, final)
        self.assertEqual(report["resumedFrom"], "B001")
        self.assertEqual(report["previousIntegrity"], cut["integrity"])
        self.assertEqual(report["integrity"], final["integrity"])
        self.assertEqual(report["crossBatchConflicts"][0]["batches"], ["B001", "B112"])
        self.assertEqual(len(report["enumeratedBatches"]), 112)
        self.assertEqual(report["termUsers"]["접수"], ["B001", "B112"])
        self.assertEqual(report["sections"]["B112"], "제112장")

    def test_transitive_change_and_cycle(self):
        self.rows[0]["context"] = ["S111"]
        old = self.run_rows(self.rows)
        self.rows[0]["facts"]["접수"] = "서면 접수됨"
        new = self.run_rows(self.rows[:1], old)
        report = audit(old, new)
        self.assertEqual(report["changedTerms"], ["접수"])
        self.assertEqual(report["reviewTargets"], ["B001", "B002", "B111", "B112"])
        self.assertEqual(report["withoutEnumeration"], [])
        self.assertEqual(audit(new, self.run_rows([], new))["reviewTargets"], [])

    def test_deleted_term_blocks_enumeration(self):
        old = self.run_rows(self.rows)
        del self.rows[0]["facts"]["접수"]
        report = audit(old, self.run_rows(self.rows[:1], old))
        self.assertEqual(report["status"], "UNKNOWN")
        self.assertEqual(report["enumeratedBatches"], [])
        self.assertIn("B112", report["withoutEnumeration"])

    def test_rule_edit_recomputes_opposing_result(self):
        old = self.run_rows(self.rows)
        self.rows[-1]["rules"] = ["규칙 R112 사건 직원 | 대상 | - | 금지 별도 | S112"]
        report = audit(old, self.run_rows(self.rows[-1:], old))
        self.assertIn("B001", report["reviewTargets"])
        self.assertEqual(report["crossBatchConflicts"], [])

    def test_global_constraint(self):
        old = self.run_rows(self.rows)
        self.rows[2]["constraints"] = ["NOT(접수)"]
        new = self.run_rows([self.rows[2]], old)
        self.assertEqual(audit(old, new)["crossBatchConflicts"], [])
        self.rows[0]["facts"]["접수"] = "신규 접수"
        report = audit(new, self.run_rows(self.rows[:1], new))
        self.assertTrue(report["globalConstraintChange"])
        self.assertEqual(len(report["reviewTargets"]), 112)

    def test_alias_and_requirement(self):
        self.rows[2]["aliases"] = {"수령": "접수"}
        self.rows[3]["rules"] = ["규칙 R4 사건 직원 | 대상 | - | 필요 접수 | S4"]
        old = self.run_rows(self.rows)
        self.rows[0]["facts"]["접수"] = "접수 변경"
        report = audit(old, self.run_rows(self.rows[:1], old))
        self.assertTrue({"B003", "B004"} <= set(report["reviewTargets"]))

    def test_reassigned_alias_includes_both_targets(self):
        self.rows[2]["aliases"] = {"수령": "접수"}
        self.rows[3]["facts"]["보관"] = "보관됨"
        old = self.run_rows(self.rows)
        self.rows[2]["aliases"]["수령"] = "보관"
        report = audit(old, self.run_rows([self.rows[2]], old))
        self.assertEqual(report["changedTerms"], ["수령"])
        self.assertTrue({"B001", "B003", "B004", "B112"} <= set(report["reviewTargets"]))

    def test_missing_requirement_can_resume(self):
        self.rows[3]["rules"] = ["규칙 R4 사건 직원 | 대상 | - | 필요 접수 | S4"]
        old = self.run_rows([self.rows[3]])
        self.assertEqual(old["integration"]["status"], "UNKNOWN")
        new = self.run_rows(self.rows[:1], old)
        self.assertEqual(audit(old, new)["enumeratedBatches"], ["B001", "B004"])

    def test_version_reset(self):
        old = self.run_rows(self.rows[:1])
        self.plan = dict(self.plan, dictionaryVersion="2")
        report = audit(old, self.run_rows([], old))
        self.assertEqual(report["previousOnly"], ["B001"])
        self.assertEqual(report["reopened"], ["dictionaryVersion"])
        self.assertEqual(len(report["withoutEnumeration"]), 112)

    def test_duplicate_unit(self):
        self.rows[-1]["units"][0]["unitId"] = "S1"
        with self.assertRaisesRegex(ValueError, "중복 귀속"):
            self.run_rows(self.rows)

    def test_plan_only(self):
        report = audit(None, advance(kr7_plan("1", "A"), KR7))
        self.assertEqual(len(report["pendingBatches"]), 112)
        self.assertEqual(report["enumeratedBatches"], [])
        self.assertEqual(report["wholeDocument"], "NOT_RUN")
