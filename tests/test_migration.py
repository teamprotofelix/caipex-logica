"""P23 source preservation, differential checks, bundle integrity and replay."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import logica
from tools.compiler.migration import canonical, compare, convert, digest, parse
from tools.compiler.semantic import compile_source
from tools.validate_bundle import hashes, encode, snapshot

FIX = Path("tests/fixtures/review/basic")
OLD = FIX/"models/A/main.egl"
DEMO = Path("examples/compiler/modalities.egl")


class Migration(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=".")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve().relative_to(Path.cwd())

    def test_preserve(self):
        raw = b"\xef\xbb\xbf# EGL 0.1\r\n" + OLD.read_bytes().replace(b"\n", b"\r\n")
        raw = raw.replace("사실 접수 ".encode(), "사실 접수 : ".encode())
        path = self.root/"input.egl"
        path.write_bytes(raw)
        out = self.root/"output.egl"
        report = logica.migrate(path, out)[str(path)]
        self.assertEqual(path.read_bytes(), raw)
        self.assertEqual(report["originalSha256"], digest(raw))
        self.assertEqual(report["sourceSha256"], digest(out.read_bytes()))
        self.assertEqual(report["attempted"], 4)
        self.assertIn(b"# EGL 0.1\r\nEGL 0.2", out.read_bytes())
        self.assertEqual(logica.review(out, self.root/"standalone")["status"], "complete")
        for existing in (path, out):
            with self.assertRaises(ValueError):
                logica.migrate(path, existing)

    def test_stop(self):
        out = self.root/"never.egl"
        with self.assertRaisesRegex(ValueError, "행 .*열 .*근거"):
            logica.migrate(Path("examples/notice.egl"), out)
        self.assertFalse(out.exists())
        with self.assertRaisesRegex(ValueError, "한도"):
            convert(OLD.read_bytes()+b"".join(f"사실 X{i} 입력\n".encode() for i in range(13)))
        with self.assertRaisesRegex(ValueError, "모순"):
            convert(OLD.read_bytes()+"제약 접수\n제약 NOT(접수)".encode())

    def test_diff(self):
        text = OLD.read_text(encoding="utf8")
        for old, new in [("S02", "S03"), ("금지", "의무"), ("접수,철회", "접수,접수")]:
            changed = compile_source(text.replace("0.1", "0.2").replace(old, new))
            with self.assertRaisesRegex(ValueError, "행 규칙 R2 변환 차이"):
                compare(parse(text), changed)
        with patch("tools.compiler.migration.observations", return_value={"wrong": []}):
            with self.assertRaisesRegex(ValueError, "출력 또는 근거 차이"):
                logica.migrate(FIX, self.root/"never")
        self.assertFalse((self.root/"never").exists())

    def test_allowed(self):
        _, report = convert(OLD.read_bytes()+"제약 접수\n".encode())
        self.assertEqual((report["attempted"], report["allowed"]), (4, 2))

    def test_mapped(self):
        for fixture in (FIX, FIX.parent/"alert"):
            out = self.root/fixture.name
            before = snapshot(fixture)
            logica.migrate(fixture, out)
            self.assertEqual(before, snapshot(fixture))
            bundles = []
            for i, src in enumerate((fixture, out)):
                dest = self.root/(fixture.name+str(i))
                logica.review(src, dest)
                manifest, data = logica.verify(dest, True)
                self.assertEqual(manifest["formatVersion"], ("0.2", "0.3")[i])
                bundles.append(data)
            for key in ("diagnostics.json", "witnesses.jsonl"):
                self.assertEqual(bundles[0][key], bundles[1][key])
            index = json.loads(bundles[1]["locations.json"])
            for key, entry in index.items():
                self.assertEqual(entry["irSha256"], digest(bundles[1][f"ir/{key}.json"]))

    def test_native_versions(self):
        for model in sorted(DEMO.parent.glob("*.egl")):
            with self.subTest(model=model):
                dest = self.root/model.stem
                case = model.with_suffix(".case.json")
                logica.review(model, dest, case if case.exists() else None)
                manifest, data = logica.verify(dest, True)
                ir = compile_source(model.read_text(encoding="utf8"))
                self.assertEqual(data["ir.json"], canonical(ir))
                self.assertEqual(manifest["files"]["ir.json"], digest(canonical(ir)))
                if model.stem == "deadlines":
                    self.assertEqual(manifest["status"], "partial")
                    self.assertEqual(json.loads(data["run.json"])["caseResult"]["deadlines"]["마감"]["due"], "2024-03-04")

    def test_tamper(self):
        for i, (name, mapped) in enumerate((("ir.json", False), ("diagnostics.json", False),
                                             ("report.md", False), ("locations.json", True),
                                             ("ir/A/main.json", True))):
            dest = self.root/f"run{i}"
            src = DEMO
            if mapped:
                src = self.root/f"input{i}"
                logica.migrate(FIX, src)
            logica.review(src, dest)
            manifest, data = logica.verify(dest, True)
            data[name] += b" "
            (dest/name).write_bytes(data[name])
            (dest/"manifest.json").write_bytes(encode(dict(manifest, files=hashes(data))))
            with self.assertRaises(ValueError):
                logica.verify(dest, True)

    def test_boundary(self):
        out = self.root/"out"
        logica.review(DEMO, out)
        (out/"unexpected").write_bytes(b"")
        with self.assertRaises(ValueError):
            logica.verify(out, False)
        with self.assertRaises(ValueError):
            logica.review(FIX, self.root/"bad", DEMO)
        self.assertFalse((self.root/"bad").exists())

    def test_canonical(self):
        self.assertEqual(canonical({"b": 2, "a": 1}), b'{"a":1,"b":2}\n')
        self.assertNotEqual(canonical(True), canonical(1))
