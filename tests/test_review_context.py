"""Optional typed context must replay from its own inputs and case."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import typed_bundle
from tools.validate_bundle import encode, hashes, typed_snapshot


class Context(unittest.TestCase):
    def setUp(self):
        self.inputs = typed_snapshot(Path("tests/fixtures/typed/context"))
        self.meta = json.loads(self.inputs.pop("typed.json"))
        self.ctx = json.loads(self.inputs.pop("context.json"))
        self.case = json.loads(self.inputs["case.json"])

    def run_bundle(self):
        inputs = dict(self.inputs)
        inputs["case.json"] = (self.inputs["case.json"] if self.case == json.loads(self.inputs["case.json"])
                               else encode(self.case))
        inputs["context.json"] = encode(self.ctx)
        inputs["typed.json"] = encode(dict(self.meta, inputs=hashes(inputs)))
        self.manifest, self.files = typed_bundle.generate(inputs, True)
        return json.loads(self.files["context-review.json"])

    def test_terms_and_citations(self):
        out = self.run_bundle()
        self.assertEqual(out["concepts"]["homonyms"], {"흠결": ["C1", "C2"]})
        self.assertEqual(out["concepts"]["pending"], ["E1"])
        diag = out["diagnostics"][0]
        self.assertEqual([c["codes"] for c in diag["citations"]], [["MOVED"], ["DELETED"]])
        self.assertEqual(diag["selectionReason"], "EFFECTIVE")
        self.assertEqual(self.manifest["status"], "partial")
        self.assertIn("제3조", self.files["report.md"].decode())

    def test_dates(self):
        for day, filed, reason, side in [
            ("2026-03-31", "2026-03-31", "PRE_EFFECTIVE", "before"),
            ("2026-04-01", "2026-04-01", "EFFECTIVE", "after"),
            ("2026-04-02", "2026-04-01", "EFFECTIVE", "after"),
            ("2026-04-02", "2026-03-31", "TRANSITION", "before"),
            ("2026-04-02", None, "UNKNOWN_TRANSITION", None),
            (None, None, "UNKNOWN_DATE", None),
        ]:
            self.case.update(판단일=day, 접수일=filed)
            self.inputs["case.json"] = encode(self.case)
            self.ctx["binding"]["inputs"] = hashes(self.inputs)
            out = self.run_bundle()
            row = out["revision"]["cases"]["시행일"]
            self.assertEqual((row["selectionReason"], row["selected"]), (reason, side))
            self.assertEqual(out["diagnostics"][0]["selectionReason"], reason)

    def test_independent_optional_checks(self):
        for key in ["authorities", "revision", "concepts"]:
            with self.subTest(key=key):
                self.setUp()
                self.ctx = {k: self.ctx[k] for k in ("binding", key)}
                out = self.run_bundle()
                self.assertEqual(len(out["notRun"]), 2)
                self.assertIn(key, out)

    def test_missing_source_is_not_conflict(self):
        ref = self.ctx["authorities"]["authorities"][0]
        del ref["source"], ref["movedTo"]
        ref.update(status="active", mode="금지")
        out = self.run_bundle()
        self.assertEqual(out["authorities"]["results"][0]["codes"], ["MISSING_SOURCE"])

    def test_untrusted_saved_result(self):
        original = self.run_bundle()
        self.ctx["expected"] = original
        self.assertEqual(self.run_bundle(), original)
        original["binding"]["inputs"]["model.egl"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "재계산"):
            self.run_bundle()

    def test_binding_and_revision(self):
        self.ctx["binding"]["edition"] = "다른판"
        with self.assertRaisesRegex(ValueError, "판본"):
            self.run_bundle()
        self.ctx["binding"]["edition"] = self.meta["edition"]
        self.ctx["revision"]["beforeModel"] += "\n"
        with self.assertRaisesRegex(ValueError, "해시"):
            self.run_bundle()

    def test_replay(self):
        self.run_bundle()
        with TemporaryDirectory(dir=".") as tmp:
            root = Path(tmp).relative_to(Path.cwd())
            for key, value in self.files.items():
                (root / key).write_bytes(value)
            self.assertEqual(typed_bundle.verify(root)[0], self.manifest)
            (root / "context-review.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "context-review"):
                typed_bundle.verify(root)

    def test_modal_context_stays_pending_even_with_reviewed_citation(self):
        self.inputs = typed_snapshot(Path("tests/fixtures/typed/procedure"))
        self.meta = json.loads(self.inputs.pop("typed.json"))
        self.case = json.loads(self.inputs["case.json"])
        entry = dict(id="L", kind="지침", title="가상", edition="1", article="제1조",
                     status="active", scope="출원", facts="흠결", actor="심사관",
                     action="통지", mode="의무", source="가상 자료")
        link = dict(ruleId="R1", authorityId="L", edition="1", article="제1조",
                    expert="checked", reviewer="가상 검토자", note="조항 확인")
        binding = {k: self.meta[k] for k in ("edition", "interpretationId", "caseId", "inputs")}
        self.ctx = dict(binding=binding, authorities=dict(authorities=[entry], links=[link]))
        audit = self.run_bundle()["authorities"]
        self.assertEqual(audit["results"][0]["codes"], ["CHECK_MODAL_CONTEXT"])
        self.assertEqual(audit["status"], "REVIEW")
        self.assertEqual(self.manifest["status"], "partial")

    def test_other_model_same_edition(self):
        self.inputs["model.egl"] += b"\n"
        with self.assertRaisesRegex(ValueError, "모델"):
            self.run_bundle()

    def test_unknown_effective_date(self):
        self.ctx["revision"]["policy"]["effective"] = None
        out = self.run_bundle()
        self.assertIsNone(out["diagnostics"][0]["edition"])
        self.assertEqual(out["diagnostics"][0]["selectionReason"], "UNKNOWN_EFFECTIVE_DATE")
