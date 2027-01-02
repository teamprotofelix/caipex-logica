"""Synthetic interval and witness controls. No user PDF required."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import kr7_measure as trial
from tools.validate_bundle import decode, encode, hashes, typed_snapshot


class Measurement(unittest.TestCase):
    def setUp(self):
        self.spans = dict(B001=dict(start=1, end=1), B002=dict(start=2, end=2))
        self.pages = [dict(original=i, batch=b, checkImage=i == 2, printed=str(i))
                      for i, b in enumerate(self.spans, 1)]
        self.samples = dict(B001=dict(units={"S01": 1}))

    def assign(self):
        return trial.assign(self.spans, self.pages, self.samples)

    def test_unknown_denominator(self):
        rows = self.assign()
        self.assertEqual(rows["B002"]["checkImage"], [2])
        self.assertEqual(rows["B002"]["execution"], "NOT_RUN")
        self.assertIsNone(rows["B001"]["fullMissing"])
        self.assertIsNone(rows["B002"]["missing"])

    def test_duplicate_page(self):
        self.pages[1]["original"] = 1
        with self.assertRaises(ValueError):
            self.assign()

    def test_conflicting_owner(self):
        self.samples["B002"] = dict(units={"S01": 2})
        with self.assertRaises(ValueError):
            self.assign()

    def test_wrong_page(self):
        self.samples["B001"]["units"]["S01"] = 2
        with self.assertRaises(ValueError):
            self.assign()

    def exercise(self, held=(), locked=None):
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            root = Path(tmp).resolve().relative_to(Path.cwd())
            inputs = typed_snapshot(Path("tests/fixtures/typed/modalities"))
            meta = decode(inputs, "typed.json")
            del inputs["typed.json"]
            edition = "KR7_20260312"
            inputs["model.egl"] = inputs["model.egl"].replace(meta["edition"].encode(), edition.encode())
            inputs["typed.json"] = encode(dict(meta, edition=edition, inputs=hashes(inputs)))
            trial.write_tree(root / "inputs", inputs)
            units = {u["unitId"]: 1 for u in decode(inputs, "source-map.jsonl")}
            units["S999"] = 1
            row = self.assign()["B001"]
            trial.sample(root / "inputs", root / "out", dict(units=units), row, self.pages, set(held), locked or {})
            return row

    def test_real_replay_and_missing(self):
        row = self.exercise()
        self.assertEqual(row["missing"], ["S999"])
        self.assertEqual(row["replayed"], 1)
        self.assertEqual(row["replay"], "MATCH")

    def test_held_link(self):
        row = self.exercise(["S01"])
        self.assertEqual(row["failedStage"], "preparation")
        self.assertEqual(row["execution"], "NOT_RUN")

    def test_changed_quote(self):
        row = self.exercise(locked={"S01": {"quote": "변경"}})
        self.assertEqual(row["error"], "기존 인용 변경")
        self.assertEqual(row["replay"], "NOT_RUN")

    def test_failed_replay(self):
        with patch.object(trial.typed_bundle, "verify", side_effect=ValueError("changed")):
            row = self.exercise()
        self.assertEqual(row["replay"], "FAILED")
        self.assertNotIn("replayed", row)


class FieldRegression(unittest.TestCase):
    """One invented rule. All changes are confined to an ephemeral bundle."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=".")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve().relative_to(Path.cwd())
        self.folder = self.root / "inputs"
        self.out = self.root / "out"
        self.pages = [dict(printed="1")]
        self.spec = dict(units={"S01": 1}, printed="1", item="가상 항목", quote="접수 시 기록한다.",
                         facts={"접수": True}, expected=["사건/담당자/기록/의무"])
        self.unit = dict(unitId="S01", pages=dict(start=1, end=1), printed="1", section="가상",
                         item=self.spec["item"], location="1행", quote=self.spec["quote"],
                         method="가상", kind="발췌", role="검증", excludedReason=None,
                         ruleIds=["R1"], factIds=["접수"], interpretationIds=["A"])
        self.source = ("EGL 0.2 KR7_20260312\n객체 출원A 출원 | S01\n사실 접수 접수됨\n"
                       "규칙 R1 사건 담당자 | 접수 | - | 의무 기록 | S01\n")

    def measure(self, corrupt=False, locked=None):
        data = {"case.json": encode(self.spec.get("facts", {"접수": True})),
                "model.egl": self.source.encode(), "source-map.jsonl": encode([self.unit], True)}
        data["typed.json"] = encode(dict(formatVersion="0.4", edition="KR7_20260312", caseId="N",
                                         interpretationId="A", irVersion="2.1", types={"접수": "boolean"},
                                         inputs=hashes(data)))
        trial.write_tree(self.folder, data)
        write = trial.write_tree

        def save(path, files):
            write(path, files)
            if corrupt:
                (path / "report.md").write_text("changed", encoding="utf8")

        row = dict(execution="NOT_RUN", replay="NOT_RUN")
        with patch.object(trial, "write_tree", save):
            trial.sample(self.folder, self.out, self.spec, row, self.pages, set(), locked or {})
        return row

    def test_invalid_rule_map_gets_no_link_credit(self):
        self.unit["ruleIds"] = ["R9"]
        row = self.measure()
        self.assertEqual(row["execution"], "FAILED")
        self.assertFalse(row.get("linked"))
        self.assertEqual(row["unverified"], ["S01"])

    def test_tampered_replay_gets_no_match(self):
        row = self.measure(corrupt=True)
        self.assertEqual(row["replay"], "FAILED")
        self.assertNotIn("comparison", row)
        self.assertFalse(row.get("linked"))
        self.assertEqual(row["unverified"], ["S01"])

    def test_new_case_cannot_hide_missing_planned_unit(self):
        self.spec["units"]["S02"] = 1
        row = self.measure()
        self.assertEqual(row["missing"], ["S02"])
        self.assertEqual(row["execution"], "NOT_RUN")
        self.assertEqual(row["unverified"], ["S01"])

    def test_excluded_unit_cannot_supply_rule(self):
        self.spec = dict(units={"S01": 1})
        row = self.measure(locked={"S01": dict(self.unit, exclude="설명 예시")})
        self.assertEqual(row["execution"], "NOT_RUN")

    def test_valid_comparison(self):
        row = self.measure()
        self.assertEqual(row["replay"], "MATCH")
        self.assertEqual(row["comparison"], "MATCH")
        self.assertEqual(row["linked"], ["S01"])
        self.assertFalse(row.get("unverified"))

    def test_genuine_mismatch_is_retained(self):
        self.spec["expected"] = []
        row = self.measure()
        self.assertEqual(row["comparison"], "MISMATCH")
        self.assertEqual(row["replay"], "MATCH")
