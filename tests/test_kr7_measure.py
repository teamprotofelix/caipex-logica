"""Synthetic interval and witness controls. No user PDF required."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import kr7_measure as trial
from tools.validate_bundle import decode, encode, hashes, typed_snapshot


class Measurement(unittest.TestCase):
    def setUp(self):
        self.spans = dict(B001=dict(start=1, end=1), B002=dict(start=2, end=2))
        self.pages = [dict(original=i, batch=b, checkImage=i == 2, printed=str(i))
                      for i, b in enumerate(self.spans, 1)]
        self.samples = dict(B001=dict(units={"S01": 1}))

    def assign(self):
        return trial.assign(self.spans, self.pages, self.samples)

    def test_unknown_denominator(self):
        rows = self.assign()
        self.assertEqual(rows["B002"]["checkImage"], [2])
        self.assertEqual(rows["B002"]["execution"], "NOT_RUN")
        self.assertIsNone(rows["B001"]["fullMissing"])
        self.assertIsNone(rows["B002"]["missing"])

    def test_duplicate_page(self):
        self.pages[1]["original"] = 1
        with self.assertRaises(ValueError):
            self.assign()

    def test_conflicting_owner(self):
        self.samples["B002"] = dict(units={"S01": 2})
        with self.assertRaises(ValueError):
            self.assign()

    def test_wrong_page(self):
        self.samples["B001"]["units"]["S01"] = 2
        with self.assertRaises(ValueError):
            self.assign()

    def exercise(self, held=(), locked=None):
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            root = Path(tmp).resolve().relative_to(Path.cwd())
            inputs = typed_snapshot(Path("tests/fixtures/typed/modalities"))
            meta = decode(inputs, "typed.json")
            del inputs["typed.json"]
            edition = "KR7_20260312"
            inputs["model.egl"] = inputs["model.egl"].replace(meta["edition"].encode(), edition.encode())
            inputs["typed.json"] = encode(dict(meta, edition=edition, inputs=hashes(inputs)))
            trial.write_tree(root / "inputs", inputs)
            units = {u["unitId"]: 1 for u in decode(inputs, "source-map.jsonl")}
            units["S999"] = 1
            row = self.assign()["B001"]
            trial.sample(root / "inputs", root / "out", dict(units=units), row, self.pages, set(held), locked or {})
            return row

    def test_real_replay_and_missing(self):
        row = self.exercise()
        self.assertEqual(row["missing"], ["S999"])
        self.assertEqual(row["replayed"], 1)
        self.assertEqual(row["replay"], "MATCH")

    def test_held_link(self):
        row = self.exercise(["S01"])
        self.assertEqual(row["failedStage"], "preparation")
        self.assertEqual(row["execution"], "NOT_RUN")

    def test_changed_quote(self):
        row = self.exercise(locked={"S01": {"quote": "변경"}})
        self.assertEqual(row["error"], "기존 인용 변경")
        self.assertEqual(row["replay"], "NOT_RUN")

    def test_failed_replay(self):
        with patch.object(trial.typed_bundle, "verify", side_effect=ValueError("changed")):
            row = self.exercise()
        self.assertEqual(row["replay"], "FAILED")
        self.assertNotIn("replayed", row)
