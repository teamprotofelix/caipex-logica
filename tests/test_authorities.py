from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
import unittest

from tools.authorities import read_json, review


ROOT = Path("examples/translation")


class AuthorityTests(unittest.TestCase):
    def setUp(self):
        self.data = read_json(Path("examples/authorities.json"))
        self.links = self.data["links"]
        self.rows = self.data["authorities"]

    def codes(self):
        return [r["codes"] for r in review(ROOT, self.data)["results"]]

    def test_diagnostics(self):
        self.assertEqual(self.codes(), [["CONFLICT_CANDIDATE"], ["EDITION_MISMATCH", "MOVED"],
                                        ["DELETED"], ["MISSING_SOURCE", "LEGALITY_CANDIDATE"]])
        result = review(ROOT, self.data)
        self.assertEqual(result["missingCitations"], ["A5", "A6", "A7", "A8"])
        self.assertEqual(result["anchors"]["S03"]["location"], "3행")
        self.assertEqual(result["authorities"]["L2"]["movedTo"], "L4")
        self.assertEqual(len(result["pending"]), 3)

    def test_scope_and_subject_before_conflict(self):
        self.rows[0].update(scope="청구항", actor="신청인", action="보완", mode="금지")
        self.assertEqual(self.codes()[0], ["SCOPE_MISMATCH", "ACTOR_MISMATCH", "ACTION_MISMATCH"])

    def test_stale_reference(self):
        self.links[0].update(article="제8조")
        self.assertEqual(self.codes()[0], ["ARTICLE_MISMATCH"])
        self.links[0].update(authorityId="기타")
        self.assertEqual(self.codes()[0], ["UNKNOWN_AUTHORITY"])

    def test_review_does_not_adjudicate(self):
        self.links[0].update(expert="checked", reviewer="연습", note="범위 추가 확인")
        self.assertEqual(self.codes()[0], ["CONFLICT_CANDIDATE"])
        del self.links[0]["note"]
        with self.assertRaises(ValueError):
            self.codes()

    def test_no_invalid_relocation(self):
        for target in ("L2", "G1", "J1", "unknown"):
            self.rows[1]["movedTo"] = target
            with self.subTest(target=target), self.assertRaises(ValueError):
                self.codes()

    def test_model_change(self):
        with TemporaryDirectory() as tmp:
            folder = copytree(ROOT, Path(tmp) / "translation")
            model = folder / "models/A/main.egl"
            model.write_text(model.read_text() + "\n")
            with self.assertRaisesRegex(ValueError, "EGL 모델 해시"):
                review(folder, self.data)

    def test_malformed(self):
        for row, key, val in [(self.data, "model", "B/main"), (self.data, "edition", "x"),
                              (self.data, "mapSha256", "x"), (self.rows[0], "id", "L2"),
                              (self.rows[0], "kind", "x"), (self.links[0], "ruleId", "B1"),
                              (self.links[0], "expert", "approved")]:
            old = row[key]
            row[key] = val
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.codes()
            row[key] = old
        self.links.append(self.links[0])
        with self.assertRaises(ValueError):
            self.codes()

    def test_multiple_citations_and_no_coverage(self):
        self.links.clear()
        result = review(ROOT, self.data)
        self.assertEqual(len(result["missingCitations"]), 8)
        self.assertEqual(result["status"], "REVIEW")
        for aid in ("L2", "L4"):
            self.links.append(dict(ruleId="A2", authorityId=aid, edition="2판",
                                   article="제4조", expert="pending"))
        self.assertEqual(self.codes(), [["ARTICLE_MISMATCH", "MOVED"], []])

    def test_complete(self):
        rules = review(ROOT, self.data)["rules"]
        self.links.clear()
        self.rows.clear()
        for rid, rule in rules.items():
            self.rows.append(dict(id=rid, kind="지침", title="연습", edition="1", article=rid,
                                  status="active", scope=rule["scope"], actor=rule["actor"],
                                  action=rule["action"], mode=rule["mode"], facts="연습", source="가상"))
            self.links.append(dict(ruleId=rid, authorityId=rid, edition="1", article=rid,
                                   expert="checked", reviewer="연습", note="대조"))
        self.assertEqual(review(ROOT, self.data)["status"], "CHECKED")
        self.rows[0]["mode"] = "권고"
        self.assertEqual(self.codes()[0], ["MODE_DIFFERENCE"])
        self.rows[0]["mode"] = "미정"
        self.assertEqual(self.codes()[0], ["UNRESOLVED_MODE"])
