"""P01 reference fixture checks. Never execute commands from a bundle."""
import hashlib
import json
import re
import unittest
from pathlib import Path
from unicodedata import normalize

from jsonschema import Draft202012Validator, FormatChecker

from tools.egl import check, load, observations, parse

FIXTURES = Path("tests/fixtures/contract")
ROOT = FIXTURES / "LOGICA_SYNTHETIC_CONFLICT_all"
MODEL = ROOT / "models/A/main.egl"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_bundle():
    data = {key: read_json(ROOT / (key + ".json")) for key in
            ("manifest", "facts", "checks", "diagnostics", "progress", "run")}
    for key, name in (("sourceMap", "source-map"), ("witnesses", "witnesses")):
        lines = (ROOT / (name + ".jsonl")).read_text(encoding="utf-8").splitlines()
        data[key] = [json.loads(line) for line in lines]
    return data


def require(ok, message):
    if not ok:
        raise ValueError(message)


def index(rows, key):
    result = {row[key]: row for row in rows}
    require(len(result) == len(rows), "duplicate " + key)
    return result


def validate_runs(data):
    executions = index(data["run"]["checks"], "questionId")
    require(executions.keys() == index(data["checks"], "questionId").keys(), "questions")
    for qid, row in executions.items():
        count = sum(d["questionId"] == qid for d in data["diagnostics"])
        require(row["attempted"] == row["allowed"] + row["excluded"], "counts")
        require(row["manual"] == (row["status"] == "MANUAL"), "manual")
        if row["status"] == "NOT_RUN":
            require(not count and not row["attempted"] and row["stopReason"]
                    and all(row[k] is None for k in ("findingCount", "exitCode", "command")),
                    "NOT_RUN")
        elif row["status"] == "ENUMERATED":
            require(row["command"] and row["exitCode"] == 0 and row["allowed"] > 0
                    and row["findingCount"] == count and row["stopReason"] is None,
                    "enumeration")
        elif row["status"] in ("FAILED", "UNKNOWN"):
            require(row["stopReason"] and row["findingCount"] is None, "incomplete")
    return executions


