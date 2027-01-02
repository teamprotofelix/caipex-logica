"""Required only in the separate Linux + pinned Z3 job."""
from collections import Counter
from itertools import product
from pathlib import Path
import random
import unittest

from tools import solve, solver_worker

DEMO = Path("examples/compiler/exists.egl").read_bytes()
RULES = ["R1", "R2"]


class Extended(unittest.TestCase):
    def test_differential(self):
        rng = random.Random(2401)
        counts = Counter()
        for i in range(128):
            pick = rng.choice
            def atom():
                if i % 2 and rng.randrange(2):
                    return "수" + pick(["=", ">", ">=", "<", "<="]) + str(rng.randint(-2, 2))
                return pick(["가", "나", "NOT(가)", "NOT(나)"])

            def expr():
                return f"{pick(['ALL', 'ANY'])}({atom()},{atom()})"

            src = f"EGL 0.2 가상{i}\n사실 가 조건1\n사실 나 조건2\n"
            inputs = {"가": [False, True], "나": [False, True]}
            bounds = {}
            if i % 2:
                src += "사실 수 : 정수 개수\n"
                inputs["수"] = range(-2, 3)
                bounds = {"수": [-2, 2]}
            src += f"제약 {expr()}\n규칙 R1 사건 갑 | {expr()} | {atom()} | 의무 통지 | S01\n"
            src += f"규칙 R2 사건 갑 | {expr()} | - | 금지 통지 | S02\n"
            ir = solve.compile_source(src)
            valid, matches = [], []
            for values in product(*inputs.values()):
                case = dict(zip(inputs, values))
                result = solve.evaluate(ir, case)
                if result["status"] == "COMPATIBLE":
                    valid.append(case)
                    if all(result["activation"].values()):
                        matches.append(case)
            expected = "SAT" if matches else ("UNSAT" if valid else "OUTSIDE")
            query = solve.prepare(ir, RULES, bounds, 5000, 512)
            result = solve.certify(ir, query, solver_worker.solve(ir, query))
            self.assertEqual(result["status"], expected, src)
            counts[expected] += 1
            if matches:
                self.assertIn(result["witness"], matches)
                self.assertTrue(result["replay"]["conflicts"])
        self.assertEqual(set(counts), {"SAT", "UNSAT", "OUTSIDE"})
        print("seed 2401", dict(counts))

    def test_process(self):
        record = solve.run(DEMO, RULES, {"일수": [0, 30]})
        self.assertEqual(record["status"], "SAT", record)
        self.assertEqual(record["witness"], {"접수": True, "철회": False, "일수": 7})
        self.assertEqual(record["solverVersion"], "4.13.4")
        self.assertEqual(solve.run(DEMO, RULES, {"일수": [8, 30]})["status"], "UNSAT")
        self.assertEqual(solve.run(DEMO, RULES, {"일수": [7, 7]}, 1)["status"], "UNKNOWN")

    def test_large_boolean(self):
        facts = "".join(f"사실 값{i} 조건\n" for i in range(30))
        src = f"EGL 0.2 가상\n{facts}규칙 R1 사건 갑 | 값29 | 값1 | 의무 통지 | S01\n"
        record = solve.run(src.encode(), ["R1"], {})
        self.assertEqual(record["status"], "SAT", record)
        self.assertEqual(len(record["witness"]), 30)

    def test_auto_fallback(self):
        facts = "".join(f"사실 값{i} 조건\n" for i in range(20))
        guard = "ALL(" + ",".join(f"값{i}" for i in range(20)) + ")"
        src = f"EGL 0.2 가상\n{facts}규칙 R 사건 갑 | {guard} | - | 의무 통지 | S01\n"
        record = solve.run(src.encode(), ["R"], {}, strategy="auto")
        self.assertEqual((record["route"], record["status"]), ("z3", "SAT"))
        self.assertTrue(record["replay"]["activation"]["R"])
