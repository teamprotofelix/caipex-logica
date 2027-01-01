"""Source-backed IR 2.7 candidates and false-positive controls."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import model_bundle, typed_bundle
from tools.validate_bundle import encode, hashes, typed_snapshot


class Coverage(unittest.TestCase):
    def bundle(self, name, edit=None):
        fixture = name.split("-")[0]
        inputs = typed_snapshot(Path("tests/fixtures/typed") / fixture)
        meta = json.loads(inputs.pop("typed.json"))
        case = json.loads(Path("examples/compiler", name + ".case.json").read_bytes())
        if edit:
            edit(case)
        inputs["case.json"] = encode(case)
        inputs["typed.json"] = encode(dict(meta, inputs=hashes(inputs)))
        manifest, data = typed_bundle.generate(inputs, True)
        tmp = TemporaryDirectory(dir=".")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).relative_to(Path.cwd())
        for file, payload in data.items():
            (self.root / file).write_bytes(payload)
        self.assertEqual(typed_bundle.verify(self.root)[0], manifest)
        self.index = json.loads(data["trace.json"])
        return self.index["procedure"]

    def test_predecessor(self):
        found = self.bundle("temporal")
        path, = [p for p in found["paths"] if p["code"] == "PRC-001"]
        self.assertEqual(path["check"]["id"], "Q1")
        self.assertTrue({"S03", "S07"} <= set(path["unitIds"]))
        self.assertIn("/procedure/transitions/2", path["pointers"])
        normal = self.bundle("temporal-normal")
        self.assertEqual(normal["status"], "NORMAL")
        self.assertEqual([p["kind"] for p in normal["paths"]], ["COMPLETED"])
        self.assertEqual(normal["paths"][0]["taken"], ["통지", "결정"])
        self.assertIn("/procedure/finals/0", normal["paths"][0]["pointers"])
        rejected = self.bundle("procedure-skip")
        self.assertEqual(rejected["status"], "REJECTED")
        self.assertEqual(rejected["paths"][0]["taken"], [])
        self.assertIsNone(rejected["paths"][0]["code"])

    def test_deadlock(self):
        blocked = self.bundle("procedure-stop")
        self.assertEqual(blocked["paths"][0]["code"], "PRC-003")
        self.assertIn("S05", blocked["paths"][0]["unitIds"])
        search = self.bundle("temporal")
        self.assertEqual(sum(p["code"] == "PRC-003" for p in search["paths"]), 1)
        for name in ("procedure", "procedure-skip", "temporal-normal"):
            self.assertFalse(any(p["code"] for p in self.bundle(name)["paths"]))
        pending = self.bundle("procedure", lambda c: c["facts"].update(흠결=None))
        self.assertEqual(pending["status"], "UNKNOWN")
        self.assertIsNone(pending["paths"][0]["code"])

    def test_depth_and_cycle(self):
        limited = self.bundle("temporal-limited")
        self.assertFalse(limited["complete"])
        self.assertEqual(limited["reasons"], ["DEPTH_LIMIT"])
        self.assertEqual(limited["unexercised"], ["Q1", "Q2"])
        self.assertEqual(limited["paths"], [])
        cycles = [p for p in self.bundle("temporal")["paths"] if p["kind"] == "CYCLE"]
        self.assertTrue(cycles)
        self.assertTrue(all(p["code"] is None for p in cycles))

    def test_anchors_and_replay(self):
        with self.assertRaisesRegex(ValueError, "S999"):
            self.bundle("temporal-normal", lambda c: c["temporal"]["checks"][0].update(unitId="S999"))
        self.bundle("procedure")
        self.index["procedure"]["paths"][0]["pointers"].pop()
        (self.root / "trace.json").write_bytes(encode(self.index))
        with self.assertRaisesRegex(ValueError, "trace.json"):
            typed_bundle.verify(self.root)

    def test_single_model_stays_compatible(self):
        src = Path("examples/compiler")
        _, data = model_bundle.generate((src / "temporal.egl").read_bytes(),
                                        (src / "temporal-normal.case.json").read_bytes())
        self.assertNotIn("firstTerminal", json.loads(data["run.json"]))
