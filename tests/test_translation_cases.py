"""Synthetic source-first decisions and independent EGL mutations."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.translation_cases import compare_locked, encode, freeze, validate_table


FIX = Path("tests/fixtures/cases")
EGL = (FIX / "models/A.egl").read_text(encoding="utf-8")


class TranslationCases(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(dir=".")
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve().relative_to(Path.cwd())
        self.lock = freeze((FIX/"table.json").read_bytes(), (FIX/"source-map.jsonl").read_bytes())
        self.a = self.lock["table"]["models"][0]

    def run_model(self, source=EGL):
        raw = encode(self.lock)
        (self.folder/"A.egl").write_text(source, encoding="utf-8")
        return compare_locked(raw, sha256(raw).hexdigest(), self.folder)

    def test_baseline(self):
        result = self.run_model()
        self.assertEqual(result["status"], "partial")
        row = result["models"][0]
        self.assertEqual(row["reading"]["time"]["basis"], "ASSUMPTION")
        self.assertEqual(row["reading"]["mode"]["basis"], "SOURCE")
        self.assertEqual(row["scored"], 5)
        self.assertEqual(row["mismatchRate"], 0)
        self.assertEqual(row["counts"]["UNCONFIRMED"], 1)
        self.assertEqual(row["cases"][-1]["actual"], [])

    def test_five_mutations(self):
        for before, after, case in [
                ("의무 기록", "허용 기록", "N"),
                ("NOT(ANY(출원A.반려,출원A.보류))", "ANY(출원A.반려,NOT(출원A.보류))", "O"),
                ("| 출원A.철회 |", "| - |", "E"),
                (">=2", ">2", "B2"),
                ("출원A 담당자", "출원A 관리자", "N")]:
            with self.subTest(before=before):
                row = self.run_model(EGL.replace(before, after))["models"][0]
                item = next(c for c in row["cases"] if c["id"] == case)
                self.assertEqual(item["verdict"], "MISMATCH")
                self.assertTrue(item["unexpected"] or item["missing"])
                self.assertEqual(row["mismatchRate"], row["counts"]["MISMATCH"]/5)

    def test_interpretations_separate(self):
        b = deepcopy(self.a)
        b["id"] = "B"
        self.lock["table"]["models"].append(b)
        (self.folder/"B.egl").write_text(EGL.replace(">=2", ">2"), encoding="utf-8")
        a, b = self.run_model()["models"]
        self.assertEqual((a["mismatchRate"], b["mismatchRate"]), (0, .2))
        self.assertNotEqual(a["modelSha256"], b["modelSha256"])

    def test_unknown_and_zero_denominator(self):
        for row in self.a["cases"]:
            row["expected"] = None
        self.assertIsNone(self.run_model()["models"][0]["mismatchRate"])
        self.a["cases"][0].update(expected=[])
        self.a["cases"][0]["input"]["출원A.수량"] = None
        row = self.run_model()["models"][0]
        self.assertEqual(row["counts"]["UNKNOWN"], 1)
        self.assertIsNone(row["cases"][0]["actual"])
        self.assertIsNone(row["mismatchRate"])

    def test_outside(self):
        src = EGL.replace("규칙 R1", "제약 NOT(출원A.철회)\n규칙 R1")
        row = self.run_model(src)["models"][0]
        self.assertEqual(row["counts"]["OUTSIDE"], 1)
        self.assertEqual(row["scored"], 4)

    def test_lock_and_identity(self):
        raw = encode(self.lock)
        with self.assertRaisesRegex(ValueError, "해시"):
            compare_locked(raw+b" ", sha256(raw).hexdigest(), self.folder)
        with self.assertRaisesRegex(ValueError, "판본"):
            self.run_model(EGL.replace("SYNTHETIC_38", "OTHER"))
        with self.assertRaisesRegex(ValueError, "원문"):
            self.run_model(EGL.replace("기록 | S01", "기록 | S99"))

    def test_invalid_table(self):
        for change in [lambda a: a.update(id="../A"), lambda a: a["cases"].pop(0),
                       lambda a: a["reading"]["actor"].update(unitIds=["S99"]),
                       lambda a: a["cases"][1].update(id="N")]:
            table = deepcopy(self.lock["table"])
            change(table["models"][0])
            with self.assertRaises(ValueError):
                validate_table(table, self.lock["units"])
