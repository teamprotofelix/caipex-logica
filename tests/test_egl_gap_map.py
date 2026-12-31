"""P15 coverage, provenance, privacy and executable controls."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import unittest

from tools import egl_gap_map as gap

SAMPLES = Path("tests/fixtures/egl-baseline/samples.json")
GAPS = Path("tests/fixtures/egl-gap-map/gaps.json")


class GapMap(unittest.TestCase):
    def setUp(self):
        self.samples = json.loads(SAMPLES.read_bytes())
        self.gaps = json.loads(GAPS.read_bytes())
        self.rows = self.gaps["units"]
        temp = TemporaryDirectory(dir=".")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve().relative_to(Path.cwd())

    def test_primary_and_unit_denominators(self):
        report = gap.run(SAMPLES, GAPS, self.root / "out")
        self.assertEqual(report["sampleCounts"], {"해석 경합": 1, "직접 표현": 1, "수동 전개": 1,
                                                  "미지원": 1, "판독 보류": 5})
        self.assertEqual(sum(report["unitCounts"].values()), 11)
        self.assertEqual(report["unnumbered"], 5)
        self.assertEqual(len({s["id"] for s in report["samples"]}), 9)
        self.assertEqual(sum(s["execution"] == "NOT_RUN" for s in report["samples"]), 4)
        self.assertEqual(report["samples"][3]["unit"], "S09")
        self.assertEqual(report, json.loads((self.root / "out/gap-map.json").read_bytes()))
        with self.assertRaises(ValueError):
            gap.run(SAMPLES, GAPS, self.root / "out")

    def test_missing_duplicate_extra(self):
        for rows in (self.rows[1:], self.rows + self.rows[:1], self.rows + [dict(self.rows[0], unit="S99")],
                     [dict(self.rows[0], sample="B02")] + self.rows[1:]):
            with self.assertRaises(ValueError):
                gap.classify(self.samples, dict(self.gaps, units=rows))

    def test_duplicate_sample(self):
        self.samples["samples"].append(self.samples["samples"][0])
        with self.assertRaises(ValueError):
            gap.classify(self.samples, self.gaps)

    def test_invalid_reason_or_empty_note(self):
        for changes in (dict(note="  "), dict(reason="OTHER"), dict(command="echo bad"), dict(reason="MISSING")):
            rows = [dict(self.rows[0], **changes)] + self.rows[1:]
            with self.assertRaises(ValueError):
                gap.classify(self.samples, dict(self.gaps, units=rows))

    def test_missing_pdf_cannot_be_supported(self):
        self.rows[-1]["reason"] = "RULE"
        with self.assertRaises(ValueError):
            gap.classify(self.samples, self.gaps)

    def test_controls(self):
        expanded, error, language = gap.controls()
        self.assertEqual(expanded["different"], [])
        self.assertEqual(error["different"], [1, 2])
        self.assertTrue(language["rejected"])

    def test_translation_is_not_language_gap(self):
        self.rows[2]["reason"] = "TRANSLATION"
        result = gap.classify(self.samples, self.gaps)["units"][2]
        self.assertEqual((result["category"], result["action"]), ("직접 표현", "번역 수정"))

    def test_input_drift_and_links(self):
        changed = self.root / "samples.json"
        changed.write_bytes(SAMPLES.read_bytes().replace(b"S09", b"S99"))
        with self.assertRaises(ValueError):
            gap.run(changed, GAPS, self.root / "out")
        link = self.root / "link"
        link.symlink_to(GAPS.resolve())
        with self.assertRaises(ValueError):
            gap.run(SAMPLES, link, self.root / "out")

    def test_cli_status_and_privacy(self):
        source, notes = self.root / "samples.json", self.root / "notes.json"
        self.samples["samples"] = self.samples["samples"][1:2]
        source.write_text(json.dumps(self.samples))
        row = dict(self.rows[2], note="비공개 검토 문구")
        spec = dict(samplesSha256=hashlib.sha256(source.read_bytes()).hexdigest(), units=[row])
        for status, reason in [(0, "RULE"), (3, "TRANSLATION"), (2, "INVALID")]:
            row["reason"] = reason
            notes.write_text(json.dumps(spec))
            out = self.root / str(status)
            with redirect_stdout(StringIO()) as stdout, redirect_stderr(StringIO()) as stderr:
                rc = gap.main(["--samples", str(source), "--gaps", str(notes), "--out", str(out)])
            self.assertEqual(rc, status)
            values = stdout.getvalue() + stderr.getvalue()
            if status == 2:
                self.assertFalse(out.exists())
            else:
                values += "".join(p.read_text(encoding="utf8") for p in out.iterdir())
            self.assertNotIn(row["note"], values)
            self.assertNotIn(str(self.root), values)
