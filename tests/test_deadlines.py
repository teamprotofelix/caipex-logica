"""P19 independent examples for civil-date calculations and integer cut points."""
from pathlib import Path
import json
import operator
import subprocess
import sys
import unittest

from tools.compiler.semantic import compile_source
from tools.compiler.reference import evaluate, check_typed

MODEL = Path("examples/compiler/deadlines.egl")
SRC = MODEL.read_text(encoding="utf8")
CASE = json.loads(MODEL.with_suffix(".case.json").read_bytes())
IR = compile_source(SRC)
POLICY = "1 개월 제외 말일 다음 v2 예시력"
# Fixed expectations, independent of date arithmetic in the implementation.
EXPECTED = [
    ("9999-12-31", "1 일 포함 말일 그대로 v2 -", "9999-12-31", "9999-12-31"),
    ("2024-01-31", POLICY, "2024-02-29", "2024-03-04"),
    ("2024-02-28", "1 일 제외 말일 다음 v2 예시력", "2024-02-29", "2024-03-04"),
    ("2024-02-28", "1 일 포함 말일 다음 v2 예시력", "2024-02-28", "2024-02-28"),
    ("2023-01-31", "1 개월 제외 말일 그대로 v2 -", "2023-02-28", "2023-02-28"),
    ("2024-02-29", "1 년 제외 말일 그대로 v2 -", "2025-02-28", "2025-02-28"),
    ("2023-12-31", "2 개월 포함 말일 그대로 v2 -", "2024-02-28", "2024-02-28"),
    ("2024-03-01", "1 일 제외 말일 다음 v2 예시력", "2024-03-02", "2024-03-04"),
    ("2024-11-30", "1 개월 제외 말일 다음 v2 예시력", "2024-12-30", "2024-12-30"),
]


class Deadlines(unittest.TestCase):
    def test_table(self):
        for start, policy, raw, due in EXPECTED:
            with self.subTest(start=start, policy=policy):
                ir = compile_source(SRC.replace(POLICY, policy))
                d = evaluate(ir, CASE | {"통지일": start})["deadlines"]["마감"]
                self.assertEqual(d, dict(status="CALCULATED", raw=raw, due=due))

    def test_before_on_after(self):
        for day, timely in [("2024-03-03", True), ("2024-03-04", True), ("2024-03-05", False)]:
            result = evaluate(IR, CASE | {"제출일": day})
            self.assertEqual(result["activation"], dict(R1=timely, R2=not timely))
        self.assertFalse(evaluate(IR, CASE | {"항수": 1})["activation"]["R1"])
        self.assertEqual(check_typed(IR)["status"], "UNKNOWN")

    def test_missing_policy(self):
        for word in ("제외", "말일", "다음", "v2", "예시력", "v1"):
            with self.subTest(word=word):
                src = SRC.replace("v1", "-") if word == "v1" else SRC.replace(POLICY, POLICY.replace(word, "-"))
                result = evaluate(compile_source(src), CASE)
                self.assertEqual(result["deadlines"]["마감"]["status"], "UNKNOWN")
                self.assertEqual(result["activation"], dict(R1=None, R2=None))

    def test_no_silent_fallback(self):
        for start, policy in [(None, POLICY), ("2024-01-31", POLICY.replace("말일", "보류")),
                              ("2024-12-01", POLICY), ("9999-12-31", POLICY)]:
            ir = compile_source(SRC.replace(POLICY, policy))
            self.assertEqual(evaluate(ir, CASE | {"통지일": start})["deadlines"]["마감"]["status"], "UNKNOWN")
        ir = compile_source(SRC+"제약 제출일<=마감\n")
        self.assertEqual(evaluate(ir, CASE | {"통지일": None})["status"], "UNKNOWN")
        self.assertEqual(evaluate(ir, CASE | {"제출일": "2024-03-05"})["status"], "OUTSIDE")

    def test_invalid_inputs(self):
        for v in ["2023-02-29", "20240131", "2024-01-01T00:00", True, 20240131]:
            with self.assertRaises(ValueError):
                evaluate(IR, CASE | {"통지일": v})
        for old, new in [("1 개월", "0 개월"), ("제외", "모름"), ("2024-02-29", "2024-02-30"),
                         ("마감 통지일", "마감 항수"), ("<=마감", "<=오타"), ("v2 예시력", "v2 오타"),
                         ("항수>=2", "항수>=마감"), ("항수>=2", "통지일>2")]:
            with self.subTest(new=new), self.assertRaisesRegex(ValueError, "행 .*열"):
                compile_source(SRC.replace(old, new))

    def test_scope(self):
        src = SRC.replace("사실 통지일 : 날짜 통지된 날짜",
                          "객체 A 출원 | S01\n필드 A.통지일 : 날짜 통지 | S01")
        with self.assertRaisesRegex(ValueError, "범위 밖"):
            compile_source(src.replace("마감 통지일", "마감 A.통지일"))

    def test_bundle(self):
        raw = subprocess.check_output([sys.executable, "-S", "tools/egl.py", MODEL,
                                       "--facts", json.dumps(CASE), "--bundle"])
        bundle = json.loads(raw)
        self.assertEqual(bundle["ir"], IR)
        self.assertEqual(bundle["result"], evaluate(IR, bundle["facts"]))
        self.assertEqual(IR["calendars"][0]["version"], "v1")
        self.assertEqual(IR["calendars"][0]["unitIds"], ["S01"])
        self.assertEqual(IR["deadlines"][0]["policy"]["version"], "v2")
        self.assertEqual(IR["deadlines"][0]["unitIds"], ["S02"])

    def test_integer_relations(self):
        for op, fn in [(">", operator.gt), ("<", operator.lt), (">=", operator.ge),
                       ("<=", operator.le), ("=", operator.eq)]:
            ir = compile_source(f"EGL 0.2 T\n사실 n : 정수 수\n규칙 R A B | n{op}-2 | - | 의무 기록 | S01")
            for n in (-3, -2, -1, None):
                self.assertEqual(evaluate(ir, {"n": n})["activation"]["R"], None if n is None else fn(n, -2))

    def test_gap_witness(self):
        ir = compile_source("""EGL 0.2 T
사실 n : 정수 수
제약 NOT(n=1)
규칙 A X Y | n>1 | - | 의무 기록 | S01
규칙 B X Y | n<3 | - | 금지 기록 | S02
규칙 C X Y | ALL(n>2,n<3) | - | 허용 검토 | S03""")
        checked = check_typed(ir)
        self.assertEqual(checked["unreachable"], ["C"])
        key = "LOG-001 X/Y/기록"
        self.assertEqual(checked["firstWitness"][key], {"n": 2})
        self.assertIn(key, evaluate(ir, {"n": 2})["conflicts"])

    def test_set(self):
        src = MODEL.with_name("sets.egl").read_text(encoding="utf8")
        ir = compile_source(src.replace(": 논리", ": 정수").replace("x.보정)", "x.보정>=2)"))
        r = evaluate(ir, {"항1.보정": 2, "항2.보정": 1})
        self.assertEqual(r["activation"], dict(R1=False, R2=True, R3=False))
        self.assertEqual(ir["nodes"][-1]["predicate"], "x.보정>=2")
