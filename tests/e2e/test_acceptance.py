"""Black-box acceptance on synthetic inputs. Never submits documents to ChatGPT."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


BASE = """EGL 0.1 가상
사실 D 대상 사건
사실 A 조건 충족
규칙 R 건 담당자 | ALL(D,A) | - | 의무 기록 | S01
"""
FIX = Path("tests/fixtures")


class Acceptance(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(dir=".")
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name).resolve().relative_to(Path.cwd())

    def run_cli(self, *args, code=0):
        proc = subprocess.run([sys.executable, *args], capture_output=True, encoding="utf8")
        self.assertEqual(proc.returncode, code, proc.stderr)
        return proc.stdout

    def egl(self, source, *args):
        path = self.tmp / "sample.egl"
        path.write_text(source, encoding="utf8")
        return json.loads(self.run_cli("tools/egl.py", path, *args))

    def test_A04_compare(self):
        original = "examples/notice.egl"
        ir = self.run_cli("tools/egl.py", original, "--ir")
        self.assertEqual(json.loads(ir), json.loads(Path("examples/notice.ir.json").read_bytes()))
        r = json.loads(self.run_cli("tools/egl.py", original, "--compare", "examples/notice-mutant.egl"))
        self.assertEqual((r["status"], r["cases"]), ("ENUMERATED", 512))
        for kind in ("effect", "basisOnly"):
            w = r["firstWitness"][kind]
            self.assertNotEqual(w["before"], w["after"])
            self.assertEqual(w["before"].keys() == w["after"].keys(), kind == "basisOnly")

    def test_A06_conflict_and_controls(self):
        models = FIX / "review/basic/models"
        source = (models / "A/main.egl").read_text(encoding="utf8")
        hit = self.egl(source)["firstWitness"]["LOG-001 사건/담당자/기록"]
        self.assertEqual(hit["input"], {"접수": True, "철회": True})
        self.assertEqual(hit["outputs"], {"사건/담당자/기록/의무": ["R1"], "사건/담당자/기록/금지": ["R2"]})
        for control in [(models / "B/main.egl").read_text(encoding="utf8"),
                        source.replace("R2 사건 담당자", "R2 사건 대리인"),
                        source.replace("R1 사건", "R1 접수시").replace("R2 사건", "R2 종결시")]:
            r = self.egl(control)
            self.assertEqual((r["cases"], r["firstWitness"], r["unreachable"]), (4, {}, []))

    def test_A07_domain(self):
        question = dict(questionId="Q1", model="sample", requiredWhen="D", allowedModes=["의무"],
                        observe=["건/담당자/기록"], exclusive=[], compare=None, interpretationId="A",
                        unitIds=["S01"], constraintUnitIds=[], rationale="대상 사건은 항상 기록")
        checks = self.tmp / "checks.json"
        checks.write_text(json.dumps([question]), encoding="utf8")
        complete = BASE + "규칙 N 건 담당자 | ALL(D,NOT(A)) | - | 의무 기록 | S02"
        for model in (complete, BASE):
            r = self.egl(model, "--checks", checks)["questions"]["Q1"]
            self.assertEqual((r["requiredCases"], r["outsideCases"]), (2, 2))
            expected = {} if model == complete else {
                "COM-001 건/담당자/기록": {"input": {"D": True, "A": False}, "outputs": {}}}
            self.assertEqual(r["firstWitness"], expected)

    def test_A08_unknown(self):
        r = self.egl(BASE, "--facts", '{"D":true,"A":null}')
        self.assertIsNone(r["activation"]["R"])
        for model, reason in [(BASE + "제약 A\n제약 NOT(A)", "배경 제약 모순"),
                              (BASE + "".join(f"사실 X{i} 추가\n" for i in range(13)), "14개 사실 한도")]:
            r = self.egl(model)
            self.assertEqual((r["status"], r["reason"]), ("UNKNOWN", reason))
            self.assertNotIn("firstWitness", r)

    def test_A09_resume(self):
        root = FIX / "resume"
        plan = root / "plan.json"
        first = self.tmp / "first.json"
        def execute(name, batches, previous=None, spec=plan):
            out = self.tmp / name
            args = ["tools/batches.py", "--source", root / "source.txt", "--plan", spec, "--out", out]
            if previous:
                args.extend(["--resume", previous])
            for batch in batches:
                args.extend(["--batch", batch])
            self.run_cli(*args, code=3)
            return json.loads(out.read_bytes())

        a, b, c = [root / f"B00{i}.json" for i in (1, 2, 3)]
        start = execute(first.name, [a])
        resumed = execute("second.json", [b, c], first)
        self.assertEqual(resumed, execute("all.json", [a, b, c]))
        self.assertEqual(resumed["entries"]["B001"]["rules"], start["entries"]["B001"]["rules"])
        changed = self.tmp / "changed.json"
        changed.write_text(json.dumps(dict(json.loads(plan.read_bytes()), edition="새판")))
        reopened = execute("restart.json", [], first, changed)
        self.assertIn("edition", reopened["reopened"])
        self.assertEqual(reopened["entries"], {})
        conflicting = json.loads(c.read_bytes())
        conflicting["facts"]["접수"] = "다른 정의"
        changed.write_text(json.dumps(conflicting))
        result = execute("collision.json", [changed], first)
        self.assertIn("명칭 충돌", str(result["integration"]["problems"]))
