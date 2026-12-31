"""P18 quantified predicates against explicit finite completions."""
import json
import operator
from itertools import product
from pathlib import Path
import unittest

from tools.compiler.semantic import compile_source
from tools.compiler.reference import evaluate, check_typed

MODEL = Path("examples/compiler/sets.egl")
SRC = MODEL.read_text(encoding="utf8")
CASE = json.loads(MODEL.with_suffix(".case.json").read_bytes())
OPS = {"=": operator.eq, "<": operator.lt, ">": operator.gt,
       "<=": operator.le, ">=": operator.ge}


def consensus(results):
    answers = set(results)
    return answers.pop() if len(answers) == 1 else None


class Sets(unittest.TestCase):
    def test_explicit_expansion(self):
        # Thresholds through 3: four additional positives suffice to cross every boundary.
        for length, complete in product(range(3), (True, False)):
            ids = ["항1", "항2"][:length]
            src = SRC.replace("항1,항2", ",".join(ids) or "-")
            if not complete:
                src = src.replace(" 완전 ", " 불완전 ")
            checks = list(product(OPS, range(4)))
            for i, (op, n) in enumerate(checks):
                src += f"규칙 C{i} 출원A 담당 | COUNT(대상,y,y.보정){op}{n} | - | 의무 검토 | S07\n"
            ir = compile_source(src)
            for row in product((True, False, None), repeat=length):
                case = CASE | {m+".보정": v for m, v in zip(ids, row)}
                actual = evaluate(ir, case)["activation"]
                full = list(product(*[(True, False) if v is None else (v,) for v in row]))
                tails = [()] if complete else [(), (False,), (True,)]
                expected = dict(R1=consensus(all(r+t) for r in full for t in tails),
                                R2=consensus(any(r+t) for r in full for t in tails))
                for i, (op, n) in enumerate(checks):
                    expected[f"C{i}"] = consensus(OPS[op](sum(r)+k, n) for r in full
                                                  for k in range(1 if complete else 5))
                expected["R3"] = expected["C"+str(checks.index((">=", 2)))]
                self.assertEqual(actual, expected, (complete, row))

    def test_empty_without_facts(self):
        src = "\n".join(line for line in SRC.splitlines() if not line.startswith(("객체 항", "필드")))
        ir = compile_source(src.replace("항1,항2", "-"))
        self.assertEqual(evaluate(ir, {})["activation"], dict(R1=True, R2=False, R3=False))
        self.assertEqual(check_typed(ir)["classes"], 1)
        self.assertEqual(ir["nodes"][0]["predicate"], "x.보정")
        self.assertNotEqual(ir, compile_source(src.replace("항1,항2", "-").replace("보정", "철회")))

    def test_trace(self):
        ir = compile_source(SRC)
        self.assertEqual(ir["irVersion"], "2.2")
        self.assertEqual(ir["sets"][0]["unitIds"], ["S01"])
        trace = evaluate(ir, CASE)["quantifiers"]
        self.assertEqual(trace[0]["members"], {"항1": True, "항2": False})
        self.assertEqual(trace[0]["at"]["line"], 8)
        self.assertEqual(trace[2]["lower"], 1)
        partial = evaluate(ir, CASE | {"항2.보정": None})["quantifiers"][-1]
        self.assertEqual((partial["lower"], partial["upper"], partial["value"]), (1, 2, None))

    def test_incomplete(self):
        src = SRC.replace(" 완전 ", " 불완전 ")
        ir = compile_source(src)
        self.assertIsNone(evaluate(ir, CASE)["quantifiers"][-1]["upper"])
        self.assertEqual(check_typed(ir)["status"], "UNKNOWN")
        self.assertIsNone(check_typed(ir)["unreachable"])
        ir = compile_source(src+"제약 FORALL(대상,y,y.보정)\n")
        self.assertEqual(evaluate(ir, CASE)["status"], "OUTSIDE")
        self.assertEqual(evaluate(ir, CASE | {"항2.보정": True})["status"], "UNKNOWN")
        self.assertEqual(check_typed(ir)["status"], "UNKNOWN")

    def test_nested_boolean_and_exception(self):
        src = SRC.replace("보정 : 논리", "보정 : 정수").replace("x.보정)", "NOT(x.보정=0))")
        src = src.replace("| - | 의무 검토", "| ALL(EXISTS(대상,y,y.보정=0),NOT(FORALL(대상,z,z.보정=1))) | 의무 검토")
        result = evaluate(compile_source(src), {"항1.보정": 1, "항2.보정": 0})
        self.assertFalse(result["activation"]["R2"])

    def test_witness(self):
        ir = compile_source(SRC+"규칙 R4 출원A 심사관 | EXISTS(대상,z,z.보정) | - | 금지 검토 | S07\n")
        key = "LOG-001 출원A/심사관/검토"
        case = check_typed(ir)["firstWitness"][key]
        self.assertEqual(evaluate(ir, case)["conflicts"], [key])
        self.assertIn(True, evaluate(ir, case)["quantifiers"][1]["members"].values())

    def test_rejections(self):
        for old, new, msg in [
                ("항1,항2", "항1,항1", "중복"), ("항1,항2", "항1,C", "소속"),
                ("완전", "모름", "완전"), ("대상,x", "오타,x", "미선언"),
                ("대상,x", "대상,항1", "충돌"), ("x.보정", "y.보정", "변수"),
                ("x.보정", "항1.보정", "변수"), ("| - |", "| x.보정 |", "미정의"),
                ("R1 출원A", "R1 항1", "범위 밖"), (">=2", "=-1", "경계"),
                (">=2", "", "연산자"), ("항2.보정 : 논리", "항2.보정 : 정수", "불일치"),
                ("x.보정", "EXISTS(대상,y,y.보정)", "중첩"),
                ("객체 항2 청구항 출원A", "객체 B 출원 | S04\n객체 항2 청구항 B", "소속")]:
            with self.subTest(new=new), self.assertRaisesRegex(ValueError, "행 .*열 .*"+msg):
                compile_source(SRC.replace(old, new, 1))

    def test_old_names(self):
        for v in ("0.1", "0.2"):
            ir = compile_source(f"EGL {v} test\n사실 COUNT 수\n규칙 R A B | COUNT | - | 의무 기록 | S01")
            self.assertEqual(ir["irVersion"], "2")
