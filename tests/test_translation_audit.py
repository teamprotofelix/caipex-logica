"""P10 synthetic source readings and translation control cases."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools.source_map import read_translation, validate_schema
from tools.translation_audit import inspect_translation
from tools.validate_bundle import snapshot, hashes


class TranslationAudit(unittest.TestCase):
    def setUp(self):
        self.units, _, self.p, self.models = read_translation(Path("tests/fixtures/review/basic"))
        self.p["inventory"] = [{k: u[k] for k in ("unitId", "pages", "printed", "location", "kind")}
                               for u in self.units]
        self.row = dict(model="B/main", ruleId="B1", unitIds=["S01"], rationale="가상 철회 예외",
                        scope="사건", actor="담당자", action="기록", mode="의무", when="접수", unless="철회")
        self.p["translationChecks"] = [self.row]
        self.model = self.models["B/main"]
        self.rule = self.model["rules"][0]

    def inspect(self):
        return inspect_translation(self.units, self.p, self.models)

    def single(self, code):
        candidate, = self.inspect()["candidates"]
        self.assertEqual(candidate["code"], code)
        return candidate

    def test_control_and_mutations(self):
        original = deepcopy(self.models)
        result = self.inspect()
        self.assertEqual(result["candidates"], [])
        self.assertEqual(result["checks"][0]["mutations"]["swapMode"]["count"], 1)
        self.assertEqual(result["checks"][0]["mutations"]["dropException"]["count"], 1)
        self.assertEqual(len(result["unchecked"]), 3)
        self.assertEqual(self.models, original)

    def test_missing(self):
        self.units.pop()
        self.assertTrue(any(c["code"] == "TRN-001" and c["unitIds"] == ["S02"]
                            for c in self.inspect()["candidates"]))

    def test_absent_rule(self):
        self.row["ruleId"] = "B9"
        self.assertEqual(self.single("TRN-001")["ruleId"], "B9")
        self.assertEqual(self.inspect()["status"], "partial")

    def test_extra(self):
        self.rule["source"] = "S01 S02"
        self.units[1]["ruleIds"].append("B1")
        self.assertEqual(self.single("TRN-002")["unitIds"], ["S02"])
        self.row["unitIds"].append("S02")
        self.assertFalse(self.inspect()["candidates"])

    def test_operator(self):
        self.rule.update(when={"ANY": ["접수", "철회"]}, unless=None)
        self.row.update(when="ALL(접수,철회)", unless=None)
        self.assertEqual(self.single("TRN-003")["witness"]["input"], {"접수": False, "철회": True})
        self.assertEqual(self.inspect()["checks"][0]["mutations"]["swapOperator"]["count"], 2)
        self.row["when"] = "ANY(철회,접수)"
        self.assertFalse(self.inspect()["candidates"])

    def test_scope(self):
        for field, alternative in (("scope", "종결시"), ("actor", "신청인"), ("action", "삭제")):
            old = self.rule[field]
            self.rule[field] = alternative
            self.assertIn(alternative, self.single("TRN-004")["witness"]["actual"])
            self.rule[field] = old

    def test_time_gate(self):
        self.model["facts"]["시행후"] = "시행일 이후 접수됨"
        self.row["timeWhen"] = "시행후"
        hit = self.single("TRN-004")["witness"]
        self.assertFalse(hit["input"]["시행후"])
        self.rule["when"] = {"ALL": ["접수", "시행후"]}
        self.assertFalse(self.inspect()["candidates"])

    def test_exception(self):
        self.rule["unless"] = None
        hit = self.single("COM-002")["witness"]
        self.assertIsNone(hit["expected"])
        self.assertEqual(hit["input"], {"접수": True, "철회": True})
        self.rule["when"] = {"ALL": ["접수", {"NOT": ["철회"]}]}
        self.assertFalse(self.inspect()["candidates"])

    def test_mode(self):
        for mode in ("허용", "금지", "재량"):
            self.rule["mode"] = mode
            self.assertTrue(self.single("SEM-006")["witness"]["actual"].endswith(mode))

    def test_constrained_equivalence(self):
        self.rule["unless"] = None
        self.model["constraints"] = [{"NOT": ["철회"]}]
        result = self.inspect()
        self.assertEqual(result["checks"][0]["cases"], 2)
        self.assertFalse(result["candidates"])

    def test_unknown(self):
        for constraints in (["철회"], ["철회", {"NOT": ["철회"]}]):
            self.model["constraints"] = constraints
            self.assertEqual(self.inspect()["checks"][0]["status"], "UNKNOWN")
        self.model["facts"].update({f"F{i}": "가상" for i in range(13)})
        self.assertIn("14", self.inspect()["checks"][0]["reason"])
        self.assertEqual(self.inspect()["status"], "partial")

    def test_held_source(self):
        self.p["inventory"][0]["holdReason"] = "판독 불가"
        self.assertEqual(self.inspect()["checks"][0]["status"], "UNKNOWN")

    def test_invalid_reference(self):
        for field, value in (("model", "Z/unknown"), ("when", "미등록"), ("unitIds", ["S99"])):
            old = self.row[field]
            self.row[field] = value
            with self.assertRaises(ValueError):
                self.inspect()
            self.row[field] = old
        self.p["translationChecks"].append(self.row)
        with self.assertRaises(ValueError):
            self.inspect()

    def test_invalid_schema(self):
        for value in ("허가", False, None):
            self.row["mode"] = value
            with self.assertRaises(ValueError):
                validate_schema([self.p], "progress")

    def test_bundle_unknown(self):
        with TemporaryDirectory(dir=".") as folder:
            root = Path(folder).resolve().relative_to(Path.cwd())
            src, out = root / "input", root / "out"
            shutil.copytree("tests/fixtures/review/basic", src)
            self.row["ruleId"] = "누락"
            (src / "progress.json").write_text(json.dumps(self.p), encoding="utf8")
            for args in [("review", "--input", src, "--out", out), ("replay", "--bundle", out)]:
                proc = subprocess.run([sys.executable, "-S", "tools/logica.py", *args],
                                      capture_output=True, encoding="utf8")
                self.assertEqual(proc.returncode, 3, proc.stderr)
            self.assertIn("예상 규칙 없음", (out / "report.md").read_text(encoding="utf8"))

    def test_bundle_chain(self):
        with TemporaryDirectory(dir=".") as folder:
            root = Path(folder).resolve().relative_to(Path.cwd())
            src, out = root / "input", root / "out"
            shutil.copytree("tests/fixtures/review/basic", src)
            self.row["mode"] = "허용"
            (src / "progress.json").write_text(json.dumps(self.p), encoding="utf8")

            def run(*args, code=0):
                proc = subprocess.run([sys.executable, "-S", "tools/logica.py", *args],
                                      capture_output=True, encoding="utf8")
                self.assertEqual(proc.returncode, code, proc.stderr)
                return proc.stderr

            run("review", "--input", src, "--out", out)
            for cmd in ("validate", "replay"):
                run(cmd, "--bundle", out)
            run("pack", "--bundle", out, "--out", root / "result.zip")
            with ZipFile(root / "result.zip") as archive:
                self.assertIn("SEM-006", archive.read("report.md").decode())
                result = json.loads(archive.read("translation-audit.json"))
                self.assertEqual(result["candidates"][0]["code"], "SEM-006")
            (out / "translation-audit.json").write_text("{}")
            manifest = out / "manifest.json"
            data = json.loads(manifest.read_bytes())
            data["files"] = hashes(snapshot(out, bundle=True))
            manifest.write_text(json.dumps(data))
            self.assertIn("재현 불일치", run("validate", "--bundle", out, code=2))
