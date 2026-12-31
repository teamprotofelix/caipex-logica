"""P17 typed cases, provenance, scope boundaries and equality partitions."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools.compiler.semantic import compile_source, lower
from tools.compiler.reference import evaluate, check_typed

MODEL = Path("examples/compiler/claims.egl")
SRC = MODEL.read_text(encoding="utf8")
CASE = json.loads(MODEL.with_suffix(".case.json").read_bytes())
IR = compile_source(SRC)


class Types(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(IR["irVersion"], "2.1")
        self.assertEqual(IR["objects"][1]["parent"], "출원A")
        self.assertEqual(IR["objects"][2]["unitIds"], ["S03"])
        field = IR["facts"][2]
        self.assertEqual([field[k] for k in ("objectId", "field", "type", "expert", "unitIds")],
                         ["항1", "신규성", "enum", True, ["S02"]])
        with self.assertRaises(ValueError):
            lower(IR)

    def test_independent_claims(self):
        result = evaluate(IR, CASE)
        self.assertEqual(result["outputs"], {"항1/심사관/검토/의무": ["R1"]})
        self.assertEqual(result["expertEvidence"]["항1.신규성"], "가상 검토서 1")
        self.assertEqual(result["evidence"]["R1"]["unitIds"], ["S02"])
        swapped = CASE | {"항1.신규성": CASE["항2.신규성"], "항2.신규성": CASE["항1.신규성"]}
        self.assertEqual(evaluate(IR, swapped)["outputs"], {"항2/심사관/검토/의무": ["R2"]})
        self.assertFalse(evaluate(IR, swapped | {"출원A.접수": False})["outputs"])

    def test_missing_unknown(self):
        for k in CASE:
            partial = CASE.copy()
            del partial[k]
            with self.assertRaisesRegex(ValueError, "필수 필드 누락"):
                evaluate(IR, partial)
        self.assertEqual(evaluate(IR, CASE | {"항1.신규성": None})["activation"], {"R1": None, "R2": False})

    def test_input_types(self):
        for k, v, msg in [
            ("항1.번호", True, "타입"), ("항1.번호", 1.0, "타입"), ("출원A.접수", 1, "타입"),
            ("항1.신규성", "부정", "근거"), ("항1.신규성", dict(value="인정", evidence=" "), "근거"),
            ("항1.신규성", dict(value="기타", evidence="S02"), "열거 범위"),
            ("항1.신규성", dict(value=None, evidence="S02"), "타입"), ("번호", 3, "경로")]:
            with self.subTest(k=k, v=v), self.assertRaisesRegex(ValueError, msg):
                evaluate(IR, CASE | {k: v})

    def test_compile_errors(self):
        for old, new, msg in [
            ("항1.번호=1", "항2.번호=1", "범위 밖"), ("| - | 의무", "| 항2.번호=1 | 의무", "범위 밖"),
            ("항1.번호=1", "항1.번호", "논리값"), ("항1.번호=1", "항1.번호=인정", "비교값"),
            ("신규성=부정", "신규성=기타", "비교값"), ("인정,부정", "인정,인정", "열거값"),
            ("청구항 출원A", "청구항 항2", "소속 출원"), ("접수됨 | S01", "접수됨 | ", "근거"),
            ("항2 청구항", "항1 청구항", "중복"), ("의무 검토", "필요 항2.번호", "범위 밖"),
            ("의무 검토", "필요 항1.번호", "논리 타입"), ("항1.번호=1", "항3.번호=1", "미정의")]:
            with self.subTest(new=new), self.assertRaisesRegex(ValueError, "행 .*열 .*"+msg):
                compile_source(SRC.replace(old, new, 1))

    def test_unrelated_application(self):
        src = SRC.replace("객체 항1 청구항 출원A", "객체 B 출원 | S04\n객체 항1 청구항 B")
        with self.assertRaisesRegex(ValueError, "범위 밖"):
            compile_source(src)

    def test_constraint_completions(self):
        model = compile_source(SRC+"제약 항1.번호=-1\n")
        self.assertEqual(evaluate(model, CASE)["status"], "OUTSIDE")
        result = evaluate(model, CASE | {"항1.번호": None})
        self.assertEqual(result["status"], "COMPATIBLE")
        self.assertIsNone(result["activation"]["R1"])
        self.assertEqual(check_typed(model)["unreachable"], ["R1"])
        impossible = compile_source(SRC+"제약 항1.번호=1\n제약 항1.번호=-1\n")
        self.assertEqual(evaluate(impossible, CASE | {"항1.번호": None})["status"], "OUTSIDE")
        self.assertEqual(check_typed(impossible)["status"], "OUTSIDE")

    def test_replay_conflict(self):
        self.assertEqual(check_typed(IR)["classes"], 32)
        model = compile_source(SRC+"규칙 R3 항1 심사관 | 출원A.접수 | - | 금지 검토 | S04\n")
        key = "LOG-001 항1/심사관/검토"
        witness = check_typed(model)["firstWitness"][key]
        self.assertEqual(evaluate(model, witness)["conflicts"], [key])

    def test_other_integer_and_limit(self):
        src = ("EGL 0.2 test\n사실 n : 정수 수\n제약 NOT(n=0)\n"
               "규칙 R 사건 담당자 | NOT(n=1) | - | 의무 확인 | S01\n")
        model = compile_source(src)
        self.assertEqual(check_typed(model)["classes"], 3)
        self.assertEqual(check_typed(model)["unreachable"], [])
        large = compile_source(src+"".join(f"사실 x{i} 논리\n" for i in range(15)))
        self.assertEqual(check_typed(large)["status"], "UNKNOWN")
        self.assertEqual(evaluate(large, {})["status"], "UNKNOWN")

    def test_cli_guards(self):
        with TemporaryDirectory() as tmp:
            saved = Path(tmp)/"saved.json"
            saved.write_text(json.dumps(IR).replace('"expert": true', '"expert": false'))
            for args in [(MODEL, "--verify-ir", saved), (MODEL, "--checks", saved),
                         (MODEL, "--target", "x"), ("examples/notice.egl", "--compare", MODEL)]:
                p = subprocess.run([sys.executable, "-S", "tools/egl.py", *args], capture_output=True)
                self.assertEqual(p.returncode, 2)
                self.assertEqual(json.loads(p.stderr)["status"], "FAILED")
