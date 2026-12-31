"""Compare exception chains with an independent decision table and its completions."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools.compiler.semantic import compile_source
from tools.compiler.reference import evaluate, check_typed

MODEL = Path("examples/compiler/exceptions.egl")
SRC = MODEL.read_text(encoding="utf8")
IR = compile_source(SRC)
CASE = json.loads(MODEL.with_suffix(".case.json").read_bytes())
TABLE = {"000": None, "001": None, "010": None, "011": None,
         "100": "R1", "101": "R1", "110": "R2", "111": "R3"}


class Exceptions(unittest.TestCase):
    def test_all_completions(self):
        for row in product((False, True, None), repeat=3):
            matches = [winner for bits, winner in TABLE.items()
                       if all(v is None or int(v) == int(b) for v, b in zip(row, bits))]
            expected = {}
            for rid in ("R1", "R2", "R3"):
                outcomes = {winner == rid for winner in matches}
                expected[rid] = outcomes.pop() if len(outcomes) == 1 else None
            result = evaluate(IR, dict(zip(("신청", "비공개", "동의"), row)))
            self.assertEqual(result["activation"], expected, row)
            self.assertEqual(result["conflicts"], [])
        checked = check_typed(IR)
        self.assertEqual((checked["classes"], checked["unreachable"], checked["firstWitness"]), (8, [], {}))

    def test_suppression_trace(self):
        result = evaluate(IR, CASE)
        self.assertEqual(result["outputs"], {"사건/담당자/공개/의무": ["R3"]})
        self.assertEqual(result["eligible"], dict(R1=True, R2=True, R3=True))
        for target, child, source in [("R1", "R2", "S04"), ("R2", "R3", "S05")]:
            link, = result["suppressed"][target]
            self.assertEqual((link["target"], link["rule"], link["unitIds"]), (target, child, [source]))
            self.assertEqual(link["scope"], "사건")
        self.assertEqual(result["evidence"]["R3"]["unitIds"], ["S03"])

    def test_unknown_is_not_definite_suppression(self):
        result = evaluate(IR, CASE | {"동의": None})
        self.assertEqual(result["activation"], dict(R1=False, R2=None, R3=None))
        self.assertFalse(result["outputs"])
        self.assertNotIn("R2", result["suppressed"])
        self.assertEqual(result["pendingPriority"]["R2"][0]["rule"], "R3")

    def test_order(self):
        lines = SRC.splitlines()
        ir = compile_source("\n".join(lines[:4] + lines[4:][::-1]))
        self.assertEqual([e["rule"] for e in ir["exceptions"]], ["R2", "R3"])
        for row in product((True, False), repeat=3):
            case = dict(zip(CASE, row))
            self.assertEqual(evaluate(ir, case)["activation"], evaluate(IR, case)["activation"])

    def test_without_priority_evidence(self):
        ir = compile_source(SRC.split("S04")[0] + "-\n" + SRC.splitlines()[-1])
        case = CASE | {"동의": False}
        result = evaluate(ir, case)
        self.assertFalse(result["suppressed"])
        self.assertEqual(result["unranked"][0]["unitIds"], [])
        key = "LOG-001 사건/담당자/공개"
        self.assertEqual(result["conflicts"], [key])
        self.assertIn(key, evaluate(ir, check_typed(ir)["firstWitness"][key])["conflicts"])

    def test_parallel_exceptions_do_not_rank_each_other(self):
        ir = compile_source(SRC + "규칙 R4 사건 담당자 | 신청 | - | 허용 공개 | S06\n예외 R4 R1 | S07\n")
        r = evaluate(ir, CASE | {"동의": False})
        self.assertEqual({e["rule"] for e in r["suppressed"]["R1"]}, {"R2", "R4"})
        self.assertEqual(r["conflicts"], ["LOG-001 사건/담당자/공개"])

    def test_local_unless_and_constraints(self):
        ir = compile_source(SRC.replace("비공개 | - |", "비공개 | 동의 |") + "제약 신청\n")
        self.assertEqual(evaluate(ir, CASE)["activation"], dict(R1=True, R2=False, R3=False))
        outside = evaluate(ir, CASE | {"신청": False})
        self.assertEqual(outside["status"], "OUTSIDE")
        self.assertFalse(outside["outputs"])

    def test_derived_guard(self):
        ir = compile_source(SRC.replace("| 비공개 |", "| 대상 |") +
                            "도출 D 사건 대상 참 | 비공개 | S06\n")
        result = evaluate(ir, CASE)
        self.assertTrue(result["derived"]["대상"]["value"])
        self.assertEqual(result["activation"], dict(R1=False, R2=False, R3=True))

    def test_invalid_links(self):
        for old, new, message in [
                ("예외 R2 R1", "예외 R2", "대상 ID"), ("예외 R2 R1", "예외 R2 X", "미선언"),
                ("예외 R2 R1", "예외 X R1", "미선언"), ("예외 R2 R1", "예외 R2 R2", "순환"),
                ("예외 R2 R1", "예외 R2 R3", "순환"), ("재예외 R3 R2", "재예외 R3 R1", "재예외 대상"),
                ("재예외 R3 R2", "예외 R3 R2", "예외 대상"), ("S04", "미확인", "근거"),
                ("R2 사건", "R2 기타", "범위"), ("R2 사건 담당자", "R2 사건 신청인", "주체"),
                ("금지 공개", "금지 통지", "행위"), ("예외 R2 R1", "예외 R2 R1 | S06\n예외 R2 R1", "중복")]:
            with self.subTest(new=new), self.assertRaisesRegex(ValueError, "행 .*열 .*"+message):
                compile_source(SRC.replace(old, new, 1))

    def test_bundle_and_tamper(self):
        cmd = [sys.executable, "-S", "tools/egl.py", MODEL]
        bundle = json.loads(subprocess.check_output(cmd + ["--facts", json.dumps(CASE), "--bundle"]))
        self.assertEqual(bundle["ir"], IR)
        self.assertEqual(bundle["result"], evaluate(IR, CASE))
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"ir.json"
            bundle["ir"]["exceptions"][0]["target"] = "R3"
            path.write_text(json.dumps(bundle["ir"]))
            proc = subprocess.run(cmd + ["--verify-ir", path], capture_output=True)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("불일치", json.loads(proc.stderr)["reason"])
