"""Regression table for P03. Domains are independent of the rules being tested."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.egl import check, parse, partial

BASE = """EGL 0.1 가상
사실 D 판단 대상
사실 A 요건 충족
규칙 R 건 담당자 | ALL(D,A) | - | 의무 기록 | S01
"""
TARGET = "건/담당자/기록"
GAP = "COM-001 " + TARGET
QUESTION = dict(questionId="Q1", model="main", requiredWhen="D", allowedModes=["의무"],
                observe=[TARGET], exclusive=[], compare=None, interpretationId="A",
                unitIds=["S01"], constraintUnitIds=[], rationale="대상 건은 요건과 무관하게 기록한다.")


def evaluate(text=BASE, **changes):
    return check(parse(text), question=QUESTION | changes)


def cli(*args):
    return subprocess.run([sys.executable, "tools/egl.py", *args], capture_output=True,
                          encoding="utf-8")


class Domain(unittest.TestCase):
    def test_missing_row(self):
        result = evaluate()
        self.assertEqual(result["firstWitness"][GAP]["input"], {"D": True, "A": False})
        self.assertEqual((result["requiredCases"], result["outsideCases"]), (2, 2))
        complete = BASE + "규칙 N 건 담당자 | ALL(D,NOT(A)) | - | 의무 기록 | S02"
        self.assertNotIn(GAP, evaluate(complete)["firstWitness"])

    def test_wrong_scope_actor_action_or_mode(self):
        for head, effect in [("타건 담당자", "의무 기록"), ("건 대리인", "의무 기록"),
                             ("건 담당자", "의무 보관"), ("건 담당자", "권고 기록")]:
            with self.subTest(head=head, effect=effect):
                model = BASE + f"규칙 N {head} | D | - | {effect} | S02"
                self.assertIn(GAP, evaluate(model)["firstWitness"])

    def test_allowed_modes(self):
        model = BASE + "규칙 N 건 담당자 | D | - | 권고 기록 | S02"
        self.assertEqual(evaluate(model, allowedModes=["의무", "권고"])["firstWitness"], {})

    def test_empty_domain(self):
        result = evaluate(BASE + "제약 NOT(D)")
        self.assertEqual((result["status"], result["requiredCases"]), ("UNKNOWN", 0))
        self.assertEqual(result["cases"], 2)
        self.assertNotIn(GAP, result["firstWitness"])

    def test_inconsistent_background(self):
        result = evaluate(BASE + "제약 A\n제약 NOT(A)")
        self.assertEqual(result, dict(status="UNKNOWN", reason="배경 제약 모순", cases=0))

    def test_unreachable_reasons(self):
        model = BASE + "규칙 X 건 담당자 | D | D | 의무 저장 | S02\n제약 NOT(A)"
        result = evaluate(model)
        self.assertEqual(result["unreachableReasons"], {"R": "LOG-002", "X": "LOG-003"})
        self.assertEqual(result["unreachable"], ["R", "X"])

    def test_limit(self):
        for size in (14, 15):
            text = BASE + "".join(f"사실 X{i} 보조\n" for i in range(size-2))
            result = evaluate(text)
            if size == 14:
                self.assertEqual(result["cases"], 16384)
            else:
                self.assertEqual(result["status"], "UNKNOWN")
                self.assertNotIn("firstWitness", result)

    def test_exclusive_actions(self):
        model = BASE + "규칙 X 건 담당자 | A | - | 의무 삭제 | S02"
        delete = "건/담당자/삭제"
        self.assertEqual(check(parse(model))["firstWitness"], {})
        result = evaluate(model, observe=[TARGET, delete], requiredWhen=None,
                          exclusive=[[TARGET + "/의무", delete + "/의무"]])
        key, = result["firstWitness"]
        self.assertTrue(key.startswith("LOG-001 "))
        self.assertEqual(result["firstWitness"][key]["input"], {"D": True, "A": True})

    def test_no_implicit_conflict(self):
        model = BASE + "규칙 X 건 담당자 | D | - | 권고 기록 | S02\n규칙 Y 건 담당자 | D | A | 원칙 기록 | S03"
        self.assertFalse(check(parse(model))["firstWitness"])
        result = evaluate(model, requiredWhen=None, exclusive=[["의무", "권고"]])
        self.assertEqual(len(result["firstWitness"]), 1)

    def test_question_excludes_other_target_conflict(self):
        model = BASE + "규칙 X 건 담당자 | D | - | 금지 기록 | S02"
        self.assertFalse(evaluate(model, requiredWhen=None, observe=["건/담당자/보관"])["firstWitness"])

    def test_partial_not_jointly_satisfiable(self):
        model = parse(BASE + "제약 ANY(D,A)\n제약 ANY(D,NOT(A))")
        result = partial(model, {"D": False})
        self.assertEqual(result["constraints"], [None, None])
        self.assertEqual(result["status"], "OUTSIDE")
        self.assertEqual(result["activation"], {})

    def test_partial_preserves_unknown(self):
        model = parse(BASE + "제약 A")
        self.assertIsNone(partial(model, {"D": True, "A": None})["activation"]["R"])
        self.assertIs(partial(model, {"D": False})["activation"]["R"], False)
        self.assertEqual(partial(model, {"A": False})["status"], "OUTSIDE")
        self.assertIs(partial(model, {"D": True, "A": True})["activation"]["R"], True)

    def test_order_and_name(self):
        original = parse(BASE + "제약 D\n제약 ANY(D,A)")
        reversed_text = BASE.replace("사실 D 판단 대상\n사실 A 요건 충족",
                                     "사실 A 요건 충족\n사실 D 판단 대상")
        reordered = parse(reversed_text + "제약 ANY(A,D)\n제약 D")
        self.assertFalse(check(original, reordered)["firstWitness"])
        with self.assertRaises(ValueError):
            check(parse(BASE), parse(BASE.replace("D", "대상")))
        with self.assertRaises(ValueError):
            check(parse(BASE), parse(BASE.replace("판단 대상", "신청인")))

    def test_duplicate_declarations(self):
        for extra in ("사실 D 중복", BASE.splitlines()[-1]):
            with self.assertRaises(ValueError):
                parse(BASE + extra)


class CommandLine(unittest.TestCase):
    def test_contract_conflict_once(self):
        root = Path("tests/fixtures/contract/LOGICA_SYNTHETIC_CONFLICT_all")
        result = cli(root / "models/A/main.egl", "--checks", root / "checks.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        hits = json.loads(result.stdout)["questions"]["Q1"]["firstWitness"]
        self.assertEqual(list(hits), ["LOG-001 사건/담당자/기록"])

    def test_amend(self):
        result = cli("examples/amend.egl", "--checks", "examples/amend.checks.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        answer = json.loads(result.stdout)["questions"]["AMEND_A2"]
        self.assertEqual(answer["requiredCases"], 8)
        self.assertEqual(answer["firstWitness"], {})

    def test_bad_question(self):
        with TemporaryDirectory() as folder:
            file = Path(folder, "main.egl")
            file.write_text(BASE, encoding="utf-8")
            questions = Path(folder, "checks.json")
            for bad in ([], [QUESTION, QUESTION], [QUESTION | {"requiredWhen": "Z"}],
                        [QUESTION | {"model": "other"}], [QUESTION | {"allowedModes": ["임의"]}],
                        [{k: v for k, v in QUESTION.items() if k != "allowedModes"}]):
                with self.subTest(rows=bad):
                    questions.write_text(json.dumps(bad), encoding="utf-8")
                    result = cli(file, "--checks", questions)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(json.loads(result.stderr)["status"], "FAILED")

    def test_model_folder_requires_interpretation(self):
        with TemporaryDirectory() as folder:
            file = Path(folder, "models/B/main.egl")
            file.parent.mkdir(parents=True)
            file.write_text(BASE, encoding="utf-8")
            questions = Path(folder, "checks.json")
            for key in ("main", "A/main", "B/main"):
                questions.write_text(json.dumps([QUESTION | {"model": key}]), encoding="utf-8")
                self.assertEqual(cli(file, "--checks", questions).returncode, 2)

    def test_partial_cli(self):
        result = cli("examples/amend.egl", "--facts", '{"보정검토":true}')
        self.assertEqual(result.returncode, 0, result.stderr)
        answer = json.loads(result.stdout)
        self.assertEqual(answer["status"], "COMPATIBLE")
        self.assertIsNone(answer["activation"]["A2"])

    def test_facts_input_errors(self):
        for value in ('{"보정검토":0}', '{"보정검토":true,"보정검토":false}', '{"없는사실":null}', '{'):
            result = cli("examples/amend.egl", "--facts", value)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stderr)["status"], "FAILED")
