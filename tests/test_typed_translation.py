"""P40 source maps, typed declarations and single-model replay compatibility."""
import json
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import logica, model_bundle
from tools.compiler.migration import digest
from tools.validate_bundle import encode, typed_snapshot


FIX = Path("tests/fixtures/typed")


def read(path):
    return json.loads(path.read_bytes())


def change(path, callback):
    data = read(path)
    callback(data)
    path.write_bytes(encode(data))


class TypedTranslation(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(dir=".")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve().relative_to(Path.cwd())
        self.src = copytree(FIX/"claims", self.root/"input")
        self.out = self.root/"out"

    def test_versions_and_effects(self):
        for name, version in [("claims", "2.1"), ("sets", "2.2"), ("deadlines", "2.3")]:
            with self.subTest(name=name):
                folder = FIX/name
                out = self.root/name
                old = Path("examples/compiler")/name
                _, baseline = model_bundle.generate(old.with_suffix(".egl").read_bytes(),
                                                    old.with_suffix(".case.json").read_bytes())
                logica.review(folder, out)
                manifest, data = logica.verify(out, True, folder)
                self.assertEqual((manifest["formatVersion"], manifest["irVersion"]), ("0.4", version))
                for key in ("ir.json", "run.json", "diagnostics.json", "witnesses.jsonl"):
                    self.assertEqual(data[key], baseline[key])
                trace = read(out/"trace.json")
                ir = read(out/"ir.json")
                for uid, pointers in trace["byUnit"].items():
                    self.assertTrue(pointers)
                    for pointer in pointers:
                        _, section, i = pointer.split("/")
                        binding = trace["declarations"][pointer]
                        self.assertIn(uid, binding["unitIds"])
                        self.assertEqual(binding["at"], ir[section][int(i)]["at"])
                self.assertIn("원문과 확장 선언", data["report.md"].decode())
                if name == "claims":
                    self.assertEqual(trace["declarations"]["/facts/2"]["observation"]["value"]["value"], "부정")
                elif name == "sets":
                    q = trace["declarations"]["/sets/0"]["observation"]["quantifiers"]
                    self.assertEqual([i["value"] for i in q], [False, True, False])
                else:
                    self.assertEqual(manifest["status"], "partial")
                    self.assertEqual(trace["declarations"]["/deadlines/0"]["observation"]["due"], "2024-03-04")

    def test_evidence_and_pack(self):
        logica.review(self.src, self.out, with_evidence=True)
        manifest, data = logica.verify(self.out, False)
        self.assertIn("evidence.json", data)
        archive = self.root/"test.zip"
        logica.pack(data, archive)
        with ZipFile(archive) as z:
            z.extractall(self.root/"copy")
        self.assertEqual(logica.verify(self.root/"copy", True, self.src)[0], manifest)

    def test_trace_tampering_even_with_new_file_hash(self):
        logica.review(self.src, self.out)
        trace = self.out/"trace.json"
        original = trace.read_bytes()
        for field, value in [("type", "date"), ("unitIds", ["S03"]), ("at", {"line": 1, "column": 1})]:
            trace.write_bytes(original)
            change(trace, lambda t: t["declarations"]["/facts/0"].update({field: value}))
            change(self.out/"manifest.json", lambda m: m["files"].update({"trace.json": digest(trace.read_bytes())}))
            with self.assertRaisesRegex(ValueError, "trace.json"):
                logica.verify(self.out, True)

    def test_unit_reverse_link(self):
        src = self.src/"source-map.jsonl"
        rows = [json.loads(line) for line in src.read_bytes().splitlines()]
        rows[1]["factIds"], rows[2]["factIds"] = rows[2]["factIds"], rows[1]["factIds"]
        src.write_bytes(encode(rows, True))
        change(self.src/"typed.json", lambda m: m["inputs"].update({src.name: digest(src.read_bytes())}))
        with self.assertRaisesRegex(ValueError, "역참조"):
            logica.review(self.src, self.out)
        self.assertFalse(self.out.exists())

    def test_type_and_edition(self):
        path = self.src/"typed.json"
        original = path.read_bytes()
        for patch in (dict(types={}), dict(edition="OTHER"), dict(irVersion="2.2")):
            path.write_bytes(original)
            change(path, lambda obj: obj.update(patch))
            with self.assertRaises(ValueError):
                logica.review(self.src, self.out)

    def test_regenerated_bundle_against_trusted_input(self):
        src = self.src/"source-map.jsonl"
        src.write_bytes(src.read_bytes().replace("1행".encode(), "9행".encode()))
        with self.assertRaisesRegex(ValueError, "해시"):
            logica.review(self.src, self.out)
        change(self.src/"typed.json", lambda m: m["inputs"].update({src.name: digest(src.read_bytes())}))
        logica.review(self.src, self.out)
        with self.assertRaisesRegex(ValueError, "신뢰"):
            logica.verify(self.out, True, FIX/"claims")

    def test_reject_extra_and_symlink(self):
        extra = self.src/"unexpected"
        extra.touch()
        with self.assertRaises(ValueError):
            typed_snapshot(self.src)
        extra.unlink()
        source = self.src/"case.json"
        source.rename(self.root/"case.json")
        source.symlink_to("../case.json")
        with self.assertRaises(ValueError):
            logica.review(self.src, self.out)
