"""Synthetic grading controls only. They never count as ChatGPT sessions."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

if __package__:
    from . import independent as gate
else:
    import independent as gate


REV = "b" * 64


def answer(mode):
    return {case: dict(judgment="발동", actor="가상", effect="기록", mode=mode)
            for case in gate.SCENARIOS}


class Independent(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.units = {str(i): dict(group=gate.GROUPS[i//20], location=f"연습 {i}", reason="합성",
                                   inputs=dict(zip(gate.SCENARIOS, ("조건", "반대", "경계"))),
                                   alternatives=[answer("의무"), answer("허용")]) for i in range(100)}
        self.obs = {k: dict(location=u["location"], replayed=True, cases=answer("의무"))
                    for k, u in self.units.items()}

    def save(self, name, data):
        (self.root / name).write_text(json.dumps(data), encoding="utf8")

    def prepare(self, second_tester=False):
        (self.root / "source.bin").write_bytes(b"synthetic")
        self.save("answers.json", dict(examiner="examiner", edition="demo", units=self.units))
        gate.seal(self.root)
        captures = {k: dict(session=k, operator="tester", environment="env1", response="연습")
                    for k in gate.KEYS}
        if second_tester:
            captures["URL-A01"]["operator"] = "tester2"
        self.save("first.json", dict(revision=REV, rows=captures))
        gate.freeze(self.root)
        self.review = dict(revision=REV, frozen=gate.fingerprint(self.root / "frozen.json"), rows={})
        for key in gate.KEYS:
            log = self.root / f"{key}.log"
            record = dict(session=key, revision=REV, frozen=self.review["frozen"],
                          operator="third", environment="env2", passed=True, detail="연습")
            if key.endswith("-A11"):
                record["observed"] = self.obs
            self.save(log.name, record)
            row = dict(result="PASS", reviewer="examiner", reason="연습",
                       critical=dict.fromkeys(gate.CRITICAL, 0),
                       replay=dict(operator="third", environment="env2", passed=True,
                                   logSha256=gate.fingerprint(log)))
            self.review["rows"][key] = row
        self.save("review.json", self.review)

    def machine(self):
        (self.root / "A10.log").write_text(f"A10 socket denied (EPERM)\nLOGICA 0.2 {REV} offline OK\n")

    def test_routes_and_machine(self):
        self.machine()
        empty = gate.score(self.root, REV)
        self.assertEqual(empty["A10"], "PASS")
        self.assertFalse(empty["complete"])
        self.assertEqual(empty["routes"], {r: {"NOT_RUN": 13} for r in gate.ROUTES})
        self.assertEqual(gate.score(self.root, "a"*40)["A10"], "NOT_RUN")
        self.prepare()
        self.assertTrue(gate.score(self.root, REV)["complete"])

    def test_no_machine_or_third_party(self):
        self.prepare()
        (self.root / "URL-A01.log").unlink()
        del self.review["rows"]["ZIP-A11"]["replay"]
        self.save("review.json", self.review)
        result = gate.score(self.root, REV)
        self.assertEqual(result["A10"], "NOT_RUN")
        self.assertEqual(result["routes"]["URL"], {"NOT_RUN": 1, "PASS": 12})
        self.assertEqual(result["first"]["ZIP-A11"], "NOT_RUN")
        self.assertNotIn("ZIP-A11", result["A11"])

    def test_binding(self):
        self.prepare()
        for name in ("source.bin", "answers.json", "first.json", "URL-A01.log", "frozen.json"):
            file = self.root / name
            data = file.read_bytes()
            file.write_bytes(data+b" ")
            with self.subTest(name=name), self.assertRaises(ValueError):
                gate.score(self.root, REV)
            file.write_bytes(data)
        with self.assertRaises(FileExistsError):
            gate.freeze(self.root)
        with self.assertRaises(ValueError):
            gate.score(self.root, "a"*40)

    def test_disjoint_roles(self):
        self.prepare()
        replay = self.review["rows"]["URL-A11"]["replay"]
        for field, bad in (("operator", "examiner"), ("operator", "tester"), ("environment", "env1")):
            old = replay[field]
            replay[field] = bad
            self.save("review.json", self.review)
            file = self.root / "URL-A11.log"
            record = gate.read(file)
            record[field] = bad
            self.save(file.name, record)
            replay["logSha256"] = gate.fingerprint(file)
            self.save("review.json", self.review)
            with self.assertRaisesRegex(ValueError, "독립 재생"):
                gate.score(self.root, REV)
            replay[field] = old
            record[field] = old
            self.save(file.name, record)

    def test_mixed_interpretation(self):
        self.obs["1"]["cases"]["boundary"]["mode"] = "허용"
        result = gate.quality(self.units, self.obs)
        self.assertEqual((result["matched"], result["mixed"], result["passed"]), (299, 1, False))

    def test_no_credit_for_missing_case_or_reversal(self):
        self.obs["1"]["cases"]["boundary"] = None
        self.units["2"]["alternatives"] = [answer("의무")]
        self.obs["2"]["cases"]["normal"]["mode"] = "금지"
        result = gate.quality(self.units, self.obs)
        self.assertEqual(result["replayed"], 99)
        self.assertEqual(result["reversals"], 1)
        self.assertGreater(result["matched"], 285)
        self.assertFalse(result["passed"])

    def test_thresholds(self):
        for i in range(5):
            self.obs[str(i)]["replayed"] = False
        result = gate.quality(self.units, self.obs)
        self.assertEqual((result["replayed"], result["matched"], result["passed"]), (95, 285, True))
        self.obs["5"]["cases"]["normal"]["actor"] = "다름"
        self.assertFalse(gate.quality(self.units, self.obs)["passed"])
        self.obs["5"]["cases"] = answer("의무")
        self.obs["5"]["location"] = ""
        self.assertFalse(gate.quality(self.units, self.obs)["passed"])

    def test_critical_or_replay_failure(self):
        self.prepare()
        self.review["rows"]["URL-A11"]["critical"]["reversal"] = 1
        log = self.root / "TXT-A01.log"
        self.save(log.name, dict(gate.read(log), passed=False))
        self.review["rows"]["TXT-A01"]["replay"].update(passed=False, logSha256=gate.fingerprint(log))
        self.save("review.json", self.review)
        rows = gate.score(self.root, REV)["first"]
        self.assertEqual(rows["URL-A11"], "FAIL")
        self.assertEqual(rows["TXT-A01"], "FAIL")
        self.assertEqual(rows["ZIP-A11"], "PASS")

    def test_log_reassignment(self):
        self.prepare()
        other = self.root / "TXT-A01.log"
        (self.root / "URL-A01.log").write_bytes(other.read_bytes())
        self.review["rows"]["URL-A01"]["replay"]["logSha256"] = gate.fingerprint(other)
        self.save("review.json", self.review)
        with self.assertRaisesRegex(ValueError, "재생 대상"):
            gate.score(self.root, REV)

    def test_invalid_sample(self):
        self.units["1"]["group"] = "time"
        with self.assertRaises(ValueError):
            self.prepare()

    def test_no_reused_session(self):
        row = dict(session="same", operator="tester", environment="env", response="합성")
        self.save("first.json", dict(revision=REV, rows={"TXT-A01": row, "ZIP-A01": row}))
        with self.assertRaises(ValueError):
            gate.captures(self.root)

    def deployment(self):
        self.site = self.root / "site"
        self.site.mkdir()
        for name in gate.SITE_FILES:
            (self.site / name).write_text(name)
        self.manifest = self.site / "release.json"
        files = {name: gate.fingerprint(self.site / name) for name in gate.SITE_FILES}
        self.manifest.write_text(json.dumps(dict(commit=REV, files=files)))
        self.pin = gate.fingerprint(self.manifest)

    def audit(self):
        return gate.audit(self.root, REV, self.site, self.pin)

    def test_deployment_only(self):
        self.deployment()
        self.machine()
        result = self.audit()
        self.assertEqual(result["totals"], dict(PASS=0, FAIL=0, PARTIAL=0, NOT_RUN=39))
        self.assertEqual(result["A11"], dict.fromkeys(gate.ROUTES, "NOT_RUN"))
        self.assertEqual(result["releaseGate"], "BLOCKED")
        self.assertEqual(result["A10"], "PASS")
        self.assertEqual(len(result["pending"]), 39)

    def test_wrong_download_or_pin(self):
        self.deployment()
        with self.assertRaisesRegex(ValueError, "커밋"):
            gate.audit(self.root, "c"*64, self.site, self.pin)
        (self.site / "LOGICA.txt").write_text("stale")
        with self.assertRaisesRegex(ValueError, "배포 파일"):
            self.audit()
        self.manifest.write_text("{}")
        with self.assertRaisesRegex(ValueError, "명세 해시"):
            self.audit()

    def test_audit_privacy_and_incomplete(self):
        self.deployment()
        self.machine()
        self.prepare()
        result = self.audit()
        self.assertTrue(result["complete"])
        self.assertEqual(result["releaseGate"], "REVIEW_REQUIRED")
        self.assertNotIn("examiner", json.dumps(result))
        self.assertNotIn("연습", json.dumps(result, ensure_ascii=False))
        (self.root / "URL-A11.log").unlink()
        del self.review["rows"]["TXT-A05"]
        self.review["rows"]["ZIP-A02"]["result"] = "PARTIAL"
        self.review["rows"]["ZIP-A03"]["result"] = "FAIL"
        self.save("review.json", self.review)
        result = self.audit()
        self.assertEqual(result["pending"], {"URL-A11": "NO_LOG", "TXT-A05": "NO_REVIEW"})
        self.assertEqual(result["totals"], dict(PASS=35, PARTIAL=1, FAIL=1, NOT_RUN=2))

    def test_role_switch_between_rows(self):
        self.deployment()
        self.prepare(second_tester=True)
        (self.root / "URL-A01.log").unlink()
        path = self.root / "TXT-A05.log"
        self.save(path.name, dict(gate.read(path), operator="tester2"))
        self.review["rows"]["TXT-A05"]["replay"].update(operator="tester2", logSha256=gate.fingerprint(path))
        self.save("review.json", self.review)
        # A separate capture without a replay must still reserve its tester role.
        with self.assertRaisesRegex(ValueError, "역할 중복"):
            self.audit()

    def test_joined_logs(self):
        self.deployment()
        self.machine()
        path = self.root / "A10.log"
        path.write_bytes(path.read_bytes()*2)
        with self.assertRaisesRegex(ValueError, "단일 A10"):
            self.audit()
