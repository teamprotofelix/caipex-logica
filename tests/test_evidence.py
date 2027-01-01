"""Replays use source inputs, including when a modified artifact is re-hashed."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import evidence, logica, model_bundle
from tools.compiler.migration import canonical, digest
from tools.compiler.procedure import execute
from tools.compiler.semantic import compile_source
from tools.validate_bundle import hashes, pack, snapshot

BASIC = Path("tests/fixtures/review/basic")
EX = Path("examples/compiler")


class Evidence(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(dir=".")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve().relative_to(Path.cwd())
        self.bundle = self.root/"result"

    def archive(self):
        manifest, data = logica.verify(self.bundle, True)
        path = self.root/"report.zip"
        pack(data, path)
        with ZipFile(path) as archive:
            archive.extractall(self.root/"new")
        self.assertEqual(logica.verify(self.root/"new", True), (manifest, data))
        return data

    def test_folder_compare(self):
        logica.review(BASIC, self.bundle, with_evidence=True)
        data = self.archive()
        rows = json.loads(data["evidence.json"])["rows"]
        self.assertEqual([r["method"] for r in rows], ["SUBSET_MINIMAL"]*2)
        self.assertEqual(rows[1]["afterModel"], "B/main")
        self.assertIn("S01 PDF", data["report.md"].decode())
        self.assertEqual(rows[0]["unitIds"], ["S01","S02"])

    def test_allowed_completions(self):
        source, models = logica.inputs(snapshot(BASIC))
        for model in models.values():
            model["facts"]["기타"] = "무관 조건"
            model["constraints"] = ["접수"]
        result, details, _ = logica.analyze(source, models, "test")
        rows = evidence.folder(source, models, result, details)["rows"]
        for row in rows:
            self.assertEqual(row["reduced"], {"철회": True})
            self.assertEqual(row["replayed"], 2)
            self.assertEqual(row["removed"], ["기타", "접수"])

    def test_migrated(self):
        root = self.root/"mapped"
        logica.migrate(BASIC, root)
        logica.review(root, self.bundle, with_evidence=True)
        self.assertIn("evidence.json", self.archive())

    def test_old_format(self):
        logica.review(BASIC, self.bundle)
        self.assertNotIn("evidence.json", self.archive())
        manifest, data = model_bundle.generate((EX/"modalities.egl").read_bytes())
        self.assertNotIn("evidenceVersion", manifest)
        self.assertNotIn("evidence.json", data)

    def test_temporal(self):
        logica.review(EX/"temporal.egl", self.bundle, EX/"temporal.case.json", True)
        data = self.archive()
        ir = compile_source(data["model.egl"].decode())
        proof = json.loads(data["evidence.json"])
        self.assertEqual(proof["unchecked"], ["DEPTH_LIMIT"])
        self.assertEqual(len(proof["rows"]), 5)
        for row in proof["rows"]:
            self.assertEqual(row["method"], "REDUCED")
            replay = execute(ir, row["reduced"])
            self.assertEqual(row["afterPath"][-1], replay["current"])
            self.assertEqual(replay["consumed"], len(row["reduced"]["events"]))
            self.assertTrue(row["sources"])
            if row["claim"].startswith("LATE"):
                self.assertEqual(row["removed"], ["이송", "재검토"])
            if row["claim"].startswith("MISSING"):
                self.assertTrue(row["reduced"]["facts"]["우회"])
                self.assertEqual(len(row["removed"]), 4)

    def test_path_deletion(self):
        ir = compile_source((EX/"temporal.egl").read_text())
        trace = dict(facts=json.loads((EX/"temporal.case.json").read_bytes())["facts"],
                     events=["통지","반려","통지","반려"])
        run = execute(ir, trace)
        witness = dict(input=trace, steps=run["steps"], states=["접수"]+[s["end"] for s in run["steps"]])
        row = evidence.temporal(ir, dict(kind="CYCLE", key="접수"), witness)
        self.assertEqual(row["reduced"]["events"], ["통지","반려"])
        self.assertEqual(row["afterPath"], ["접수","통지완료","접수"])
        self.assertEqual(len(trace["events"]), 4)

    def test_condition_and_constraint(self):
        src = """EGL 0.2 가상
# 구간 B001
사실 접수 접수됨
사실 대상 대상임
사실 기타 다른 조건
제약 대상
규칙 R1 사건 갑 | 접수 | - | 의무 통지 | S1
# 구간 B112
규칙 R2 사건 갑 | 접수 | - | 금지 통지 | S2
"""
        _, data = model_bundle.generate(src.encode(), with_evidence=True)
        row = json.loads(data["evidence.json"])["rows"][0]
        self.assertEqual(row["removed"], ["기타"])
        self.assertTrue(row["reduced"]["대상"])
        self.assertEqual({r["section"] for r in row["sources"]}, {"B001","B112"})
        self.assertIn("배경 제약", data["report.md"].decode())

    def test_tampering_after_rehash(self):
        for src, case in ((BASIC, None), (EX/"temporal.egl", EX/"temporal.case.json")):
            root = self.root/src.stem
            logica.review(src, root, case, True)
            _, files = logica.verify(root, True)
            old = json.loads(files["manifest.json"])
            proof = json.loads(files["evidence.json"])
            proof["rows"][0]["rules"][0]["source"] = "S999"
            files["evidence.json"] = json.dumps(proof).encode()
            old["files"] = hashes(files)
            if case:
                old["runId"] = digest(canonical(old["files"]))
            (root/"manifest.json").write_text(json.dumps(old))
            (root/"evidence.json").write_bytes(files["evidence.json"])
            for replay in (False, True):
                with self.assertRaisesRegex(ValueError, "재생 불일치"):
                    logica.verify(root, replay)

    def test_budget(self):
        row = evidence.shrink({str(i): True for i in range(140)}, lambda case: True)
        self.assertEqual(row["untried"], 12)
        self.assertEqual(row["method"], "REDUCED")
        with self.assertRaises(ValueError):
            evidence.shrink({"A": True}, lambda case: False)
