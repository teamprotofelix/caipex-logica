"""Differential and replay tests for P11 independent Boolean domains."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from random import Random
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.egl import check, load, observations, parse, truth
from tools.validate_bundle import hashes, snapshot

Q = json.loads(Path("examples/scaling/independent.checks.json").read_bytes())[0]
TARGET = Q["observe"][0]


class Scaling(unittest.TestCase):
    def setUp(self):
        self.model = load("examples/scaling/independent.egl")

    def equivalent(self, model, /, **changes):
        q = Q | changes
        full = check(model, question={k: v for k, v in q.items() if k != "strategy"})
        reduced = check(model, question=q)
        reduced.pop("domain")
        self.assertEqual(reduced, full)

    def test_twenty(self):
        original = deepcopy(self.model)
        result = check(self.model, question=Q)
        plan = result["domain"]
        self.assertEqual((result["cases"], result["requiredCases"], result["outsideCases"]),
                         (589824, 196608, 393216))
        self.assertEqual(plan["questionFacts"], ["D", "A", "E", "B"])
        self.assertEqual((plan["visited"], plan["localAllowed"], plan["multiplier"]), (52, 12, 49152))
        self.assertEqual(result["unreachableReasons"], {"R3": "LOG-003"})
        self.assertEqual(set(result["firstWitness"]), {"LOG-001 " + TARGET, "COM-001 " + TARGET})
        self.assertEqual(plan["replayed"], 2)
        for hit in result["firstWitness"].values():
            case = hit["input"]
            self.assertEqual(case.keys(), self.model["facts"].keys())
            self.assertTrue(all(truth(expr, case) for expr in self.model["constraints"]))
            self.assertEqual(hit["outputs"], observations(self.model, case))
            self.assertIn("R4", hit["outputs"]["별건/담당자/보관/허용"])
        self.assertEqual(original, self.model)
        self.assertEqual(check(self.model)["status"], "UNKNOWN")

    def test_independent_truth_table(self):
        # Hand-coded semantics for the example, independent of the EGL evaluator.
        allowed = required = gap = conflict = 0
        first = {}
        for bits in product((False, True), repeat=20):
            d, a, e, b, x1, x2 = bits[:6]
            if (d and not b) or not (x1 or x2):
                continue
            allowed += 1
            required += d
            must = d and a and not e
            forbidden = d and a and b
            if must and forbidden:
                conflict += 1
                first.setdefault("LOG-001 " + TARGET, bits)
            if d and not must:
                gap += 1
                first.setdefault("COM-001 " + TARGET, bits)
        self.assertEqual((gap, conflict), (147456, 49152))
        result = check(self.model, question=Q)
        self.assertEqual((result["cases"], result["requiredCases"]), (allowed, required))
        self.assertEqual(set(first), set(result["firstWitness"]))
        for key, bits in first.items():
            self.assertEqual(dict(zip(self.model["facts"], bits)), result["firstWitness"][key]["input"])

    def test_differential(self):
        rng = Random(11)
        facts = [f"X{i}" for i in range(7)]
        def expr():
            a, b = rng.sample(facts, 2)
            return rng.choice([a, f"NOT({b})", f"ALL({a},NOT({b}))", f"ANY({a},{b})"])
        for index in range(60):
            lines = ["EGL 0.1 가상"] + [f"사실 {key} 시험" for key in facts]
            lines += ["제약 " + expr() for _ in range(index % 4)]
            for i, mode in enumerate(["의무", "금지", "허용", "권고", "의무"]):
                scope = "건" if i < 3 else "별건"
                lines.append(f"규칙 R{i} {scope} 담당자 | {expr()} | {expr()} | {mode} 기록 | S01")
            with self.subTest(index=index):
                self.equivalent(parse("\n".join(lines)), requiredWhen=expr(),
                                exclusive=[["의무", "허용"]])

    def test_multi_target_and_transitive_constraints(self):
        model = parse("""EGL 0.1 가상
