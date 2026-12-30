"""P09 coverage is relative to the pre-translation inventory."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools.source_map import read_translation, validate_schema
from tools.source_audit import audit


class SourceAudit(unittest.TestCase):
    def setUp(self):
        self.units, _, self.progress, self.models = read_translation(Path("examples/translation"))
        self.rows = self.progress["inventory"]

    def result(self):
        return audit(self.units, self.progress, self.models)

    def test_hold_is_not_exclusion(self):
        result = self.result()
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["formalizedRate"], 9/14)
        self.assertEqual(result["excludedRate"], 4/14)
        self.assertEqual(set(result["held"]), {"S14"})
        self.assertEqual(result["rules"]["A1"]["unitIds"], ["S02", "S03", "S05"])
        self.assertEqual(self.rows[4]["parentId"], "S03")

    def test_lost_table_and_footnote(self):
        del self.units[2:5]
        result = self.result()
        self.assertEqual(result["missing"], ["S03", "S04", "S05"])
        self.assertEqual(result["orphanRules"], ["A1", "A2", "B1", "B2"])

    def test_duplicate_ids_and_positions(self):
        self.units.append(self.units[0])
        self.rows.append(self.rows[0])
        self.rows[3]["cell"] = self.rows[2]["cell"]
        self.assertEqual(self.result()["duplicates"],
                         dict(sourceMap=["S01"], inventory=["S01"], position=["S03", "S04"]))

    def test_bad_location_affects_children(self):
        self.units[2]["printed"] = "다른 쪽"
        self.units[2]["pages"] = dict(start=2, end=2)
        result = self.result()
        self.assertIn("printed 불일치", result["problems"]["S03"])
        self.assertIn("pages 불일치", result["problems"]["S03"])
        self.assertNotIn("S05", result["formalized"])

    def test_missing_cell_and_parent_cycle(self):
        del self.rows[2]["cell"]
        self.rows[2]["parentId"] = "S05"
        result = self.result()
        self.assertIn("표 좌표 없음", result["problems"]["S03"])
        self.assertIn("귀속 순환", result["problems"]["S05"])

    def test_invalid_coordinates(self):
        for value in (0, False, "1"):
            self.rows[2]["cell"]["column"] = value
            with self.assertRaises(ValueError):
                validate_schema([self.progress], "progress")

    def test_uncovered_page_range(self):
        self.progress["done"] = [{"start": 2, "end": 10**9}]
        self.assertEqual(self.result()["uncoveredPages"], [[2, 10**9]])

    def test_orphan_and_unexpected(self):
        self.models["A/main"]["rules"][0]["source"] = "S99"
        self.rows.pop()
        result = self.result()
        self.assertIn("A1", result["orphanRules"])
        self.assertEqual(result["unexpected"], ["S14"])

    def test_unexplained_block(self):
        del self.rows[-1]["holdReason"]
        self.assertIn("S14", self.result()["problems"])

    def test_legacy_inventory_unavailable(self):
        del self.progress["inventory"]
        self.assertEqual(self.result()["status"], "NOT_RUN")


class BundleAudit(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=".")
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve().relative_to(Path.cwd())
        self.src, self.out = root / "input", root / "output"
        shutil.copytree("tests/fixtures/review/basic", self.src)
        units, _, self.progress, _ = read_translation(self.src)
        self.rows = [{k: deepcopy(u[k]) for k in ("unitId", "pages", "printed", "kind", "location")}
                     for u in units]
        self.progress["inventory"] = self.rows

    def command(self, code, *args):
        p = subprocess.run([sys.executable, "-S", *args], capture_output=True, encoding="utf8")
        self.assertEqual(p.returncode, code, p.stderr + p.stdout)
        return json.loads(p.stdout)

    def check(self, code):
        (self.src / "progress.json").write_text(json.dumps(self.progress), encoding="utf8")
        result = self.command(code, "tools/source_map.py", self.src, "--audit")
        for args in [("review", "--input", self.src, "--out", self.out),
                     ("validate", "--bundle", self.out), ("replay", "--bundle", self.out)]:
            self.assertEqual(self.command(code, "tools/logica.py", *args)["status"], result["status"])
        return result, (self.out / "report.md").read_text(encoding="utf8")

    def test_all_excluded_is_not_complete(self):
        units, _, _, _ = read_translation(self.src)
        for unit in units:
            unit.update(ruleIds=[], interpretationIds=[], excludedReason="교육용 예시")
        self.progress["inventory"] = self.rows
        result = audit(units, self.progress, {})
        self.assertEqual((result["status"], result["excludedRate"]), ("partial", 1))

    def test_cli_lists_broken_links(self):
        (self.src / "progress.json").write_text(json.dumps(self.progress))
        path = self.src / "source-map.jsonl"
        first = path.read_bytes().splitlines()[0]
        path.write_bytes(first + b"\n" + first + b"\n")
        result = self.command(3, "tools/source_map.py", self.src, "--audit")
        self.assertEqual(result["duplicates"]["sourceMap"], ["S01"])
        self.assertEqual(result["missing"], ["S02"])
        self.assertEqual(result["orphanRules"], ["B2", "R2"])
        self.assertIn("중복", result["linkError"])

    def test_complete(self):
        self.rows[1].update(kind="단서", parentId="S01")
        path = self.src / "source-map.jsonl"
        units = list(map(json.loads, path.read_bytes().splitlines()))
        units[1]["kind"] = "단서"
        path.write_text("".join(json.dumps(u) + "\n" for u in units), encoding="utf8")
        result, report = self.check(0)
        self.assertEqual(result["formalizedRate"], 1)
        self.assertEqual(len(result["rules"]), 4)
        self.assertIn("형식화 100.0%", report)
        self.assertIn("귀속 S01", report)

    def test_missing_table_even_when_progress_says_done(self):
        self.rows.append(dict(self.rows[0], unitId="S03", kind="표셀", location="3행",
                              cell=dict(table="표 1", row=1, column=2)))
        result, report = self.check(3)
        self.assertEqual(result["missing"], ["S03"])
        self.assertIn("누락", report)
        self.assertIn("1행 2열", report)
        self.assertIn("S03", report)
        self.assertIn("형식화 66.7%", report)
        manifest = self.out / "manifest.json"
        data = json.loads(manifest.read_bytes())
        data["status"] = "complete"
        manifest.write_text(json.dumps(data), encoding="utf8")
        p = subprocess.run([sys.executable, "-S", "tools/logica.py", "validate", "--bundle", self.out],
                           capture_output=True, encoding="utf8")
        self.assertEqual(p.returncode, 2)
        self.assertIn("처리 상태 불일치", p.stderr)

    def test_held_even_when_progress_says_done(self):
        self.rows[1]["holdReason"] = "판독 불가"
        result, report = self.check(3)
        self.assertEqual(result["formalizedRate"], 0.5)
        self.assertIn("판독 불가", report)
