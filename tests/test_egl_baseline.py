"""P14 prepared inputs, incomplete evidence, data boundaries and exit codes."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from tools import egl_baseline as baseline

FIX = Path("tests/fixtures/egl-baseline")


class Baseline(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=".")
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name).resolve().relative_to(Path.cwd())
        self.out = self.dir / "result"
        self.spec = json.loads((FIX / "samples.json").read_bytes())["samples"]

    def execute(self, rows, code=0):
        (self.dir / "samples.json").write_text(json.dumps(dict(samples=rows)), encoding="utf8")
        with redirect_stderr(StringIO()) as err, redirect_stdout(StringIO()) as stdout:
            rc = baseline.main(["--samples", str(self.dir), "--out", str(self.out)])
        self.assertEqual(rc, code, err.getvalue())
        if code == 2:
            self.assertFalse(self.out.exists())
            return
        result = json.loads((self.out / "baseline.json").read_bytes())
        self.assertEqual(json.loads(stdout.getvalue()), result["counts"])
        return result["rows"]

    def test_public_suite(self):
        rows = self.execute(self.spec, 3)
        self.assertEqual([r["status"] for r in rows], ["PASS"]*3 + ["PARTIAL"]*2 + ["NOT_RUN"]*4)
        self.assertTrue(all(r["matches"] for r in rows[:5]))
        self.assertEqual(rows[0]["actual"]["beforeConflicts"], 1)
        self.assertEqual(rows[0]["actual"]["afterConflicts"], 0)
        self.assertEqual(rows[1]["actual"]["findings"], 0)
        self.assertEqual(rows[2]["actual"]["cases"], 512)
        self.assertTrue(rows[4]["replayed"])
        self.assertIsNone(rows[5]["actual"])

    def test_success_and_no_overwrite(self):
        rows = self.execute(self.spec[:2])
        self.assertTrue(all(r["replayed"] for r in rows))
        with self.assertRaises(ValueError):
            baseline.run(self.dir, self.out)

    def test_semantic_mismatch_even_with_same_counts(self):
        sample = self.spec[1]
        sample["firstEffect"]["after"] = ["경보/센터/통보/허용"]
        row, = self.execute([sample], 3)
        self.assertEqual(row["status"], "MISMATCH")
        self.assertEqual(row["actual"]["effectMatch"], 0)

    def test_private_data_not_copied(self):
        sample = self.spec[0]
        root = self.dir / "private-folder"
        shutil.copytree(sample["input"], root)
        sample["input"] = str(root)
        sample["location"]["item"] = "비공개 항목"
        self.execute([sample])
        for p in self.out.iterdir():
            for secret in ("private-folder", "비공개 항목", "기록해야 한다", "접수", "담당자"):
                self.assertNotIn(secret, p.read_text(encoding="utf8"))

    def test_unknown_is_not_zero(self):
        sample = self.spec[0]
        src = self.dir / "input"
        shutil.copytree(sample["input"], src)
        q = json.loads((src / "checks.json").read_bytes())[0]
        q.update(requiredWhen="ALL(접수,NOT(접수))", allowedModes=["의무"])
        (src / "checks.json").write_text(json.dumps([q]))
        sample.pop("compare")
        sample.pop("firstEffect")
        sample.update(input=str(src), expected={"findings": 0})
        row, = self.execute([sample], 3)
        self.assertEqual(row["status"], "UNKNOWN")
        self.assertNotIn("findings", row["actual"])
        self.assertIsNone(row["matches"])

    def test_invalid_registry(self):
        sample = self.spec[0]
        for rows in ([sample, sample], [dict(sample, command="echo test")], [dict(sample, kind="shell")],
                     [dict(sample, edition="wrong")], [dict(sample, input="../private")],
                     [dict(sample, location=dict(sample["location"], unitIds=["S99"]))], []):
            self.execute(rows, 2)

    def test_missing_and_held(self):
        row, held = self.execute([self.spec[-1], dict(self.spec[-2], reading="held")], 3)
        self.assertEqual((row["status"], held["status"]), ("NOT_RUN", "PARTIAL"))
        self.assertFalse(held["replayed"])

    def test_link_rejected(self):
        link = self.dir / "linked"
        link.symlink_to(FIX.resolve(), target_is_directory=True)
        with self.assertRaises(ValueError):
            baseline.run(link, self.out)
