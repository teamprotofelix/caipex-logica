"""P22 direct decision table and replay checks, independent of the engine's encoding."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import unittest

from tools.compiler.semantic import compile_source
from tools.compiler.reference import check_typed, evaluate

MODEL = Path("examples/compiler/modalities.egl")
SRC = MODEL.read_text(encoding="utf8")
CASE = json.loads(MODEL.with_suffix(".case.json").read_bytes())
IR = compile_source(SRC)
MODES = "의무 금지 허용 재량 면제".split()
# Explicitly invert the direction for the five omission forms.
INVERSE = dict(zip(MODES, "금지 의무 면제 재량 허용".split()))
CLASH = {"의무": {"금지", "재량", "면제"}, "금지": {"의무", "허용", "재량"},
         "허용": {"금지"}, "재량": {"의무", "금지"}, "면제": {"의무"}}


def pair(left="의무 작위", right="금지 작위"):
    return f"""EGL 0.2 T
사실 조건 신청함
규칙 A 사건 담당 | 조건 | - | {left} 제출 자료 접수시 | S01
규칙 B 사건 담당 | 조건 | - | {right} 제출 자료 접수시 | S02
"""


def evaluate_pair(src):
    return evaluate(compile_source(src), {"조건": True})


class Modalities(unittest.TestCase):
    def test_all_100_signed_pairs(self):
        forms = list(product(MODES, ("작위", "부작위")))
        for (left, a), (right, b) in product(forms, repeat=2):
            with self.subTest(left=left, a=a, right=right, b=b):
                result = evaluate_pair(pair(left+" "+a, right+" "+b))
                x = left if a == "작위" else INVERSE[left]
                y = right if b == "작위" else INVERSE[right]
                self.assertEqual(bool(result["conflicts"]), y in CLASH[x])
                self.assertEqual(result["modalStatus"], "CHECKED")

    def test_context(self):
        for old, new in [("사건", "다른사건"), ("담당", "신청인"), ("제출", "열람"),
                         ("자료", "사본"), ("접수시", "보정시")]:
            src = pair().replace(old, new, 1)
            self.assertFalse(evaluate_pair(src)["conflicts"])
            self.assertFalse(check_typed(compile_source(src))["firstWitness"])
            with self.assertRaisesRegex(ValueError, "불일치"):
                compile_source(src+"예외 B A | S03\n")

    def test_exemption_is_not_prohibition(self):
        result = evaluate_pair(pair("면제 작위", "허용 작위"))
        self.assertFalse(result["conflicts"])
        self.assertIn("사건/담당/제출/자료/접수시/작위/면제", result["outputs"])
        self.assertTrue(evaluate_pair(pair("금지 작위", "허용 작위"))["conflicts"])

    def test_shorthand(self):
        src = pair("의무 작위", "면제 작위").replace(" 작위", "").replace(" 자료 접수시", "")
        self.assertTrue(evaluate_pair(src)["conflicts"])
        self.assertEqual(compile_source(src.replace("면제", "금지"))["irVersion"], "2")
        with self.assertRaises(ValueError):
            compile_source(src.replace("0.2", "0.1"))

    def test_replay(self):
        self.assertEqual(IR["irVersion"], "2.6")
        result = evaluate(IR, CASE)
        self.assertFalse(result["activation"]["R1"])
        self.assertFalse(result["conflicts"])
        checks = check_typed(IR)
        self.assertEqual(checks["classes"], 8)
        key, = checks["firstWitness"]
        self.assertEqual(key, "LOG-001 사건/신청인/제출/증명서/접수시 R1/R3")
        witness = checks["firstWitness"][key]
        self.assertEqual(witness, CASE | {"기제출": False})
        replay = evaluate(IR, witness)
        self.assertEqual(replay["conflicts"], [key])
        self.assertEqual(replay["evidence"]["R3"]["unitIds"], ["S03"])

    def test_priority(self):
        src = pair()+"예외 B A | -\n"
        r = evaluate_pair(src)
        self.assertEqual(r["modalStatus"], "UNKNOWN")
        self.assertFalse(r["conflicts"])
        key, = r["pendingConflicts"]
        checked = check_typed(compile_source(src))
        self.assertEqual(checked["status"], "UNKNOWN")
        self.assertFalse(checked["firstWitness"])
        self.assertEqual(checked["unresolvedWitness"][key], {"조건": True})
        resolved = evaluate_pair(src.replace("B A | -", "B A | S03"))
        self.assertEqual(resolved["activation"], dict(A=False, B=True))
        self.assertFalse(resolved["pendingConflicts"])
        self.assertEqual(resolved["modalStatus"], "CHECKED")

    def test_third_rule_and_unknown(self):
        ir = compile_source(SRC.split("S05")[0]+"-\n")
        r = evaluate(ir, CASE)
        self.assertEqual(len(r["pendingConflicts"]), 2)
        self.assertFalse(r["conflicts"])
        self.assertEqual(evaluate(IR, CASE | {"기제출": None})["modalStatus"], "UNKNOWN")

    def test_remaining_modes(self):
        for mode in "간주 추정 원칙 필요 불가 권고".split():
            src = pair().replace("금지 작위 제출", mode+" 작위 조건")
            r = evaluate_pair(src)
            self.assertEqual(r["uncheckedModes"], ["B"])
            self.assertFalse(r["conflicts"])
            self.assertTrue(r["activation"]["B"])
            with self.assertRaisesRegex(ValueError, "부작위"):
                compile_source(src.replace(mode+" 작위", mode+" 부작위"))

    def test_invalid_form(self):
        for old, new in [("의무 작위", "의무 미상"), ("의무 작위", "기타 작위"),
                         ("의무 작위 제출 자료 접수시", "의무 제출"), ("자료 접수시", "자료"),
                         ("접수시", "A/B")]:
            with self.assertRaisesRegex(ValueError, "행 .*열"):
                compile_source(pair().replace(old, new, 1))

    def test_bundle(self):
        raw = subprocess.check_output([sys.executable, "-S", "tools/egl.py", MODEL,
                                       "--facts", json.dumps(CASE), "--bundle"])
        bundle = json.loads(raw)
        self.assertEqual(bundle["ir"], IR)
        self.assertEqual(bundle["result"], evaluate(IR, CASE))