def validate_reference(data, validator):
    """Extra invariants specific to the complete, single-module synthetic example."""
    error = next(validator.iter_errors(data), None)
    if error:
        raise ValueError(error.message)
    manifest, progress = data["manifest"], data["progress"]
    require(manifest["sourceId"] == progress["sourceId"], "source")
    for field in ("runId", "toolVersion"):
        require(manifest[field] == data["run"][field], field)
    hashes = {f.relative_to(ROOT).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
              for f in ROOT.rglob("*") if f.is_file() and f != ROOT / "manifest.json"}
    require(manifest["files"] == hashes, "files")
    require(manifest["status"] == "complete" and not manifest["missing"]
            and manifest["irOrigin"] == "parser", "completion")
    span = manifest["requested"]
    require(1 <= span["start"] <= span["end"] <= manifest["pageCount"], "request")
    require(progress["done"] == [span] and not any(progress[k] for k in
            ("pending", "partial", "blocked", "unresolved", "next")), "progress")

    units = index(data["sourceMap"], "unitId")
    facts = index(data["facts"], "factId")
    questions = index(data["checks"], "questionId")
    findings = index(data["diagnostics"], "findingId")
    witnesses = index(data["witnesses"], "witnessId")
    runs = validate_runs(data)
    require(progress["units"] == dict.fromkeys(units, "done"), "units")
    model = load(MODEL)
    require(model == read_json(ROOT / "ir/A/main.json"), "stale IR")
    require(model["edition"] == manifest["edition"], "edition")
    rules = index(model["rules"], "id")
    names = index(data["facts"], "name")
    require(model["facts"] == {n: f["definition"] for n, f in names.items()}, "dictionary")

    for uid, unit in units.items():
        pages = unit["pages"]
        require(span["start"] <= pages["start"] <= pages["end"] <= span["end"], "pages")
        require(bool(unit["ruleIds"]) != bool(unit["excludedReason"]), "mapping")
        require(set(unit["ruleIds"]) <= rules.keys() and unit["interpretationIds"] == ["A"],
                "rule links")
        require(set(unit["factIds"]) <= facts.keys(), "fact links")
    for fid, fact in facts.items():
        require(set(fact["unitIds"]) == {u for u in units if fid in units[u]["factIds"]},
                "fact sources")
    for rid, rule in rules.items():
        anchors = set(re.findall(r"\bS[0-9]+\b", rule["source"]))
        require(anchors and anchors == {u for u in units if rid in units[u]["ruleIds"]},
                "rule sources")

    report = (ROOT / "report.md").read_text(encoding="utf-8")
    for table in (units, rules, questions, findings, witnesses):
        for key in table:
            require(re.search(rf"\b{re.escape(key)}\b", report, re.ASCII), "report " + key)
    for q in questions.values():
        require(q["model"] == "A/main" and q["interpretationId"] == "A", "model")
        require(set(q["unitIds"] + q["constraintUnitIds"]) <= units.keys(), "question units")
    linked = set()
    for d in findings.values():
        qid = d["questionId"]
        require(qid in questions and questions[qid]["interpretationId"] == d["interpretationId"],
                "finding question")
        require(set(d["unitIds"]) <= units.keys() and set(d["ruleIds"]) <= rules.keys(),
                "finding sources")
        if d["verification"] == "COUNTEREXAMPLE":
            require(d["evidenceIds"] and runs[qid]["status"] == "ENUMERATED", "evidence")
        for wid in d["evidenceIds"]:
            require(wid in witnesses and witnesses[wid]["questionId"] == qid, "witness")
            # Both sides of this fixture's conflict must be attributed.
            fired = set(witnesses[wid]["active"])
            require(set(d["ruleIds"]) == fired, "evidence rules")
            sources = {uid for uid, unit in units.items() if fired.intersection(unit["ruleIds"])}
            require(set(d["unitIds"]) == sources == set(questions[qid]["unitIds"]),
                    "evidence units")
            linked.add(wid)
    require(linked == witnesses.keys(), "orphan")
    for w in witnesses.values():
        require(w["input"].keys() == model["facts"].keys(), "assignment")
        require(w["before"] == observations(model, w["input"]), "outputs")
        fired = {r for group in w["before"].values() for r in group}
        require(set(w["active"]) == fired and set(w["excluded"]) == rules.keys() - fired,
                "activation")
        require(w["command"] == runs[w["questionId"]]["command"], "command")


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schema = read_json(Path("schema/bundle.schema.json"))
        Draft202012Validator.check_schema(schema)
        cls.validator = Draft202012Validator(schema, format_checker=FormatChecker())

    def test_complete(self):
        validate_reference(read_bundle(), self.validator)
        schema = read_json(Path("schema/ir.schema.json"))
        Draft202012Validator(schema).validate(load(MODEL))
        for f in ROOT.rglob("*"):
            if f.is_file() and f.name != "source-map.jsonl":
                text = f.read_text(encoding="utf-8")
                self.assertEqual(normalize("NFC", text), text)

    def test_rejections(self):
        for label, path, value, reason in read_json(FIXTURES / "invalid.json"):
            with self.subTest(label=label):
                data = read_bundle()
                parent = data
                *parts, field = path.split("/")
                for part in parts:
                    parent = parent[int(part)] if isinstance(parent, list) else parent[part]
                if value is None:
                    del parent[field]
                else:
                    parent[field] = value
                with self.assertRaisesRegex(ValueError, reason):
                    validate_reference(data, self.validator)

    def test_not_run_is_not_zero(self):
        data = read_bundle()
        data["diagnostics"] = []
        row = data["run"]["checks"][0]
        row["findingCount"] = 0
        self.validator.validate(data)
        validate_runs(data)
        row.update(status="NOT_RUN", command=None, exitCode=None, attempted=0,
                   allowed=0, stopReason="도구 없음")
        self.assertFalse(self.validator.is_valid(data))
        with self.assertRaises(ValueError):
            validate_runs(data)
        row["findingCount"] = None
        self.validator.validate(data)
        validate_runs(data)

    def test_replay_and_hypothesis(self):
        data = read_bundle()
        model = load(MODEL)
        result = check(model)
        w, = data["witnesses"]
        d, = data["diagnostics"]
        q, = data["checks"]
        run, = data["run"]["checks"]
        self.assertEqual(result["status"], run["status"])
        self.assertEqual(result["cases"], run["allowed"])
        self.assertEqual(result["firstWitness"], {
            d["code"] + " " + q["observe"][0]: {"input": w["input"], "outputs": w["before"]}})
        fixed = parse(MODEL.read_text(encoding="utf-8").replace("접수 | -", "접수 | 철회"))
        self.assertEqual(observations(fixed, w["input"]), w["after"])
        self.assertEqual(check(fixed), dict(status="ENUMERATED", cases=4,
                                            firstWitness={}, unreachable=[]))

    def test_p03_gap_domain(self):
        result = check(load("examples/amend.egl"), target="출원/출원인/명세서등보정")
        self.assertEqual(result["cases"], 32)
        self.assertEqual(set(result["firstWitness"]), {"unobserved"})
        self.assertIs(result["firstWitness"]["unobserved"]["input"]["보정검토"], False)
        question, = read_json(Path("examples/amend.checks.json"))
        scoped = check(load("examples/amend.egl"), question=question)
        self.assertEqual((scoped["requiredCases"], scoped["outsideCases"]), (8, 24))
        self.assertEqual(scoped["firstWitness"], {})

    def test_notice_deletion(self):
        result = check(load("examples/notice.egl"), load("examples/notice-mutant.egl"))
        self.assertEqual(result["cases"], 512)
        key = "출원/심사관/동일사유재통지/재량"
        for kind, before, after in (("effect", ["N3"], []), ("basisOnly", ["N1", "N3"], ["N1"])):
            hit = result["firstWitness"][kind]
            self.assertEqual(hit["before"], {key: before})
            self.assertEqual(hit["after"], {key: after} if after else {})
