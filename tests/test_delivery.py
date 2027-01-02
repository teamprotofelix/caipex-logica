import tempfile
import unittest
from pathlib import Path

from tools import delivery, typed_bundle
from tools.validate_bundle import decode, encode, hashes, typed_snapshot

ROOT = Path("tests/fixtures/typed")


def build(name):
    return typed_bundle.generate(typed_snapshot(ROOT / name), delivery=True)[1]


class DeliveryTests(unittest.TestCase):
    def test_counts_and_anchors(self):
        for name in ("modalities", "procedure", "temporal", "context"):
            with self.subTest(name=name):
                data = build(name)
                rows = decode(data, "delivery.json")
                report = data["report.md"].decode()
                self.assertEqual(len(decode(data, "diagnostics.json")), rows["count"])
                self.assertEqual(report.count("\n## D"), rows["count"])
                for n, item in enumerate(rows["diagnostics"], 1):
                    self.assertEqual(item["id"], f"D{n}")
                    self.assertTrue(item["unitIds"])
                    for link in item["declarations"]:
                        self.assertIn(link["pointer"], decode(data, "trace.json")["declarations"])
                        self.assertIn(link["name"], data["model.egl"].decode().splitlines()[link["line"]-1])

    def test_partial_without_findings(self):
        result = decode(build("derived"), "delivery.json")
        self.assertEqual((result["count"], result["status"]), (0, "partial"))

    def test_candidate_and_trusted_replay(self):
        src = ROOT / "context"
        inputs = typed_snapshot(src)
        fix = inputs["model.egl"].decode().replace("| 긴급 | - |", "| 긴급 | 흠결 |").encode()
        manifest, data = typed_bundle.generate(inputs, True, True, fix)
        result = decode(data, "delivery.json")
        row = result["diagnostics"][0]
        self.assertTrue(row["before"]["conflicts"])
        self.assertFalse(row["after"]["conflicts"])
        self.assertEqual(result["context"], "REVIEW")
        self.assertEqual(result["candidate"]["context"], "미실시")
        self.assertEqual(manifest["status"], "partial")
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            out = Path(tmp).resolve().relative_to(Path.cwd())
            for key, value in data.items():
                (out / key).write_bytes(value)
            typed_bundle.verify(out, src)
            for key in ("candidate.egl", "delivery.json", "report.md", "witnesses.jsonl"):
                (out / key).write_bytes(data[key] + b" ")
                with self.assertRaises(ValueError):
                    typed_bundle.verify(out, src)
                (out / key).write_bytes(data[key])

    def test_missing_quote(self):
        inputs = typed_snapshot(ROOT / "context")
        units = decode(inputs, "source-map.jsonl")
        units[0]["quote"] = " "
        inputs["source-map.jsonl"] = encode(units, True)
        inputs.pop("context.json")
        meta = decode(inputs, "typed.json")
        inputs.pop("typed.json")
        meta["inputs"] = hashes(inputs)
        inputs["typed.json"] = encode(meta)
        with self.assertRaises(ValueError):
            typed_bundle.generate(inputs, delivery=True)

    def test_replay_mismatch(self):
        for name, key in (("temporal", "steps"), ("context", "result")):
            data = build(name)
            w = decode(data, "witnesses.jsonl")[0]
            w[key] = None
            with self.assertRaisesRegex(ValueError, "재생 불일치"):
                delivery.replay(decode(data, "ir.json"), w["input"], w)

    def test_wrong_edition(self):
        inputs = typed_snapshot(ROOT / "context")
        wrong = inputs["model.egl"].decode().replace("가상_신판", "다른판")
        with self.assertRaisesRegex(ValueError, "판본"):
            typed_bundle.generate(inputs, delivery=True, candidate=wrong.encode())
