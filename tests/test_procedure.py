"""P26 finite runs, rule/event separation and replay."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.compiler.semantic import compile_source, VALIDATOR, SCHEMA
from tools.compiler.procedure import execute
from tools.schema_support import KitValidator
from tools import model_bundle

BASE = Path("examples/compiler")
SRC = (BASE / "procedure.egl").read_text()
CASE = json.loads((BASE / "procedure.case.json").read_text())
IR = compile_source(SRC)


def trace(events, facts=None, ir=IR):
    return execute(ir, dict(events=events, facts=CASE["facts"] if facts is None else facts))


class Procedure(unittest.TestCase):
    def test_normal(self):
        run = execute(IR, CASE)
        self.assertEqual(run["status"], "COMPLETED")
        self.assertEqual(run["structurallyUnreachable"], ["미연결"])
        self.assertEqual(run["caseUnreachable"], ["미연결", "보류"])
        self.assertEqual([s["transition"] for s in run["steps"]], ["T1", "T2"])
        self.assertEqual(run["steps"][0]["candidates"][0]["unitIds"], ["S03"])
        self.assertEqual(run["steps"][0]["candidates"][0]["at"]["line"], 15)

    def test_skipped_and_open(self):
        for events, status in [([], "OPEN"), (["결정"], "REJECTED")]:
            run = trace(events)
            self.assertTrue(run["ruleResult"]["activation"]["R1"])
            self.assertEqual(run["current"], "접수")
            self.assertEqual(run["status"], status)
            self.assertEqual(run["consumed"], 0)
        self.assertEqual(trace(["결정"])["steps"][0]["available"], ["통지"])
        self.assertEqual(trace(["결정"], {"흠결": False, "철회": False})["status"], "COMPLETED")

    def test_blocked(self):
        run = trace(["중지"], {"흠결": True, "철회": True})
        self.assertEqual(run["status"], "BLOCKED")
        self.assertEqual(run["blockedStates"], ["보류"])
        self.assertEqual(run["consumed"], 1)
        self.assertFalse(run["ruleResult"]["activation"]["R1"])

    def test_ambiguity_and_unknown(self):
        self.assertEqual(trace(["통지"], {"흠결": True})["status"], "UNKNOWN")
        for guard, expected in [("-", "AMBIGUOUS"), ("철회", "UNKNOWN")]:
            ir = compile_source(SRC + f"전이 T5 접수 결정 보류 | {guard} | S08\n")
            run = trace(["결정"], {"흠결": False}, ir)
            self.assertEqual(run["status"], expected)
            self.assertEqual(run["current"], "접수")

    def test_constraints(self):
        ir = compile_source(SRC + "제약 NOT(철회)\n")
        for value, status in [(True, "OUTSIDE"), (None, "UNKNOWN")]:
            run = trace(["결정"], {"흠결": False, "철회": value}, ir)
            self.assertEqual(run["status"], status)
            self.assertFalse(run["steps"])

    def test_extra_terminal_event(self):
        run = trace(["통지", "결정", "중지"])
        self.assertEqual(run["status"], "REJECTED")
        self.assertEqual(run["consumed"], 2)
        self.assertEqual(run["current"], "종결")

    def test_no_rule_required_and_loop(self):
        ir = compile_source("""EGL 0.2 가상
상태 A | S1
상태 B | S2
사건 반복 | S3
사건 끝 | S4
초기 A | S1
종료 B | S2
전이 T A 반복 A | - | S3
전이 U A 끝 B | - | S4
""")
        self.assertEqual(trace(["반복"]*5+["끝"], {}, ir)["consumed"], 6)

    def test_dates_in_guard(self):
        src = (BASE/"deadlines.egl").read_text()
        ir = compile_source(src + """
상태 A | S1
상태 B | S2
초기 A | S1
종료 B | S2
사건 제출 | S3
전이 T A 제출 B | 제출일<=마감 | S3
""")
        case = {"통지일": "2024-01-31", "제출일": "2024-03-04", "항수": 2}
        self.assertEqual(trace(["제출"], case, ir)["status"], "COMPLETED")
        case["제출일"] = "2024-03-05"
        self.assertEqual(trace(["제출"], case, ir)["status"], "BLOCKED")

    def test_invalid_declarations(self):
        for src in [SRC.replace("0.2", "0.1"), SRC.replace("초기 접수", "초기 미정"),
                    SRC.replace("T2 통지완료", "T2 종결"), SRC.replace("T3 접수 결정", "T3 접수 확정"),
                    SRC.replace("T3 접수", "T1 접수"), SRC.replace("NOT(흠결)", "미선언"),
                    SRC.replace("종료 종결 | S04", ""), SRC.replace("| S07", "| 근거"),
                    SRC+"초기 접수 | S10", SRC+"상태 접수 | S11"]:
            with self.subTest(src=src), self.assertRaises(ValueError):
                compile_source(src)

    def test_bad_trace(self):
        for value in [None, {}, {"facts": {}, "events": "통지"}, {"facts": [], "events": []},
                      {"facts": {}, "events": ["무효"]}, {"facts": {"흠결": 1}, "events": []}]:
            with self.assertRaises(ValueError):
                execute(IR, value)

    def test_schema(self):
        bad = deepcopy(IR)
        del bad["procedure"]["transitions"][0]["sourceAt"]
        for validator in [VALIDATOR, KitValidator(SCHEMA)]:
            self.assertFalse(list(validator.iter_errors(IR)))
            self.assertTrue(list(validator.iter_errors(bad)))

    def test_completed_with_unknown_rule(self):
        src = SRC + "사실 추가 추가 확인\n규칙 R2 출원 심사관 | 추가 | - | 의무 작위 처리 서류 심사시 | S08\n"
        manifest, files = model_bundle.generate(src.encode(), json.dumps(CASE).encode())
        self.assertEqual(json.loads(files["run.json"])["status"], "COMPLETED")
        self.assertEqual(manifest["status"], "partial")
        self.assertIn({"state": "UNKNOWN", "scope": "rules"}, json.loads(files["diagnostics.json"]))

    def test_archive_replay(self):
        for suffix, status in [("", "complete"), ("-skip", "partial"), ("-stop", "partial")]:
            case = (BASE/f"procedure{suffix}.case.json").read_bytes()
            manifest, files = model_bundle.generate(SRC.encode(), case)
            self.assertEqual(manifest["status"], status)
            with TemporaryDirectory() as folder:
                for name, data in files.items():
                    (Path(folder)/name).write_bytes(data)
                self.assertEqual(model_bundle.verify(Path(folder)), (manifest, files))
                (Path(folder)/"run.json").write_bytes(b"{}")
                with self.assertRaises(ValueError):
                    model_bundle.verify(Path(folder))
