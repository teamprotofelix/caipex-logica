"""P06 checkpoint equivalence, integration, source identity and coverage."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator

from tools.batches import (KR7, SCHEMA, advance, check_plan, fingerprint, kr7_plan, read)

FIX = Path("tests/fixtures/resume")


class Resume(unittest.TestCase):
    def setUp(self):
        self.plan = read(FIX / "plan.json")
        self.digest = fingerprint(FIX / "source.txt")
        self.batches = [read(FIX / f"B00{i}.json") for i in (1, 2, 3)]

    def run_batch(self, *ids, previous=None):
        return advance(self.plan, self.digest, [self.batches[i-1] for i in ids], previous)

    def test_plan_only_not_work_done(self):
        Draft202012Validator.check_schema(SCHEMA)
        plan = kr7_plan("1", "A")
        index = check_plan(plan, KR7)
        self.assertEqual(len(index), 112)
        pages = [i for row in index.values() for i in range(row["start"], row["end"]+1)]
        self.assertEqual(pages, list(range(1, 855)))
        state = advance(plan, KR7)
        self.assertEqual(state["reviewedPages"], {"count": 0, "total": 854})
        self.assertEqual(state["next"], "B001")
        self.assertTrue(all(row["status"] == "pending" for row in state["progress"]))

    def test_other_source_does_not_inherit_kr7(self):
        with self.assertRaisesRegex(ValueError, "원문 해시"):
            advance(kr7_plan("1", "A"), self.digest)
        self.assertEqual(self.plan["originalPages"], [11, 12, 35, 36])
        self.plan["originalPages"].pop()
        with self.assertRaisesRegex(ValueError, "발췌"):
            self.run_batch()

    def test_coverage_gap_and_overlap(self):
        for start in [1, 3]:
            self.plan["batches"][1]["start"] = start
            with self.assertRaisesRegex(ValueError, "쪽"):
                self.run_batch()

    def test_equivalence_and_idempotence(self):
        full = self.run_batch(1, 2, 3)
        initial = self.run_batch(1, 2)
        resumed = self.run_batch(3, previous=initial)
        self.assertEqual(full, resumed)
        self.assertEqual(resumed, self.run_batch(3, 1, previous=resumed))
        self.assertEqual(full, self.run_batch(3, 2, 1))
        self.assertEqual(full["integration"]["ruleCount"], 2)
        self.assertEqual(initial["integration"]["ruleCount"], 1)
        self.assertEqual(initial["progress"][0]["contextEnd"], 3)

    def test_block_and_rates(self):
        result = self.run_batch(1, 2, 3)
        self.assertEqual(result["next"], "B002")
        self.assertEqual(result["entries"]["B002"]["context"], ["S01"])
        self.assertEqual(result["progress"][1]["status"], "blocked")
        self.assertEqual(result["reviewedPages"], dict(count=3, total=4))
        self.assertEqual(result["formalizedUnits"], dict(count=2, total=4))
        self.assertEqual(result["checkedUnits"], dict(count=2, total=4))
        self.assertEqual(result["integration"]["scope"], "partial")
        self.assertEqual(result["integration"]["wholeDocument"], "NOT_RUN")
        self.batches[1].update(status="partial", reason="표 일부 복원")
        result = self.run_batch(2, previous=result)
        self.assertEqual(result["progress"][1]["status"], "partial")
        self.batches[1]["status"] = "done"
        del self.batches[1]["reason"]
        del self.batches[1]["unreadable"]
        self.batches[1]["units"][0].update(quote="표 1 범례", excludedReason="조치 없는 범례")
        result = self.run_batch(2, previous=result)
        self.assertIsNone(result["next"])
        self.assertEqual(result["integration"]["scope"], "all")

    def test_cross_batch_and_example(self):
        info = self.run_batch(1, 2, 3)["integration"]
        self.assertEqual(info["verification"]["cases"], 4)
        conflict, = info["crossBatchConflicts"]
        self.assertEqual(conflict["batches"], ["B001", "B003"])
        self.assertEqual(conflict["input"], {"접수": True, "철회": True})
        self.assertEqual(info["exampleMismatches"][0]["unitId"], "S04")
        self.assertEqual(len(info["exampleMismatches"][0]["actual"]), 2)

    def test_conflict_after_local_first_hit(self):
        self.batches[0]["rules"].append("규칙 R3 사건 담당자 | 접수 | - | 금지 기록 | S01")
        info = self.run_batch(1, 2, 3)["integration"]
        self.assertTrue(any("R2" in row["ruleIds"] for row in info["crossBatchConflicts"]))

    def test_pending_references_resolved_on_resume(self):
        initial = self.run_batch(3)
        self.assertIn("미해결 참조 S03 → S01", initial["integration"]["problems"])
        self.assertEqual(initial["checkedUnits"]["count"], 0)
        self.assertEqual(self.run_batch(1, previous=initial)["integration"]["problems"], [])

    def test_shared_constraints(self):
        self.batches[0]["constraints"] = ["NOT(철회)"]
        info = self.run_batch(1, 2, 3)["integration"]
        self.assertEqual(info["verification"]["cases"], 2)
        self.assertEqual(info["crossBatchConflicts"], [])
        self.assertIn("S04", info["problems"][0])

    def test_dictionary_collision_and_synonyms(self):
        facts = self.batches[2]["facts"]
        facts["접수"] = "다른 정의"
        self.assertIn("명칭 충돌", self.run_batch(1, 3)["integration"]["problems"][0])
        facts["접수"] = "동일 신청이 접수됨"
        facts["수리"] = facts["접수"]
        self.assertIn("동의어", self.run_batch(1, 3)["integration"]["problems"][0])
        del facts["수리"]
        self.batches[2]["aliases"] = {"신청": "접수"}
        self.batches[0]["aliases"] = {"신청": "철회"}
        self.assertIn("별칭 충돌", self.run_batch(1, 3)["integration"]["problems"][0])

    def test_limit_retains_remaining(self):
        self.batches[0]["facts"].update({f"X{i}": f"가상 사실 {i}" for i in range(13)})
        result = self.run_batch(1, 2, 3)
        self.assertEqual(result["integration"]["remaining"], 32768)
        self.assertEqual(result["integration"]["status"], "UNKNOWN")
        self.assertEqual(result["checkedUnits"]["count"], 0)

    def test_reopen_on_change(self):
        saved = self.run_batch(1, 2, 3)
        for key, value in (("dictionaryVersion", "2"), ("sourceSha256", "1"*64),
                           ("edition", "새판"), ("interpretationId", "B")):
            plan = dict(self.plan, **{key: value})
            result = advance(plan, plan["sourceSha256"], previous=saved)
            self.assertIn(key, result["reopened"])
            self.assertEqual(result["entries"], {})
            self.assertEqual(result["next"], "B001")
        with patch("tools.batches.VERSION", "next"):
            state = self.run_batch(previous=saved)
            self.assertEqual(state["reopened"], ["toolVersion"])
            self.assertEqual(state["reviewedPages"]["count"], 0)
        self.assertEqual(len(saved["entries"]), 3)

    def test_stale_and_tampered(self):
        state = self.run_batch(1)
        state["entries"]["B001"]["rules"] = []
        with self.assertRaisesRegex(ValueError, "무결성"):
            self.run_batch(previous=state)
        self.batches[0]["dictionaryVersion"] = "old"
        with self.assertRaisesRegex(ValueError, "식별값"):
            self.run_batch(1)

    def test_double_ownership(self):
        del self.batches[1]["unreadable"]  # Isolate ownership errors from the hold-ID check.
        self.batches[1]["units"][0]["unitId"] = "S01"
        with self.assertRaisesRegex(ValueError, "중복 귀속"):
            self.run_batch(1, 2)
        self.batches[1]["units"] = deepcopy(self.batches[0]["units"])
        with self.assertRaisesRegex(ValueError, "문장 귀속"):
            self.run_batch(2)

    def test_dependency_on_later_dictionary(self):
        self.batches[0]["rules"][0] = "규칙 R1 사건 담당자 | 접수 | 철회 | 의무 기록 | S01"
        first = self.run_batch(1)
        self.assertEqual(first["integration"]["status"], "UNKNOWN")
        self.assertIn("사전 보완", first["integration"]["problems"][0])
        integrated = self.run_batch(3, previous=first)["integration"]
        self.assertEqual(integrated["status"], "ENUMERATED")
        self.assertEqual(integrated["crossBatchConflicts"], [])
        self.assertEqual(integrated["exampleMismatches"], [])

    def test_duplicate_updates(self):
        old = self.batches[0]
        self.assertEqual(self.run_batch(1, 1), self.run_batch(1))
        with self.assertRaisesRegex(ValueError, "서로 다른"):
            advance(self.plan, self.digest, [old, dict(old, status="partial", reason="재확인")])

    def test_cli_roundtrip(self):
        with TemporaryDirectory(dir=".") as tmp:
            folder = Path(tmp).resolve().relative_to(Path.cwd())
            args = [sys.executable, "tools/batches.py", "--source", FIX / "source.txt",
                    "--plan", FIX / "plan.json"]
            before, after = folder / "one.json", folder / "two.json"
            start = args + ["--batch", FIX / "B001.json", "--out", before]
            end = args + ["--resume", before, "--batch", FIX / "B002.json",
                          "--batch", FIX / "B003.json", "--out", after]
            for cmd, code in ((start, 3), (end, 3), (start, 2)):
                proc = subprocess.run(cmd, capture_output=True, encoding="utf-8")
                self.assertEqual(proc.returncode, code, proc.stderr)
            self.assertEqual(read(after), self.run_batch(1, 2, 3))
