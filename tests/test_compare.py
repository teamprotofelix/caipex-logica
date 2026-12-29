"""P04 mutation controls, independently checked witnesses and report replay."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools.compare import compare, mutate, read
from tools.egl import check, load, observations, parse
from tools.egl_checks import assignments
from tools.witness import explain

FIX = Path("tests/fixtures/mutations")
NOTICE = Path("examples/notice.egl")
DELETED = Path("examples/notice-mutant.egl")


def run_cli(*args):
    return subprocess.run([sys.executable, "tools/compare.py", *args, "--at", "재심사"],
                          capture_output=True, encoding="utf-8")


class Comparison(unittest.TestCase):
    def setUp(self):
        self.base = load(FIX / "base.egl")
        self.duplicate = load(FIX / "duplicate.egl")

    def test_notice_legacy_witnesses(self):
        before, after = load(NOTICE), load(DELETED)
        legacy = check(before, after)
        result = compare(before, after, at="재심사")
        self.assertEqual(result["cases"], 512)
        self.assertEqual(result["counts"], dict(O1=15, O2=15, O4=16, effect=15, basisOnly=1))
        self.assertEqual(result["O3"], "NOT_FORMALIZED")
        for kind, old in legacy["firstWitness"].items():
            witness = result["firstWitness"][kind]
            self.assertEqual({k: witness[k] for k in old}, old)
        for witness in result["firstWitness"].values():
            self.assertEqual(witness["before"], observations(before, witness["input"]))
            self.assertEqual(witness["after"], observations(after, witness["input"]))

    def test_all_completions_and_minimality(self):
        before, after = load(NOTICE), load(DELETED)
        result = compare(before, after, at="재심사")
        for kind in ("effect", "basisOnly"):
            def preserved(case):
                left, right = observations(before, case), observations(after, case)
                if kind == "effect":
                    return left.keys() != right.keys()
                return left.keys() == right.keys() and left != right

            summary = result["explanations"][kind]
            fixed = summary["input"]
            cases = list(assignments(before, fixed))
            self.assertEqual(len(cases), 8 if kind == "effect" else 1)
            self.assertEqual(summary["allowedCompletions"], len(cases))
            self.assertTrue(all(map(preserved, cases)))
            for fact in fixed:
                smaller = {k: v for k, v in fixed.items() if k != fact}
                self.assertFalse(all(map(preserved, assignments(before, smaller))))

    def test_full_only(self):
        result = compare(load(NOTICE), load(DELETED), at="재심사", summarize=False)
        self.assertEqual(result["explanations"], {})
        self.assertEqual(len(result["firstWitness"]["effect"]["input"]), 9)

    def test_identity(self):
        result = compare(self.base, self.base, at="접수 검토")
        self.assertEqual((result["cases"], result["excluded"]), (6, 2))
        self.assertFalse(any(result["counts"].values()))
        self.assertFalse(result["firstWitness"])

    def test_duplicate_deletions(self):
        for file in ("delete1", "delete2", "delete_both"):
            new = mutate(self.duplicate, read(FIX / (file + ".json")))
            result = compare(self.duplicate, new, at="결정일")
            counts = result["counts"]
            self.assertEqual(counts["O4"], 1)
            self.assertEqual(counts["basisOnly"], int(file != "delete_both"))
            self.assertEqual(counts["O1"], int(file == "delete_both"))

    def test_mutations_preserve_inputs(self):
        original = deepcopy(self.base)
        for op, count in (("toggle", 2), ("move", 2), ("mode", 1), ("drop", 1)):
            with self.subTest(op=op):
                new = mutate(self.base, read(FIX / (op + ".json")))
                self.assertEqual(original, self.base)
                self.assertEqual(original["constraints"], new["constraints"])
                result = compare(self.base, new, at="결정일")
                self.assertEqual(result["counts"]["O2"], count)
                self.assertEqual(result["counts"]["O1"], 0 if op == "mode" else count)
                hit = result["firstWitness"]["effect"]
                self.assertEqual(observations(new, hit["input"]), hit["after"])

    def test_actor_only(self):
        other = deepcopy(self.base)
        other["rules"][0]["actor"] = "대리인"
        counts = compare(self.base, other, at="결정일")["counts"]
        self.assertEqual((counts["O1"], counts["O2"]), (0, 1))

    def test_renumbering_and_explicit_basis(self):
        other = deepcopy(self.duplicate)
        other["rules"][0]["id"] = "X"
        self.assertFalse(any(compare(self.duplicate, other, at="결정일")["counts"].values()))
        other["rules"][0]["source"] = "S09"
        mapping = {"before": {"R1": "근거1", "R2": "근거2"},
                   "after": {"X": "근거1", "R2": "근거2"}}
        self.assertFalse(any(compare(self.duplicate, other, at="결정일", basis=mapping)["counts"].values()))
        del mapping["after"]["X"]
        with self.assertRaises(ValueError):
            compare(self.duplicate, other, at="결정일", basis=mapping)

    def test_ground_swap_between_actors(self):
        self.duplicate["rules"][1]["actor"] = "다른담당자"
        other = deepcopy(self.duplicate)
        other["rules"][0]["source"], other["rules"][1]["source"] = "S02", "S01"
        result = compare(self.duplicate, other, at="결정일")
        self.assertEqual(result["counts"]["basisOnly"], 1)
        self.assertEqual(result["counts"]["O2"], 0)
        self.assertIn("attribution", result["firstWitness"]["O4"]["delta"])

    def test_same_basis_not_independent(self):
        self.duplicate["rules"][1]["source"] = "S01"
        other = mutate(self.duplicate, read(FIX / "delete1.json"))
        self.assertFalse(any(compare(self.duplicate, other, at="결정일")["counts"].values()))

    def test_invalid_mutations(self):
        for row in ({"op": "delete", "rule": "X"}, {"op": "toggle", "rule": "R2"},
                    {"op": "dropCondition", "rule": "R1", "fact": "철회"},
                    {"op": "moveException", "rule": "R2", "to": "R1"},
                    {"op": "mode", "rule": "R2", "value": "필요"},
                    {"op": "delete", "rule": "R1", "unexpected": "x"}):
            with self.subTest(row=row), self.assertRaises(ValueError):
                mutate(self.base, [row])

    def test_unknown_domains(self):
        text = (FIX / "base.egl").read_text(encoding="utf-8")
        impossible = parse(text + "제약 ALL(접수,NOT(접수))")
        large = parse(text + "".join(f"사실 X{i} 추가\n" for i in range(12)))
        for before, after in ((self.base, self.duplicate), (self.base, parse(text + "제약 접수")),
                              (impossible, impossible), (large, large)):
            result = compare(before, after, at="가상")
            self.assertEqual(result["status"], "UNKNOWN")
            self.assertNotIn("counts", result)

    def test_empty_explanation_and_invalid_replay(self):
        first = {"A": True}
        result = explain(first, [(first, True), ({"A": False}, True)])
        self.assertEqual(result["input"], {})
        with self.assertRaises(ValueError):
            explain(first, [(first, False)])

    def test_replay_and_reject_modified_evidence(self):
        args = (FIX / "base.egl", "--mutate", FIX / "drop.json")
        raw = run_cli(*args)
        self.assertEqual(raw.returncode, 0, raw.stderr)
        with TemporaryDirectory() as directory:
            file = Path(directory, "result.json")
            file.write_text(raw.stdout, encoding="utf-8")
            replay = run_cli(*args, "--replay", file)
            self.assertEqual(json.loads(replay.stdout)["status"], "REPLAYED")
            changed = json.loads(raw.stdout)
            changed["firstWitness"]["effect"]["input"]["접수"] = 1
            file.write_text(json.dumps(changed), encoding="utf-8")
            failed = run_cli(*args, "--replay", file)
            self.assertEqual(failed.returncode, 2)
            self.assertEqual(json.loads(failed.stderr)["status"], "FAILED")
