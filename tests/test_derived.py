"""P20 inference, open-world evidence and separation from normative effects."""
from itertools import permutations, product
import json
from pathlib import Path
import subprocess
import sys
import unittest

from tools.compiler.semantic import compile_source
from tools.compiler.reference import check_typed, evaluate

MODEL = Path("examples/compiler/derived.egl")
SRC = MODEL.read_text(encoding="utf8")
CASE = json.loads(MODEL.with_suffix(".case.json").read_bytes())
IR = compile_source(SRC)
CONFLICT = "도출 D7 사건 심사대상 거짓 | 접수 | S10\n"


class Derived(unittest.TestCase):
    def test_order(self):
        header, *lines = SRC.splitlines()
        chain = [line for line in lines if line.startswith(("도출 D1 ", "도출 D2 ", "도출 D3 "))]
        rest = [line for line in reversed(lines) if line not in chain]
        for order in permutations(chain):
            ir = compile_source("\n".join([header, *rest, *order]))
            result = evaluate(ir, CASE)
            self.assertEqual(result["activation"], dict(R1=True, R2=None))
            self.assertEqual(list(result["derived"]), ["심사대상", "보완대상", "통지대상"])
            self.assertEqual([c["id"] for step in result["derived"].values()
                              for c in step["clauses"] if c["active"]], ["D1", "D2", "D3"])

    def test_all_inputs(self):
        checked = check_typed(IR)
        self.assertEqual(checked["classes"], 16)
        self.assertEqual(checked["status"], "ENUMERATED")
        for accepted, defect, withdrawn, done in product((True, False), repeat=4):
            case = dict(접수=accepted, 흠결=defect, 철회=withdrawn, 통지기록=done)
            due = accepted and defect and not withdrawn
            result = evaluate(IR, case)
            self.assertEqual(result["activation"], dict(R1=due, R2=due and done))
            self.assertEqual(result["actualActs"]["통지기록"]["value"], done)
            self.assertEqual(result["conflicts"], [])

    def test_obligation_never_creates_record(self):
        case = CASE.copy()
        del case["통지기록"]
        result = evaluate(IR, case)
        self.assertIsNone(result["actualActs"]["통지기록"]["value"])
        self.assertEqual(result["outputs"], {"사건/심사관/통지/의무": ["R1"]})
        self.assertIsNone(result["activation"]["R2"])
        self.assertNotIn("통지기록", case)
        self.assertEqual(result["derived"]["보완대상"]["clauses"][0]["dependencies"], ["심사대상", "흠결"])

    def test_input_override(self):
        for key in ("통지대상", "사건/심사관/통지/의무", "D1"):
            with self.assertRaises(ValueError):
                evaluate(IR, CASE | {key: True})

    def test_cycles(self):
        for guard in ("심사대상", "NOT(통지대상)", "ANY(흠결,보완대상)"):
            with self.assertRaisesRegex(ValueError, "행 .*열 순환 도출 .*→"):
                compile_source(SRC.replace("참 | 접수 |", f"참 | {guard} |"))

    def test_conflict_and_witness(self):
        ir = compile_source(SRC + CONFLICT)
        key = "DERIVATION 심사대상"
        result = evaluate(ir, CASE)
        self.assertEqual(result["conflicts"], [key])
        self.assertIsNone(result["activation"]["R1"])
        step = result["derived"]["심사대상"]
        self.assertTrue(step["conflict"])
        self.assertIsNone(step["value"])
        self.assertEqual([c["unitIds"] for c in step["clauses"] if c["active"]], [["S02"], ["S10"]])
        witness = check_typed(ir)["firstWitness"][key]
        self.assertIn(key, evaluate(ir, witness)["conflicts"])
        self.assertNotIn("심사대상", witness)

    def test_constraints(self):
        ir = compile_source(SRC + CONFLICT + "제약 심사대상\n")
        checked = check_typed(ir)
        self.assertEqual(checked["status"], "UNKNOWN")
        self.assertFalse(checked["firstWitness"])
        self.assertIn("DERIVATION 심사대상", checked["unresolvedWitness"])
        ir = compile_source(SRC + CONFLICT + "제약 NOT(접수)\n")
        self.assertFalse(check_typed(ir)["firstWitness"])

    def test_no_evidence_and_potential_opposition(self):
        src = """EGL 0.2 T
사실 x 입력
사실 y 입력
도출 A 사건 z 참 | x | S01
도출 B 사건 z 거짓 | y | S02
규칙 R 사건 담당 | NOT(z) | - | 의무 기록 | S03"""
        ir = compile_source(src)
        for x, y, expected in [(False, False, None), (True, None, None), (True, True, None),
                               (False, True, True), (True, False, False)]:
            self.assertIs(evaluate(ir, dict(x=x, y=y))["activation"]["R"], expected)

    def test_bad_declarations(self):
        for old, new, msg in [
                ("도출 D1", "도출 D2", "중복"), ("규칙 R1", "규칙 D1", "중복"),
                ("심사대상 참", "통지기록 참", "충돌"), ("D1 사건", "D1 기타", "범위"),
                ("R1 사건", "R1 기타", "범위"), ("행위 통지기록 사건", "행위 통지기록 기타", "범위"),
                ("접수 | S02", "미선언 | S02", "미정의"), ("S04", "근거", "근거"),
                ("통지대상 참", "통지대상 미상", "거짓"), ("통지대상 참", "접수 참", "충돌")]:
            with self.subTest(new=new), self.assertRaisesRegex(ValueError, msg):
                compile_source(SRC.replace(old, new, 1))

    def test_set_and_date_dependencies(self):
        for name, predicate, expected in [
                ("sets", "EXISTS(대상,x,x.보정)", ["항1.보정", "항2.보정"]),
                ("deadlines", "제출일<=마감", ["제출일", "통지일"])]:
            src = MODEL.with_name(name+".egl").read_text(encoding="utf8")
            scope = "출원A" if name == "sets" else "출원"
            ir = compile_source(src + f"도출 D {scope} 검사 참 | {predicate} | S10\n")
            case = json.loads(MODEL.with_name(name+".case.json").read_bytes())
            step = evaluate(ir, case)["derived"]["검사"]
            self.assertTrue(step["value"])
            self.assertEqual(step["clauses"][0]["dependencies"], expected)

    def test_bundle(self):
        raw = subprocess.check_output([sys.executable, "-S", "tools/egl.py", MODEL,
                                       "--facts", json.dumps(CASE), "--bundle"])
        bundle = json.loads(raw)
        self.assertEqual(bundle["ir"]["irVersion"], "2.4")
        self.assertEqual(bundle["ir"], IR)
        self.assertEqual(bundle["result"], evaluate(IR, bundle["facts"]))
