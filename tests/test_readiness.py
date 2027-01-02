"""Candidate review uses synthetic receipts and never publishes a release."""
import json
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
import unittest

from tools import build


class Readiness(unittest.TestCase):
    commit = "b" * 64

    @classmethod
    def setUpClass(cls):
        cls.files = build.build_files(build.ROOT, cls.commit)
        cls.pin = build.sha(cls.files["release.json"])

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.site = self.root / "site"
        self.site.mkdir()
        for name, raw in self.files.items():
            (self.site / name).write_bytes(raw)
        self.log = f"A10 socket denied (EPERM)\nLOGICA 0.2 {self.commit} offline OK\n"

    def review(self):
        return build.readiness(self.root, self.commit, self.pin)

    def ci(self, commit, deploy="success"):
        jobs = [dict(name=k, conclusion=deploy if k == "deploy" else "success")
                for k in ("verify", "solver", "deploy")]
        (self.root / "ci.json").write_bytes(build.encode(dict(
            jobs=jobs, databaseId=1, headSha=commit, headBranch="main", event="push", conclusion="success")))

    def field(self, status="PARTIAL"):
        raw = build.encode(dict(summary=dict(status=status, failed=[], pilotFailed=[]), private="비공개"))
        (self.root / "field").mkdir()
        (self.root / "field/measurement.json").write_bytes(raw)
        (self.root / "field.json").write_bytes(build.encode(dict(
            commit=self.commit, kitSha256=build.sha(self.files["LOGICA-kit.zip"]), measurementSha256=build.sha(raw))))

    def test_absent_evidence(self):
        report = self.review()
        self.assertEqual(report["decision"], "BLOCKED")
        self.assertIsNone(report["independentTotals"])
        self.assertIn("recovery", report["blockers"])
        self.assertIn("A10", report["blockers"])

    def test_pinned_release(self):
        with self.assertRaises(ValueError):
            build.readiness(self.root, self.commit, "0"*64)
        with self.assertRaises(ValueError):
            build.readiness(self.root, "a"*40, self.pin)
        (self.site / "LOGICA.txt").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.review()

    def test_cross_revision_and_skipped_deploy(self):
        self.ci("c"*64)
        with self.assertRaises(ValueError):
            self.review()
        self.ci(self.commit, "skipped")
        self.assertEqual(self.review()["gates"]["ci"], "FAILED")

    def test_partial_does_not_promote(self):
        self.ci(self.commit)
        self.field()
        (self.root / "evidence").mkdir()
        (self.root / "evidence/A10.log").write_text(self.log)
        copytree(self.site, self.root / "restored")
        (self.root / "restore.log").write_text(self.log)
        report = self.review()
        self.assertEqual(report["gates"]["recovery"], "LOCAL_PASS")
        self.assertEqual(report["gates"]["A10"], "PASS")
        self.assertEqual(report["independentTotals"]["NOT_RUN"], 39)
        self.assertEqual(report["gates"]["field"], "PARTIAL")
        self.assertFalse(report["stable"])
        self.assertEqual(report["decision"], "BLOCKED")
        self.assertNotIn("비공개", json.dumps(report, ensure_ascii=False))
        (self.root / "restore.log").write_text(self.log.replace(self.commit, "c"*64))
        self.assertIn("recovery", self.review()["blockers"])

    def test_modified_measurement(self):
        self.field()
        (self.root / "field/measurement.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "실측"):
            self.review()

    def test_unsupported_full_claim(self):
        self.field("COMPLETE")
        with self.assertRaisesRegex(ValueError, "전권"):
            self.review()

    def test_restore_must_match(self):
        copytree(self.site, self.root / "restored")
        (self.root / "restored/LOGICA-kit.zip").write_bytes(b"changed")
        (self.root / "restore.log").write_text(self.log)
        with self.assertRaises(ValueError):
            self.review()