사실 A 수신
사실 B 접수
사실 C 분류
사실 D 배정
사실 E 철회
사실 F 담당
제약 ANY(A,B)
제약 ANY(B,C)
규칙 R1 건 담당자 | A | E | 의무 기록 | S01
규칙 R2 건 담당자 | F | - | 금지 삭제 | S02
""")
        q = Q | dict(observe=[TARGET, "건/담당자/삭제"],
                     exclusive=[[TARGET + "/의무", "건/담당자/삭제/금지"]])
        self.equivalent(model, **q)
        self.assertEqual(check(model, question=q)["domain"]["questionFacts"], list("ABCDEF"))

    def test_unrelated_contradiction(self):
        self.model["constraints"].extend(["X16", {"NOT": ["X16"]}])
        result = check(self.model, question=Q)
        self.assertEqual((result["status"], result["reason"], result["cases"]),
                         ("UNKNOWN", "배경 제약 모순", 0))
        self.assertNotIn("firstWitness", result)

    def test_no_matching_rule(self):
        model = parse("EGL 0.1 가상\n사실 D 대상\n규칙 R 별건 담당자 | D | - | 의무 기록 | S01")
        self.equivalent(model)
        self.equivalent(model, requiredWhen=None)
        self.equivalent(model, requiredWhen="ALL(D,NOT(D))")

    def test_oversized_dependency(self):
        self.model["constraints"].extend({"ANY": [f"X{i:02}", f"X{i+1:02}"]} for i in range(1, 15))
        for connect in (False, True):
            if connect:
                self.model["constraints"].append({"ANY": ["X01", "A"]})
            result = check(self.model, question=Q)
            self.assertEqual(result["status"], "UNKNOWN")
            self.assertIn("14개", result["reason"])
            self.assertNotIn("firstWitness", result)

    def test_work_and_fact_caps(self):
        with patch("tools.domain_scaling.MAX_WORK", 1):
            self.assertIn("작업 한도", check(self.model, question=Q)["reason"])
        self.model["facts"].update({f"Y{i}": "가상" for i in range(237)})
        self.assertIn("256", check(self.model, question=Q)["reason"])

    def test_unobserved_rule_links_components(self):
        rule = self.model["rules"][2]
        rule.update(when={"ALL": ["D", "X01"]}, unless="B")
        self.assertEqual(check(self.model, question=Q)["unreachableReasons"], {"R3": "LOG-003"})
        rule["when"] = {"ANY": [f"X{i:02}" for i in range(1, 16)]}
        self.assertEqual(check(self.model, question=Q)["status"], "UNKNOWN")

    def test_exact_boundary_and_big_counts(self):
        self.model["constraints"] = [{"ANY": [f"X{i:02}" for i in range(1, 15)]}]
        self.model["facts"].update({f"Y{i}": "독립" for i in range(236)})
        result = check(self.model, question=Q)
        self.assertEqual(result["cases"], ((1 << 14) - 1) * (1 << 242))
        self.assertEqual(len(next(iter(result["firstWitness"].values()))["input"]), 256)

    def test_main_contradiction_and_replay_guard(self):
        self.model["constraints"].extend(["D", {"NOT": ["D"]}])
        self.assertEqual(check(self.model, question=Q)["cases"], 0)
        self.model["constraints"] = []
        with patch("tools.domain_scaling.conflict_keys", return_value=[]):
            result = check(self.model, question=Q)
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertIn("재생 실패", result["reason"])
        self.assertNotIn("firstWitness", result)

    def test_cannot_scale_comparison(self):
        with self.assertRaises(ValueError):
            check(self.model, self.model, question=Q)


class ScaledBundle(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(dir=".")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve().relative_to(Path.cwd())
        self.src, self.out = self.root / "input", self.root / "result"
        shutil.copytree("tests/fixtures/review/basic", self.src)
        facts = json.loads((self.src / "facts.json").read_bytes())
        units = list(map(json.loads, (self.src / "source-map.jsonl").read_bytes().splitlines()))
        with (self.src / "models/A/main.egl").open("a", encoding="utf8") as f:
            for i in range(13):
                f.write(f"사실 X{i} 가상\n")
                facts.append(dict(facts[0], factId=f"Y{i}", name=f"X{i}", definition="가상", unitIds=["S01"]))
                units[0]["factIds"].append(f"Y{i}")
        (self.src / "facts.json").write_text(json.dumps(facts))
        (self.src / "source-map.jsonl").write_text("".join(json.dumps(u)+"\n" for u in units))
        questions = json.loads((self.src / "checks.json").read_bytes())
        questions[0]["strategy"] = "independent"
        (self.src / "checks.json").write_text(json.dumps(questions[:2]))

    def command(self, code, *args):
        proc = subprocess.run([sys.executable, "-S", "tools/logica.py", *args],
                              encoding="utf8", capture_output=True, timeout=20)
        self.assertEqual(proc.returncode, code, proc.stderr + proc.stdout)
        return proc.stderr

    def test_replay_and_tampering(self):
        self.command(0, "review", "--input", self.src, "--out", self.out)
        self.command(0, "replay", "--bundle", self.out)
        self.command(0, "pack", "--bundle", self.out, "--out", self.root / "result.zip")
        runs = json.loads((self.out / "run.json").read_bytes())
        q = runs["checks"][0]
        self.assertEqual((q["allowed"], q["domain"]["visited"]), (32768, 30))
        self.assertNotIn("activationSha256", q)
        self.assertIn("실제 부분 할당", (self.out / "report.md").read_text(encoding="utf8"))
        self.assertEqual(len(json.loads((self.out / "witnesses.jsonl").read_bytes())["input"]), 15)
        q["domain"]["visited"] += 1
        (self.out / "run.json").write_text(json.dumps(runs))
        path = self.out / "manifest.json"
        data = json.loads(path.read_bytes())
        data["files"] = hashes(snapshot(self.out, bundle=True))
        path.write_text(json.dumps(data))
        self.assertIn("독립 탐색 재현 불일치", self.command(2, "validate", "--bundle", self.out))

    def test_large_coupling_blocks_completion(self):
        with (self.src / "models/A/main.egl").open("a", encoding="utf8") as f:
            f.write("제약 ANY(접수," + ",".join(f"X{i}" for i in range(13)) + ")\n")
        self.command(3, "review", "--input", self.src, "--out", self.out)
        self.command(3, "replay", "--bundle", self.out)
        q = json.loads((self.out / "run.json").read_bytes())["checks"][0]
        self.assertEqual((q["status"], q["findingCount"]), ("UNKNOWN", None))
