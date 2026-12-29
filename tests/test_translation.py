"""P02 attribution checks and independent, hand-authored interpretation cases."""
import io
import json
import re
import subprocess
import sys
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.egl import active, parse
from tools.source_map import main, read_translation, validate

ROOT = Path("examples/translation")


def outputs(model, inputs):
    return {(rule["scope"], rule["actor"], rule["mode"], rule["action"])
            for rule in model["rules"] if active(rule, inputs) is True}


class Attribution(unittest.TestCase):
    def setUp(self):
        self.units, self.facts, self.progress, self.models = read_translation(ROOT)

    def check_links(self):
        return validate(self.units, self.facts, self.progress, self.models)

    def test_source_complete(self):
        lines = (ROOT / "source.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 14)
        for i, (line, row) in enumerate(zip(lines, self.units, strict=True), 1):
            self.assertEqual((row["unitId"], row["quote"], row["location"]),
                             (f"S{i:02}", line, f"{i}행"))
        result = self.check_links()
        self.assertEqual((result["mapped"], result["facts"], result["rules"]), (9, 10, 16))
        self.assertEqual([x["unitId"] for x in result["excluded"]],
                         ["S01", "S06", "S07", "S08", "S14"])
        self.assertEqual(self.progress["units"]["S14"], "blocked")
        self.assertEqual(self.progress["unresolved"], ["제9조", "별표 3"])

    def test_mismatched_definition(self):
        self.facts[0]["definition"] = "다른 신청이 접수됨"
        with self.assertRaisesRegex(ValueError, "사실 정의"):
            self.check_links()

    def test_mismatched_fact_source(self):
        self.facts[0]["unitIds"] = ["S01"]
        with self.assertRaisesRegex(ValueError, "사실 역참조"):
            self.check_links()

    def test_missing_footnote(self):
        self.models["A/main"]["rules"][0]["source"] = "S02 S03"
        with self.assertRaisesRegex(ValueError, "S05 규칙 역참조"):
            self.check_links()

    def test_progress_gap(self):
        self.progress["done"] = [{"start": 3, "end": 3}]
        self.units[0]["pages"]["end"] = 3
        with self.assertRaisesRegex(ValueError, "진행표 범위 밖"):
            self.check_links()

    def test_manual_example(self):
        guide = Path("docs/TRANSLATION.md").read_text(encoding="utf-8")
        blocks = re.findall(r"^\*\*([\w./-]+)\*\*\n\n```\w+\n(.*?)```", guide, re.M | re.S)
        files = ("source-map.jsonl", "facts.json", "models/A/main.egl", "progress.json")
        self.assertEqual([name for name, _ in blocks], list(files))
        with TemporaryDirectory() as directory:
            for name, content in blocks:
                path = Path(directory, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            data = read_translation(Path(directory))
            self.assertEqual(validate(*data)["mapped"], 1)
            rule, = data[-1]["A/main"]["rules"]
            for value in (True, False, None):
                self.assertIs(active(rule, {"접수": value}), value)

    def test_cli_success(self):
        proc = subprocess.run([sys.executable, "-m", "tools.source_map", str(ROOT)],
                              check=True, capture_output=True, encoding="utf-8")
        self.assertEqual(json.loads(proc.stdout), self.check_links())

    def test_cli_bad_jsonl(self):
        with TemporaryDirectory() as directory, redirect_stderr(io.StringIO()) as err:
            Path(directory, "source-map.jsonl").write_text("{}\n{", encoding="utf-8")
            self.assertEqual(main([directory]), 2)
            self.assertIn("2행", err.getvalue())


class TranslationMeaning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, _, _, models = read_translation(ROOT)
        cls.a, cls.b = models["A/main"], models["B/main"]

    def expect(self, inputs, *decisions):
        expected = {("건", "담당자", *d.split()) for d in decisions}
        for model in (self.a, self.b):
            self.assertEqual(outputs(model, inputs), expected)

    def test_table_title_inherited(self):
        self.expect(dict(접수=False, 서명=True, 철회=False, 본인확인=False))

    def test_table_signed(self):
        self.expect(dict(접수=True, 서명=True, 철회=False, 본인확인=True), "의무 등록", "재량 검토")

    def test_table_unsigned(self):
        self.expect(dict(접수=True, 서명=False, 본인확인=True), "의무 보완요청", "재량 검토")

    def test_footnote_only_registration(self):
        self.expect(dict(접수=True, 서명=True, 철회=True, 무효=False, 본인확인=True), "재량 검토")
        self.expect(dict(접수=True, 서명=False, 철회=True, 무효=False, 본인확인=True),
                    "의무 보완요청", "재량 검토")

    def test_exception_to_exception(self):
        self.expect(dict(접수=True, 서명=True, 철회=True, 무효=True, 본인확인=True),
                    "의무 등록", "재량 검토")

    def test_unknown_signature(self):
        for model in (self.a, self.b):
            for rule in model["rules"][:2]:
                self.assertIsNone(active(rule, dict(접수=True, 철회=False)))

    def test_date_boundary_and_subject(self):
        self.expect(dict(기준일접수=False))
        self.expect(dict(기준일접수=True), "의무 일자기록", "의무 번호표시")
        for model in (self.a, self.b):
            self.assertIn("2026년 4월 1일 이상", model["facts"]["기준일접수"])

    def test_omitted_subject(self):
        for model in (self.a, self.b):
            rule = next(r for r in model["rules"] if r["action"] == "번호표시")
            self.assertEqual((rule["actor"], rule["source"]), ("담당자", "S09 S10"))

    def test_multiple_citations(self):
        for model in (self.a, self.b):
            self.assertEqual(model["rules"][0]["source"].split(), ["S02", "S03", "S05"])
            self.assertNotIn("S14", " ".join(r["source"] for r in model["rules"]))

    def test_case_law(self):
        for model in (self.a, self.b):
            self.assertFalse(any("지연" in r["action"] or "S07" in r["source"]
                                 for r in model["rules"]))

    def test_training_example(self):
        for model in (self.a, self.b):
            self.assertFalse(any("출력" in r["action"] or "S08" in r["source"]
                                 for r in model["rules"]))

    def test_necessary_direction(self):
        self.expect(dict(승인=True, 본인확인=False), "필요 본인확인")
        self.expect(dict(승인=False, 본인확인=True))

    def test_each(self):
        for a, b in [(True, False), (False, True), (True, True), (False, False)]:
            self.expect(dict(확정=True, 갑유효=a, 을유효=b), "필요 갑유효", "필요 을유효")

    def test_alternative_groupings(self):
        case = dict(접수=True, 본인확인=False, 서명=True, 철회=True, 무효=False)
        self.assertEqual(outputs(self.a, case), {("건", "담당자", "재량", "검토")})
        self.assertEqual(outputs(self.b, case), set())

    def test_parseable_mistranslations(self):
        original = (ROOT / "models/A/main.egl").read_text(encoding="utf-8")
        example = parse(original + "규칙 X 건 담당자 | 접수 | - | 의무 사본출력 | S08\n")
        reverse = parse(original.replace("승인 | - | 필요 본인확인", "본인확인 | - | 허용 승인"))
        either = parse(original.replace("확정 | - | 필요 갑유효", "ANY(갑유효,을유효) | - | 허용 확정"))
        for mutant, case, action in ((example, dict(접수=True), "사본출력"),
                                     (reverse, dict(본인확인=True, 승인=False), "승인"),
                                     (either, dict(갑유효=True, 을유효=False), "확정")):
            with self.subTest(action=action):
                self.assertIn(action, {x[-1] for x in outputs(mutant, case)})
                self.assertNotIn(action, {x[-1] for x in outputs(self.a, case)})
