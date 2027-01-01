"""P35 synthetic excerpt, independent controls and archive checks."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import pilot
from tools.validate_bundle import encode


def read(path):
    return json.loads(path.read_bytes())


class Pilot(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=".")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve().relative_to(Path.cwd().resolve())
        self.root = shutil.copytree(Path("tests/fixtures/pilot/conflict"), self.base / "input")
        self.out = self.base / "first"
        self.bundle = self.out / "bundle"
        self.egl = self.root / "models/A/main.egl"

    def test_conflict_and_replay(self):
        self.assertEqual(pilot.run(self.root, self.out), 0)
        record = read(self.out / "pilot.json")
        self.assertEqual(record["findings"], ["LOG-001"])
        self.assertEqual(record["expectedCases"], {"Q1": 1})
        self.assertTrue(all(s["exitCode"] == 0 for s in record["stages"].values()))
        with ZipFile(record["zip"]) as z:
            self.assertEqual(json.loads(z.read("witnesses.jsonl"))["active"], ["R1", "R2"])
            self.assertEqual(z.read("models/A/main.egl"), self.egl.read_bytes())
        self.assertEqual(pilot.run(self.root, self.base / "again", self.bundle), 0)
        with self.assertRaises(FileExistsError):
            pilot.run(self.root, self.out)
        self.assertEqual(read(self.out / "pilot.json"), record)

    def test_controls(self):
        initial = self.egl.read_text()
        checks = self.root / "checks.json"
        for name, before, after, target, mode in [
                ("exception", "| 접수 | -", "| 접수 | 철회", None, "금지"),
                ("actor", "R2 사건 담당자", "R2 사건 관리자", "사건/관리자/기록", "금지"),
                ("time", "R2 사건 담당자", "R2 다음날 담당자", "다음날/담당자/기록", "금지")]:
            with self.subTest(name=name):
                self.egl.write_text(initial.replace(before, after))
                q = read(Path("tests/fixtures/pilot/conflict/checks.json"))[0]
                if target:
                    q["observe"].append(target)
                expected = (["사건/담당자/기록/의무"] if target else []) + [
                    (target or "사건/담당자/기록") + "/" + mode]
                q["expectedCases"].append(dict(input=dict(접수=True, 철회=True), outputs=expected))
                checks.write_bytes(encode([q]))
                out = self.base / name
                self.assertEqual(pilot.run(self.root, out), 0)
                self.assertEqual(read(out / "pilot.json")["findings"], [])

    def test_hold(self):
        path = self.root / "progress.json"
        progress = read(path)
        progress["inventory"][1]["holdReason"] = "인용 표 판독 불가"
        progress["units"]["S02"] = "blocked"
        progress.update(unresolved=["별표 3"], next="S02 별표 3 재판독")
        path.write_bytes(encode(progress))
        self.assertEqual(pilot.run(self.root, self.out), 3)
        record = read(self.out / "pilot.json")
        self.assertEqual(record["held"], {"S02": "인용 표 판독 불가"})
        self.assertEqual(record["next"], progress["next"])
        self.assertFalse(record["stages"]["pack"]["ran"])
        self.assertFalse((self.out / "review.zip").exists())

    def test_missing_inventory(self):
        self.assertEqual(pilot.run(Path("tests/fixtures/review/basic"), self.out), 3)
        self.assertEqual(read(self.out / "pilot.json")["inventory"], "NOT_RUN")

    def test_rehashed_evidence(self):
        self.assertEqual(pilot.run(self.root, self.out), 0)
        path = self.bundle / "evidence.json"
        evidence = read(path)
        evidence["rows"][0]["original"]["철회"] = False
        path.write_bytes(encode(evidence))
        manifest = read(self.bundle / "manifest.json")
        manifest["files"][path.name] = sha256(path.read_bytes()).hexdigest()
        (self.bundle / "manifest.json").write_bytes(encode(manifest))
        self.check_rejected()

    def test_valid_bundle_wrong_trusted_input(self):
        self.assertEqual(pilot.run(self.root, self.out), 0)
        self.egl.write_text(self.egl.read_text().replace("| 접수 | -", "| 접수 | 철회"))
        self.check_rejected()

    def check_rejected(self):
        out = self.base / "recheck"
        self.assertEqual(pilot.run(self.root, out, self.bundle), 2)
        self.assertEqual(read(out / "pilot.json")["stages"]["validate"]["exitCode"], 2)
        self.assertFalse(list(out.glob("*.zip")))

    def test_pdf_and_invalid_model(self):
        pdf = self.base / "dummy.pdf"
        pdf.touch()
        self.assertEqual(pilot.run(pdf, self.out), 2)
        self.assertIn("판독", read(self.out / "pilot.json")["stages"]["source"]["reason"])
        self.egl.write_text("")
        out = self.base / "invalid"
        self.assertEqual(pilot.run(self.root, out), 2)
        self.assertFalse(list(out.glob("*.zip")))
