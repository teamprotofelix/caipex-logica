"""P05 CLI integration, validation, replay and file boundary tests."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools.logica import main
from tools.validate_bundle import hashes, snapshot

FIXTURE = Path("tests/fixtures/review/basic")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")


class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(dir=".")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve().relative_to(Path.cwd())
        self.src = self.root / "input"
        self.out = self.root / "out"
        self.zip = self.root / "result.zip"
        shutil.copytree(FIXTURE, self.src)

    def command(self, expected, *args):
        with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            code = main(list(map(str, args)))
        self.assertEqual(code, expected, err.getvalue() + out.getvalue())
        return json.loads((err if code in (1, 2) else out).getvalue())

    def review(self, code=0):
        return self.command(code, "review", "--input", self.src, "--out", self.out)

    def bundle(self, op, code=0):
        return self.command(code, op, "--bundle", self.out, *(("--out", self.zip) if op == "pack" else ()))

    def question(self, **options):
        path = self.src / "checks.json"
        q = load(path)[0]
        save(path, [q | options])

    def rehash(self):
        path = self.out / "manifest.json"
        manifest = load(path)
        manifest["files"] = hashes(snapshot(self.out, bundle=True))
        save(path, manifest)

    def test_cli_chain(self):
        for command, args in [("review", ["--input", self.src, "--out", self.out]),
                              ("validate", ["--bundle", self.out]),
                              ("replay", ["--bundle", self.out]),
                              ("pack", ["--bundle", self.out, "--out", self.zip])]:
            proc = subprocess.run([sys.executable, "tools/logica.py", command, *args],
                                  capture_output=True, encoding="utf-8")
            self.assertEqual(proc.returncode, 0, proc.stderr)
        findings = load(self.out / "diagnostics.json")
        self.assertEqual([d["code"] for d in findings], ["LOG-001"])
        self.assertEqual([r["findingCount"] for r in load(self.out / "run.json")["checks"]], [1, 0, 0])
        report = (self.out / "report.md").read_text(encoding="utf-8")
        for fragment in ("S01 PDF", "규칙 R1", "W1", "진단 0건", "수정 가설", "O3"):
            self.assertIn(fragment, report)
        with ZipFile(self.zip) as archive:
            expected = snapshot(self.out, bundle=True)
            self.assertEqual(set(archive.namelist()), expected.keys())
            for name in archive.namelist():
                self.assertEqual(archive.read(name), expected[name])

    def front(self):
        return (self.out / "report.md").read_text(encoding="utf8").split("## 원문 대응")[0]

    def test_summary_uses_finding_input_not_first_difference(self):
        file = self.src / "models/B/main.egl"
        file.write_text(file.read_text().replace("접수 | 철회", "철회 | 접수"))
        self.review()
        w, delta = map(json.loads, (self.out / "witnesses.jsonl").read_text().splitlines())
        self.assertNotEqual(w["input"], delta["input"])
        front = self.front()
        for label in ("D1 · LOG-001", "S02 PDF", "접수 후 철회된 사건", "W1", "UNCONFIRMED",
                      '같은 사건의 비교 후 `B/main` · `{"사건/담당자/기록/금지": ["B2"]}`',
                      "python3 tools/logica.py replay --bundle private/result"):
            self.assertIn(label, front)
        self.bundle("replay")

    def test_zero_with_alternative_reading(self):
        self.src = FIXTURE.parent / "alert"
        self.review()
        self.assertEqual(load(self.out / "diagnostics.json"), [])
        front = self.front()
        for label in ("진단 0건", "S07 PDF 7", "허용", "의무", "긴급", "결함으로 집계하지 않는다"):
            self.assertIn(label, front)
        self.bundle("replay")

    def test_no_case_for_unreachable(self):
        file = self.src / "models/A/main.egl"
        file.write_text(file.read_text().replace("접수 | -", "ALL(접수,NOT(접수)) | -"))
        self.review()
        self.assertIn("도달 불가", self.front())
        self.assertNotIn("가상 사건 W", self.front())

    def test_partial_without_comparison(self):
        self.question()
        self.review(3)
        self.assertIn("**partial**", self.front())
        self.assertIn("비교 후 판단 미확인", self.front())

    def test_altered_summary_cannot_replay(self):
        self.review()
        file = self.out / "report.md"
        file.write_text(file.read_text().replace("UNCONFIRMED", "CONFIRMED"))
        self.rehash()
        self.assertIn("report.md", self.bundle("replay", 2)["reason"])

    def test_legacy_report_replay(self):
        with patch("tools.logica.VERSION", "LOGICA 0.2 P05"):
            self.review()
        manifest = load(self.out / "manifest.json")
        self.assertEqual(manifest["files"]["report.md"],
                         "44d6998a51eb848ee1964ef89f815495842ea834c85615e701b16ee6242864d1")
        self.bundle("replay")

    def test_normal_zero(self):
        file = self.src / "models/A/main.egl"
        file.write_text(file.read_text().replace("접수 | -", "접수 | 철회"))
        self.review()
        self.assertEqual(load(self.out / "diagnostics.json"), [])
        self.assertEqual((self.out / "witnesses.jsonl").read_bytes(), b"")
        self.bundle("replay")

    def test_gap(self):
        self.question(requiredWhen="NOT(접수)", allowedModes=["의무"])
        self.review(3)  # B is deliberately left untested.
        self.assertIn("COM-001", [d["code"] for d in load(self.out / "diagnostics.json")])
        self.bundle("validate", 3)

    def test_translation_error(self):
        self.question(expectedCases=[{"input": {"접수": True, "철회": False}, "outputs": []}])
        self.review(3)
        result = load(self.out / "diagnostics.json")
        self.assertIn(("TRN-006", "translation"), [(d["code"], d["layer"]) for d in result])
        self.bundle("replay", 3)

    def test_unsupported_size(self):
        path = self.src / "models/A/main.egl"
        facts = load(self.src / "facts.json")
        units = [json.loads(row) for row in (self.src / "source-map.jsonl").read_text().splitlines()]
        with path.open("a", encoding="utf-8") as stream:
            for i in range(13):
                stream.write(f"사실 X{i} 가상\n")
                facts.append(dict(facts[0], factId=f"Y{i}", name=f"X{i}", definition="가상", unitIds=["S01"]))
                units[0]["factIds"].append(f"Y{i}")
        save(self.src / "facts.json", facts)
        (self.src / "source-map.jsonl").write_text("".join(json.dumps(u)+"\n" for u in units))
        self.review(3)
        run = load(self.out / "run.json")["checks"][0]
        self.assertEqual((run["status"], run["attempted"], run["findingCount"]), ("UNKNOWN", 0, None))
        self.assertIn("14개", run["stopReason"])
        self.bundle("pack", 3)

    def test_unknown_not_zero(self):
        self.question(requiredWhen="ALL(접수,NOT(접수))", allowedModes=["의무"])
        self.review(3)
        run, = load(self.out / "run.json")["checks"]
        self.assertEqual(run["status"], "UNKNOWN")
        self.assertIsNone(run["findingCount"])
        self.assertIn("진단 건수 미확인", self.front())
        self.assertNotIn("진단 0건", self.front())
        self.assertIn("비어", run["stopReason"])
        self.bundle("replay", 3)

    def test_missing_and_malformed(self):
        file = self.src / "facts.json"
        file.write_text("{")
        self.assertIn("facts.json", self.review(2)["reason"])
        file.unlink()
        self.assertIn("누락", self.review(2)["reason"])
        self.assertFalse(self.out.exists())

    def test_missing_model_and_bad_anchor(self):
        path = self.src / "models/A/main.egl"
        path.write_text(path.read_text().replace("S01", "S88"))
        self.assertIn("출처", self.review(2)["reason"])
        path.unlink()
        self.review(2)

    def test_untrusted_paths(self):
        for path in ("../foreign", "/tmp/foreign", "C:\\foreign", "safe/../../escape"):
            self.command(2, "review", "--input", self.src, "--out", path)
            self.command(2, "validate", "--bundle", path)
        self.question(model="../foreign")
        self.review(2)

    def test_links_and_execution(self):
        link = self.src / "models/B/other.egl"
        link.symlink_to((self.src / "models/A/main.egl").resolve())
        self.review(2)
        link.unlink()
        fake = self.src / "command.py"
        fake.write_text("raise AssertionError()")
        self.review(2)
        fake.unlink()
        self.out.symlink_to(self.src.resolve(), target_is_directory=True)
        self.review(2)

    def test_manifest_zip_escape(self):
        self.review()
        path = self.out / "manifest.json"
        manifest = load(path)
        for key in ("../escape", "/etc/hosts", "ir/..\\escape", "C:/escape"):
            save(path, dict(manifest, files={**manifest["files"], key: "a"*64}))
            self.bundle("pack", 2)
            self.assertFalse(self.zip.exists())

    def test_refuse_overwrite_and_archive_inside_bundle(self):
        self.review()
        self.review(2)
        self.zip = self.out / "archive.zip"
        self.bundle("pack", 2)
        self.zip = self.root / "old.zip"
        self.zip.write_bytes(b"old")
        self.bundle("pack", 2)
        self.assertEqual(self.zip.read_bytes(), b"old")

    def test_ir_tampering(self):
        self.review()
        path = self.out / "ir/A/main.json"
        ir = load(path)
        ir["rules"][0]["mode"] = "재량"
        save(path, ir)
        self.bundle("validate", 2)
        self.rehash()
        self.assertIn("IR", self.bundle("validate", 2)["reason"])

    def test_witness_tampering_even_with_new_hash(self):
        self.review()
        path = self.out / "witnesses.jsonl"
        path.write_text(path.read_text().replace('"철회": true', '"철회": false'))
        self.rehash()
        self.bundle("replay", 2)
        self.bundle("pack", 2)

    def test_mislabeled_progress(self):
        path = self.src / "source.json"
        save(path, {"pageCount": 2, "requested": {"start": 1, "end": 2}})
        self.review(2)

    def test_activation_digest_replayed_without_findings(self):
        file = self.src / "models/A/main.egl"
        file.write_text(file.read_text().replace("접수 | -", "접수 | 철회"))
        self.review()
        path = self.out / "run.json"
        run = load(path)
        run["checks"][0]["activationSha256"] = "0" * 64
        save(path, run)
        self.rehash()
        self.assertIn("run.json", self.bundle("replay", 2)["reason"])

    def test_excluded_questions(self):
        save(self.src / "checks.json", [])
        self.review(3)
        self.assertIn("질문 없음", (self.out / "report.md").read_text())
        path = self.out / "manifest.json"
        save(path, dict(load(path), status="complete"))
        self.bundle("validate", 2)

    def test_invalid_metadata(self):
        save(self.src / "source.json", {"requested": "잘못된 쪽 범위"})
        self.review(2)

    def test_existing_contract(self):
        self.command(0, "validate", "--bundle", "tests/fixtures/contract/LOGICA_SYNTHETIC_CONFLICT_all")

    def test_internal_error(self):
        with patch("tools.logica.analyze", side_effect=RuntimeError("test")):
            self.assertEqual(self.review(1)["status"], "INTERNAL_ERROR")
