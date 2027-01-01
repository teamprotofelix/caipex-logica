"""Synthetic P39 ranges. No document, response or expert data."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import field_pilot as pilot
from tools.translation_cases import freeze


def save(path, obj):
    raw = pilot.encode(obj)
    path.write_bytes(raw)
    return sha256(raw).hexdigest()


class FieldPilot(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=".")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve().relative_to(Path.cwd())
        patcher = patch.object(pilot, "KR7", "a"*64)
        patcher.start()
        self.addCleanup(patcher.stop)
        ledger = dict(scope="MATCH", sourceSha256=pilot.KR7, edition="KR7_20260312",
                      pages=[dict(original=i, printed=str(i)) for i in sorted(set.union(*pilot.SCOPES.values()))])
        self.plan = dict(sourceSha256=pilot.KR7, ledgerSha256=save(self.root/"ledger.json", ledger), ranges={})
        for code, pages in pilot.SCOPES.items():
            folder = self.root/code
            (folder/"models").mkdir(parents=True)
            units, inventory = [], {}
            for n, page in enumerate(sorted(pages), 1):
                uid = f"S0{n}"
                item = {"A03": "(1)", "A05": "2(1)"}.get(code, "가상")
                unit = json.loads(Path("tests/fixtures/cases/source-map.jsonl").read_bytes())
                unit.update(unitId=uid, pages=dict(start=page, end=page), printed=str(page), item=item)
                units.append(unit)
                inventory[uid] = dict(page=page, item=item)
            table = json.loads(Path("tests/fixtures/cases/table.json").read_bytes())
            table["edition"] = ledger["edition"]
            if code == "A05":
                table["models"].append(dict(deepcopy(table["models"][0]), id="B"))
            for model in table["models"]:
                source = Path("tests/fixtures/cases/models/A.egl").read_text().replace("SYNTHETIC_38", ledger["edition"])
                if model["id"] == "B":
                    source = source.replace(">=2", ">2")
                (folder/"models"/(model["id"]+".egl")).write_text(source)
            lock = freeze(pilot.encode(table), pilot.encode(units, True))
            self.plan["ranges"][code] = dict(inventory=inventory, lockSha256=save(folder/"lock.json", lock))
        self.inv = self.plan["ranges"]["A02"]["inventory"]
        self.inv["S02"]["hold"] = "판독 보류"
        self.inv["S03"]["exclude"] = "예시"

    def execute(self):
        return pilot.run(self.root, save(self.root/"plan.json", self.plan), "development")

    def test_replay_and_differences(self):
        result = self.execute()
        self.assertEqual(result["fieldReview"], "NOT_RUN")
        self.assertIsNone(result["independentScore"])
        self.assertTrue(all(r["replay"] == "MATCH" for r in result["ranges"].values()))
        row = result["ranges"]["A05"]
        self.assertEqual(row["mismatches"], ["B/B2"])
        self.assertEqual(row["interpretationDifferences"]["B2"]["B"], [])
        self.assertEqual(row["coverage"]["formalized"], ["S01"])

    def test_disjoint_buckets(self):
        self.inv["S04"] = dict(page=369, item="미제출")
        c = self.execute()["ranges"]["A02"]["coverage"]
        self.assertEqual(c["total"], 4)
        self.assertEqual([c[k] for k in ("formalized", "held", "excluded", "missing")],
                         [["S01"], ["S02"], ["S03"], ["S04"]])

    def test_unreadable_or_example_rule(self):
        for flag in ("hold", "exclude"):
            self.inv["S01"] = dict(page=367, item="가상", **{flag: "검토 필요"})
            self.assertIn("보류·제외", self.execute()["ranges"]["A02"]["error"])

    def test_scope_and_failure_isolation(self):
        self.plan["ranges"]["A03"]["inventory"]["S01"]["item"] = "(2)"
        result = self.execute()["ranges"]
        self.assertIn("801쪽", result["A03"]["error"])
        self.assertEqual(result["A03"]["replay"], "NOT_RUN")
        self.assertEqual(result["A01"]["replay"], "MATCH")

    def test_changed_inputs(self):
        path = self.root/"A05/lock.json"
        lock = json.loads(path.read_bytes())
        lock["table"]["models"][1]["cases"][0]["input"]["출원A.수량"] = 4
        digest = save(path, lock)
        self.assertIn("해시", self.execute()["ranges"]["A05"]["error"])
        self.plan["ranges"]["A05"]["lockSha256"] = digest
        self.assertIn("사건 입력", self.execute()["ranges"]["A05"]["error"])

    def test_ledger_and_plan(self):
        save(self.root/"plan.json", self.plan)
        with self.assertRaisesRegex(ValueError, "해시"):
            pilot.run(self.root, "wrong", "development")
        self.plan["ledgerSha256"] = "wrong"
        with self.assertRaisesRegex(ValueError, "해시"):
            self.execute()

    def test_conjunction_and_separate_route(self):
        from tools.translation_audit import compare_cases
        source = """EGL 0.2 가상
사실 가 : 논리 첫 조건
사실 나 : 논리 둘째 조건
사실 다 : 논리 별도 조건
규칙 R1 사건 담당자 | ALL(가,나) | - | 재량 안내 | S01
규칙 R2 사건 담당자 | 다 | - | 재량 안내 | S02
"""
        cases = [dict(input=dict(가=a, 나=b, 다=c), expected=["사건/담당자/안내/재량"] if expected else [])
                 for a, b, c, expected in [(True, False, False, False), (False, True, False, False),
                                           (True, True, False, True), (False, False, True, True)]]
        for variant, misses in [(source, 0), (source.replace("ALL", "ANY"), 2),
                                (source.split("규칙 R2")[0], 1)]:
            result = compare_cases(pilot.compile_source(variant), cases)
            self.assertEqual(result["counts"]["MISMATCH"], misses)

    def test_replay_failure_preserves_first(self):
        trial = pilot.trial
        def change(*args):
            value = trial(*args)
            if args[1] == "A01" and calls.pop():
                value["mismatches"] = ["changed"]
            return value
        calls = [True, False]
        with patch.object(pilot, "trial", side_effect=change):
            row = self.execute()["ranges"]["A01"]
        self.assertEqual(row["replay"], "FAILED")
        self.assertEqual(row["mismatches"], [])
