"""P37 structural evidence on synthetic transcription and independent inventory."""
from copy import deepcopy
import unittest
from pathlib import Path

from tools.source_map import check_layout, read_translation, validate
from tools.source_audit import layout_problems
from tools import logica


class Layout(unittest.TestCase):
    def setUp(self):
        self.units, self.facts, self.progress, self.models = read_translation(Path("tests/fixtures/pilot/conflict"))
        self.rows = self.progress["inventory"]
        self.progress["sourceId"] = "a" * 64
        self.ledger = dict(scope="MATCH", sourceSha256="a" * 64,
                           pages=[dict(original=i, printed=str(i)) for i in [1, 2]])
        for i in range(2):
            self.mark(i, "body")

    def mark(self, i, kind, refs=(), cell=None):
        row, unit = self.rows[i], self.units[i]
        layout = dict(type=kind, refs=list(refs), method=unit["method"], quote=unit["quote"], reviewer="가상 A")
        if cell:
            r, c, h, w = cell
            row["cell"] = dict(table="T", row=r, column=c)
            layout["cell"] = dict(row["cell"], rowSpan=h, colSpan=w)
        row["layout"] = layout
        unit["layout"] = deepcopy(layout)

    def check(self):
        return validate(self.units, self.facts, self.progress, self.models)

    def table(self):
        self.mark(0, "header", cell=(1, 1, 1, 2))
        self.mark(1, "cell", ["S01"], (2, 1, 1, 2))
        self.check()

    def test_swap_and_changed_quote(self):
        self.table()
        self.units[0]["layout"], self.units[1]["layout"] = self.units[1]["layout"], self.units[0]["layout"]
        with self.assertRaisesRegex(ValueError, "대응표"):
            self.check()
        self.table()
        self.units[1]["quote"] = "다른 행"
        with self.assertRaisesRegex(ValueError, "인용"):
            self.check()

    def test_data_row_exchange(self):
        self.table()
        for rows in (self.units, self.rows):
            rows.append(dict(deepcopy(rows[1]), unitId="S03", location="3행"))
        self.progress["units"]["S03"] = "done"
        self.units[2]["quote"] = "다음 조건"
        self.mark(2, "cell", ["S01"], (3, 1, 1, 2))
        self.assertFalse(layout_problems(self.units, self.progress))
        self.units[1]["layout"], self.units[2]["layout"] = self.units[2]["layout"], self.units[1]["layout"]
        self.assertEqual(set(layout_problems(self.units, self.progress)), {"S02", "S03"})

    def test_missing_page(self):
        self.table()
        for unit in self.units:
            unit["ruleIds"] = []
        self.progress["done"][0]["end"] = 2
        result = check_layout(self.units, self.progress, self.ledger)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["uncoveredPages"], [[2, 2]])

    def test_header_coverage(self):
        self.table()
        self.mark(0, "header", cell=(1, 1, 1, 1))
        with self.assertRaisesRegex(ValueError, "머리글"):
            self.check()
        self.mark(1, "cell", [], (2, 1, 1, 1))
        with self.assertRaisesRegex(ValueError, "머리글"):
            self.check()

    def test_merged_overlap(self):
        self.table()
        self.mark(0, "header", cell=(1, 1, 2, 2))
        with self.assertRaisesRegex(ValueError, "병합"):
            self.check()

    def test_note_ownership(self):
        self.mark(1, "note", ["S01"])
        self.rows[1]["parentId"] = "S01"
        self.check()
        self.rows[1]["parentId"] = "S02"
        with self.assertRaisesRegex(ValueError, "귀속"):
            self.check()

    def test_reading_required(self):
        self.table()
        self.progress["units"]["S02"] = "blocked"
        self.rows[1]["holdReason"] = "판독 불가"
        with self.assertRaisesRegex(ValueError, "미판독"):
            self.check()

    def test_cross_page(self):
        self.progress["done"][0]["end"] = 2
        self.mark(1, "continuation", ["S01"])
        with self.assertRaisesRegex(ValueError, "경계 연결"):
            self.check()
        for row in [self.rows[1], self.units[1]]:
            row.update(pages=dict(start=2, end=2), printed="2")
        self.check()
        self.units[1]["quote"] = self.units[0]["quote"]
        self.mark(1, "continuation", ["S01"])
        with self.assertRaisesRegex(ValueError, "경계 중복"):
            self.check()

    def test_arrow_direction(self):
        self.mark(0, "node")
        self.mark(1, "node")
        for rows in (self.units, self.rows):
            rows.append(dict(deepcopy(rows[0]), unitId="S03", location="분기"))
        self.progress["units"]["S03"] = "done"
        self.mark(2, "arrow", ["S01", "S02"])
        self.assertFalse(layout_problems(self.units, self.progress))
        self.units[2]["layout"]["refs"].reverse()
        self.assertIn("S03", layout_problems(self.units, self.progress))

    def test_ledger_and_hold(self):
        self.table()
        for unit in self.units:
            unit["ruleIds"] = []
        def run():
            return check_layout(self.units, self.progress, self.ledger)
        self.assertEqual(run()["status"], "complete")
        self.progress["units"]["S02"] = "blocked"
        self.rows[1]["holdReason"] = "가림"
        self.assertEqual(run()["held"], ["S02"])
        self.ledger["pages"][0]["printed"] = "3"
        with self.assertRaisesRegex(ValueError, "원본 쪽"):
            run()
        self.ledger["scope"] = "UNCONFIRMED"
        with self.assertRaisesRegex(ValueError, "판본"):
            run()

    def test_review_report(self):
        self.table()
        files = logica.snapshot(Path("tests/fixtures/pilot/conflict"))
        files["source-map.jsonl"] = logica.encode(self.units, True)
        files["progress.json"] = logica.encode(self.progress)
        source, models = logica.inputs(files)
        manifest = logica.metadata(files, source, models)
        checked, output = logica.review_files(files, source, models, manifest)
        self.assertEqual(checked["status"], "complete")
        report = output["report.md"].decode()
        self.assertIn("확인자", report)
        self.assertIn("1행 × 2열", report)
