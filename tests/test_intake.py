"""Synthetic PDF reader contract. No dependency on real guidelines or a PDF library."""
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import batches, intake
from tools.schema_support import KitValidator
from tools.validate_bundle import encode


class Page:
    rect = SimpleNamespace(height=100)

    def __init__(self, label):
        self.label = label

    def get_text(self, kind):
        return [(1, 92, 2, 94, self.label)]

    def get_pixmap(self, **options):
        return SimpleNamespace(tobytes=lambda fmt: self.label.encode())


class Pages(list):
    def get_toc(self):
        return [[1, "가상 절", 1]]


class Intake(unittest.TestCase):
    def setUp(self):
        self.raw = b"synthetic"
        self.plan = dict(edition="TEST", pageCount=3, sourceSha256=sha256(self.raw).hexdigest(),
                         dictionaryVersion="1", interpretationId="A",
                         batches=[dict(id="B001", section="가상", start=1, end=3)])
        self.request = dict(ranges=[dict(start=1, end=2)],
                            pages=[dict(original=i, printed=str(1100+i)) for i in (1, 2)])

    def inspect(self, labels=("1101", "1102")):
        docs = [nullcontext(Pages(map(Page, seq))) for seq in [("1101", "1102", "1103"), labels]]
        with patch.object(intake, "open_pdf", side_effect=docs):
            return intake.inspect(self.raw, self.plan, self.request, b"part")

    def test_range_and_labels(self):
        self.assertIsNone(next(KitValidator(intake.SCHEMA).iter_errors(self.request), None))
        record = self.inspect()
        self.assertEqual(record["scope"], "MATCH")
        self.assertEqual(record["pages"][1]["original"], 2)
        self.assertEqual(record["pages"][1]["printed"], "1102")
        self.assertEqual(record["semanticReview"], "NOT_RUN")
        self.assertIsNone(record["publication"])

    def test_mapping(self):
        for ids in [[1], [1, 1], [2, 1], [1, 3], [1, 2, 3]]:
            self.request["pages"] = [dict(original=i, printed=None) for i in ids]
            with self.subTest(ids=ids), self.assertRaisesRegex(ValueError, "발췌"):
                self.inspect()

    def test_wrong_printed(self):
        self.request["pages"][1]["printed"] = "1103"
        with self.assertRaisesRegex(ValueError, "하단"):
            self.inspect()

    def test_wrong_pdf_pages(self):
        for seq in [("1101",), ("1102", "1101"), ("1101", "1101"), ("1101", "1103")]:
            with self.subTest(seq=seq), self.assertRaisesRegex(ValueError, "발췌"):
                self.inspect(seq)

    def test_wrong_edition(self):
        with self.assertRaisesRegex(ValueError, "해시"):
            intake.inspect(self.raw+b"changed", self.plan)
        with self.assertRaisesRegex(ValueError, "해시"):
            intake.inspect(self.raw, batches.kr7_plan("1", "A"))

    def test_range_order(self):
        self.request["ranges"] = [dict(start=2, end=2), dict(start=1, end=1)]
        with self.assertRaisesRegex(ValueError, "역순"):
            self.inspect()
        self.plan["originalPages"] = [1, 3, 2]
        with self.assertRaisesRegex(ValueError, "역순"):
            batches.check_plan(self.plan, self.plan["sourceSha256"])

    def test_unavailable_cli_and_same_name(self):
        with TemporaryDirectory(dir=".") as folder:
            root = Path(folder).resolve().relative_to(Path.cwd())
            pdf, plan, out = root/"test.pdf", root/"plan.json", root/"ledger.json"
            pdf.write_bytes(self.raw)
            plan.write_bytes(encode(self.plan))
            args = ["--pdf", str(pdf), "--plan", str(plan), "--out", str(out)]
            with patch.object(intake, "open_pdf", side_effect=intake.Unreadable("판독 실패")):
                self.assertEqual(intake.main(args), 3)
            self.assertEqual(batches.read(out)["scope"], "UNCONFIRMED")
            pdf.write_bytes(b"new")
            self.assertEqual(intake.main(args[:-1]+[str(root/"new.json")]), 2)
            self.assertFalse((root/"new.json").exists())
