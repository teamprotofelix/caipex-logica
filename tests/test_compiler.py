"""P16 differential checks on the legacy corpus and fresh Boolean IR."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools import egl
from tools.compiler.frontend import header
from tools.compiler.semantic import compile_source, lower, VALIDATOR
from tools.compiler.reference import evaluate

SAMPLE = Path("examples/compiler/receipt.egl")
SOURCE = SAMPLE.read_text(encoding="utf8")
OLD = SOURCE.replace("0.2", "0.1").replace(" : 논리", "")


class Compiler(unittest.TestCase):
    def compare_case(self, old, ir, case):
        expected = egl.partial(old, case)
        actual = evaluate(ir, case)
        self.assertEqual(expected, {k: actual[k] for k in expected})
        outputs = egl.observations(old, case) if expected["status"] == "COMPATIBLE" else {}
        self.assertEqual(outputs, actual["outputs"])
        evidence = {r["id"]: r["source"] for r in old["rules"]
                    if expected["activation"].get(r["id"])}
        self.assertEqual(evidence, {k: row["source"] for k, row in actual["evidence"].items()})

    def test_all_three_values(self):
        old = egl.parse(OLD)
        ir = compile_source(SOURCE)
        for values in product((False, True, None), repeat=2):
            self.compare_case(old, ir, dict(zip(old["facts"], values)))
        self.compare_case(old, ir, {})
        self.assertEqual(evaluate(ir, {"접수": False, "철회": True})["status"], "OUTSIDE")

    def test_legacy_examples(self):
        for path in sorted(Path("examples").rglob("*.egl")):
            src = path.read_text(encoding="utf-8-sig")
            if header(src)[0] != "0.1":
                continue
            with self.subTest(file=path):
                old = egl.parse(src)
                ir = compile_source(src)
                self.assertEqual(lower(ir), old)
                names = old["facts"]
                if len(names) <= 10:
                    for bits in product((False, True, None), repeat=len(names)):
                        self.compare_case(old, ir, dict(zip(names, bits)))
                else:
                    for value in (True, False, None):
                        self.compare_case(old, ir, dict.fromkeys(names, value))

    def test_mixed_boolean_tree(self):
        src = OLD.replace("| 접수 |", "| ANY(NOT(접수),ALL(접수,철회)) |")
        old, ir = egl.parse(src), compile_source(src.replace("0.1", "0.2"))
        for values in product((None, False, True), repeat=2):
            self.compare_case(old, ir, dict(zip(old["facts"], values)))

    def test_positions_and_references(self):
        ir = compile_source("# 설명\n\n" + SOURCE.replace("규칙 R1", "   규칙 R1"))
        r = ir["rules"][0]
        self.assertEqual(r["unitIds"], ["S01", "S02"])
        self.assertEqual(r["at"], dict(line=7, column=7))
        self.assertEqual(ir["nodes"][r["when"]]["at"], dict(line=7, column=19))
        self.assertEqual(r["sourceAt"], dict(line=7, column=37))
        for i, node in enumerate(ir["nodes"]):
            self.assertTrue(all(0 <= j < i for j in node.get("args", [])))

    def test_rejections(self):
        for old, new, error in [
            ("0.2", "0.3", "1행 5열"),
            ("논리", "실수", "2행 9열"),
            ("NOT(철회)", "NOT(탈퇴)", "4행 15열"),
            ("S01 S02 가상 원칙과 단서", "", "5행 .*근거"),
            ("S02 가상 단서", "출처 없음", "6행 .*근거"),
            ("R2", "R1", "6행 4열"),
            ("사실 철회", "사실 접수", "3행 4열"),
            ("금지 기록", "필요 기록", "6행 .*미선언"),
            ("ALL(접수,철회)", "ALL(접수)", "6행 .*인수"),
            ("ALL(접수,철회)", "접수 >= 2", "6행 16열 대소 비교에는 정수 필요"),
            ("ALL(접수,철회)", "접수 철회", "6행 .*잔여"),
        ]:
            with self.subTest(new=new), self.assertRaisesRegex(ValueError, error):
                compile_source(SOURCE.replace(old, new))

    def test_depth_and_syntax(self):
        for expr in ("", "NOT(접수,철회)", "NOT("*41+"접수"+")"*41, "ANY(접수,)"):
            with self.assertRaisesRegex(ValueError, "5행 .*열"):
                compile_source(SOURCE.replace("| 접수 |", f"| {expr} |"))

    def test_contradictory_background(self):
        src = OLD + "제약 접수\n제약 NOT(접수)\n"
        self.compare_case(egl.parse(src), compile_source(src), {})

    def test_invalid_case(self):
        for value in ({"접수": 1}, {"접수": "true"}, {"없는사실": None}, []):
            with self.assertRaises(ValueError):
                evaluate(compile_source(SOURCE), value)

    def test_limited_constraint_completion(self):
        src = OLD + "".join(f"사실 X{i} 변수\n" for i in range(13))
        self.compare_case(egl.parse(src), compile_source(src), {})
        self.assertEqual(evaluate(compile_source(src), {})["status"], "UNKNOWN")

    def test_need_and_legacy_non_numbered_source(self):
        src = OLD.replace("의무 기록 | S01 S02", "필요 접수 | PDF1")
        ir = compile_source(src)
        self.assertEqual(ir["rules"][0]["unitIds"], [])
        self.assertEqual(egl.parse(src), lower(ir))
        self.compare_case(egl.parse(src), ir, {"접수": True, "철회": False})

    def test_schema(self):
        ir = compile_source(SOURCE)
        ir["nodes"][0]["type"] = "integer"
        self.assertIsNotNone(next(VALIDATOR.iter_errors(ir), None))

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, "-S", "tools/egl.py", *args],
                                capture_output=True, encoding="utf8")
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stderr if code else result.stdout)

    def test_cli(self):
        self.assertEqual(self.cli(SAMPLE, "--ir"), compile_source(SOURCE))
        self.assertEqual(self.cli(SAMPLE)["cases"], 3)
        self.assertIsNone(self.cli(SAMPLE, "--facts", '{"접수":true}')["activation"]["R1"])
        self.assertEqual(self.cli("examples/notice.egl", "--v2", "--ir")["irVersion"], "2")
        self.assertEqual(self.cli("examples/notice.egl", "--v2", "--compare",
                                  "examples/notice-mutant.egl")["cases"], 512)

    def test_replay_recompiles(self):
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "saved.json"
            ir = compile_source(SOURCE)
            file.write_text(json.dumps(ir))
            self.assertEqual(self.cli(SAMPLE, "--verify-ir", file)["status"], "MATCH")
            ir["rules"][0]["when"] = 999
            file.write_text(json.dumps(ir))
            self.assertEqual(self.cli(SAMPLE, "--verify-ir", file, code=2)["status"], "FAILED")
