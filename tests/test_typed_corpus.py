"""Typed checkpoint parity, long-range dependencies and conservative recovery."""
import json
from pathlib import Path
import tempfile
import unittest

from tools import batches, typed_corpus
from tools.validate_bundle import encode, hashes


def fixture(root, count):
    source = b'P45 synthetic pages\n'
    digest = typed_corpus.digest(source)
    plan = dict(sourceSha256=digest, edition="가상_구간", interpretationId="A",
                pageCount=count, dictionaryVersion="1", batches=[])
    inventory = dict(sourceSha256=digest, batches={})
    template = json.loads(Path("tests/fixtures/typed/claims/source-map.jsonl").read_text().splitlines()[0])
    for i in range(1, count+1):
        bid, uid = f"B{i:03}", f"S{i:03}"
        plan["batches"].append(dict(id=bid, section=bid, start=i, end=i))
        inventory["batches"][bid] = {uid: [i, i]}
        directory = root / bid
        directory.mkdir(parents=True)
        name = f"신청{i}"
        model = (f"EGL 0.2 가상_구간\n사실 {name} 신청 접수\n"
                 f"규칙 A 사건{i} 담당자 | {name} | - | 의무 작위 통지 신청인 즉시 | {uid}\n"
                 f"규칙 B 사건{i} 담당자 | {name} | - | 금지 작위 통지 신청인 즉시 | {uid}\n")
        unit = dict(template, unitId=uid, pages=dict(start=i, end=i), printed=str(i),
                    quote=f"사건{i}의 신청을 받으면 즉시 통지해야 하며 즉시 통지를 금지한다.",
                    factIds=[name], ruleIds=["A", "B"])
        files = {"source-map.jsonl": encode([unit], True), "model.egl": model.encode(),
                 "case.json": encode({name: False})}
        meta = dict(formatVersion="0.4", edition=plan["edition"], irVersion="2.6", interpretationId="A",
                    caseId=bid, inputs=hashes(files), types={name: "boolean"})
        for file, content in files.items():
            (directory / file).write_bytes(content)
        (directory / "typed.json").write_bytes(encode(meta))
    return plan, inventory, source


class TypedCorpus(unittest.TestCase):
    def setup_batches(self, count):
        tmp = tempfile.TemporaryDirectory(dir=".")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).relative_to(Path.cwd()) / "inputs"
        self.plan, self.inventory, self.source = fixture(self.root, count)
        self.spans = batches.check_plan(self.plan, typed_corpus.digest(self.source))
        self.links = {f"B{count:03}": ["S001"]}

    def run_batches(self, **kwargs):
        return typed_corpus.advance_typed(self.plan, self.spans, self.root, self.links,
                                          self.inventory, **kwargs)

    def test_112(self):
        self.setup_batches(112)
        once, _ = self.run_batches()
        self.assertEqual(once["summary"]["status"], "complete")
        self.assertEqual(once["summary"]["diagnostics"], 112)
        self.assertEqual(once["summary"]["witnesses"], 112)
        self.assertFalse(once["summary"]["wholeDocument"])
        for stop in (1, 56, 111):
            with self.subTest(stop=stop):
                cut, report = self.run_batches(limit=stop)
                self.assertEqual(cut["summary"]["notRun"], 112-stop)
                after, audit = self.run_batches(previous=cut, trusted=report["integrity"])
                self.assertEqual(len(audit["reused"]), stop)
                self.assertEqual(encode(once), encode(after))

        self.links.clear()
        _, audit = self.run_batches(previous=once, trusted=once["integrity"])
        self.assertEqual(audit["recomputed"], ["B112"])

    def test_long_range(self):
        self.setup_batches(4)
        self.links["B003"] = ["S004"]
        first, audit = self.run_batches()
        directory = self.root / "B001"
        path = directory / "case.json"
        path.write_bytes(encode({"신청1": True}))
        meta = json.loads((directory / "typed.json").read_bytes())
        meta["inputs"]["case.json"] = typed_corpus.digest(path.read_bytes())
        (directory / "typed.json").write_bytes(encode(meta))
        resumed, report = self.run_batches(previous=first, trusted=audit["integrity"])
        self.assertEqual(report["recomputed"], ["B001", "B003", "B004"])
        self.assertEqual(report["reused"], ["B002"])
        self.assertEqual(resumed, self.run_batches()[0])
        self.links.clear()
        self.assertIn("B003", self.run_batches(previous=resumed, trusted=resumed["integrity"])[1]["recomputed"])

    def test_mix_and_coverage(self):
        self.setup_batches(2)
        self.links["B001"] = ["S002"]
        self.assertEqual(self.run_batches(limit=1)[0]["summary"]["unresolved"], [["B001", "S002"]])
        self.inventory["batches"]["B001"]["S900"] = [1, 1]
        self.assertEqual(self.run_batches()[0]["summary"]["missingUnits"], 1)
        (self.root / "B002" / "typed.json").rename(self.root / "B002" / "progress.json")
        with self.assertRaisesRegex(ValueError, "목록"):
            self.run_batches(limit=1)

    def test_trust(self):
        self.setup_batches(2)
        prior, report = self.run_batches(limit=1)
        prior["entries"]["B001"]["diagnostics"] = []
        with self.assertRaisesRegex(ValueError, "무결성"):
            self.run_batches(previous=prior)
        prior["integrity"] = typed_corpus.fingerprint({k: v for k, v in prior.items() if k != "integrity"})
        with self.assertRaisesRegex(ValueError, "무결성"):
            self.run_batches(previous=prior, trusted=report["integrity"])
        after, audit = self.run_batches(previous=prior)
        self.assertFalse(audit["reused"])
        self.assertEqual(after, self.run_batches()[0])

    def test_shared_fact_change(self):
        self.setup_batches(3)
        self.links = {}
        directory = self.root / "B003"
        for name in ("source-map.jsonl", "model.egl", "case.json", "typed.json"):
            path = directory / name
            path.write_text(path.read_text().replace("신청3", "신청1"))
        def update():
            meta = json.loads((directory / "typed.json").read_bytes())
            meta["inputs"] = hashes({p.name: p.read_bytes() for p in directory.iterdir() if p.name != "typed.json"})
            (directory / "typed.json").write_bytes(encode(meta))
        update()
        first, audit = self.run_batches()
        path = directory / "model.egl"
        path.write_text(path.read_text().replace("신청 접수", "신청 수리"))
        update()
        resumed, report = self.run_batches(previous=first, trusted=audit["integrity"])
        self.assertEqual(report["recomputed"], ["B001", "B003"])
        self.assertEqual(resumed["summary"]["ambiguousTerms"], ["신청1"])
        self.assertEqual(resumed["summary"]["status"], "partial")
