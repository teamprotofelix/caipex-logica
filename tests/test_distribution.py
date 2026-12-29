import ast
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import build
from tools.schema_support import KitValidator


class Distribution(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_repeatable(self):
        commit = "a" * 64
        first = build.build_files(build.ROOT, commit)
        self.assertEqual(first, build.build_files(build.ROOT, commit))
        for name, data in first.items():
            (self.root / name).write_bytes(data)
        release = build.verify(self.root)
        self.assertEqual(release["commit"], commit)
        self.assertEqual(release["downloads"], {k: build.BASE + k for k in build.PUBLIC})
        self.assertIn(commit.encode(), first["index.html"])
        self.assertIn(commit.encode(), first["LOGICA.txt"])
        (self.root / "LOGICA.txt").write_text("tampered")
        with self.assertRaisesRegex(ValueError, "해시"):
            build.verify(self.root)
        (self.root / "case.pdf").touch()
        with self.assertRaisesRegex(ValueError, "목록"):
            build.verify(self.root)

    def test_refuse_unreviewed_data(self):
        (self.root / "tools").mkdir()
        for name in ["reports/diagnostics.json", "examples/source.txt", "tests/fixtures/report.md"]:
            (self.root / "tools/kit-files.json").write_text(json.dumps({name: None}))
            with self.assertRaisesRegex(ValueError, "공개 범위|검토 해시"):
                build.build_files(self.root, "b" * 64)

    def test_refuse_private_or_modified(self):
        for name in ["private/data.txt", ".git/config.txt", "source.pdf"]:
            path = self.root / name
            path.parent.mkdir(exist_ok=True)
            path.touch()
            with self.assertRaises(ValueError):
                build.audited(self.root, name)
        (self.root / "link.txt").symlink_to(self.root / "private/data.txt")
        with self.assertRaises(ValueError):
            build.audited(self.root, "link.txt")
        for data in ["%PDF-1.7", "-----BEGIN PRIVATE KEY-----", "ghp_" + "x" * 40]:
            (self.root / "sample.md").write_text(data)
            with self.assertRaises(ValueError):
                build.audited(self.root, "sample.md")
        with self.assertRaises(ValueError):
            build.audited(build.ROOT, "examples/notice.egl", "0" * 64)

    def test_catalog_references(self):
        catalog = (build.ROOT / "docs/DIAGNOSTICS.md").read_text(encoding="utf8")
        counts = build.catalog(catalog)
        self.assertEqual(sum(counts.values()), 59)
        for line in catalog.splitlines():
            if "|자동|" in line or "|후보|" in line:
                module, cls, method = line.strip("|").split("|")[-1].split(".")
                tree = ast.parse((build.ROOT / "tests" / (module + ".py")).read_bytes())
                self.assertTrue(any(isinstance(c, ast.ClassDef) and c.name == cls and
                                    any(isinstance(f, ast.FunctionDef) and f.name == method for f in c.body)
                                    for c in tree.body), method)
        with self.assertRaises(ValueError):
            build.catalog(catalog.replace("|수동|", "|자동|", 1))

    def test_offline_guard(self):
        with self.assertRaises(ValueError):
            KitValidator({"properties": {"a": {"unknown": True}}})
        with self.assertRaises(ValueError):
            KitValidator({"$ref": "https://example.org/schema"})
        validator = KitValidator({"type": "object", "required": ["date"],
                                  "properties": {"date": {"type": "string", "format": "date"}},
                                  "additionalProperties": False}, format_checker=object())
        self.assertFalse(list(validator.iter_errors({"date": "2024-02-29"})))
        for value in [{}, {"date": "2023-02-29"}, {"date": False}, {"date": "2024-02-29", "x": 0}]:
            self.assertTrue(list(validator.iter_errors(value)))
