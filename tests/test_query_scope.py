"""Cross-check partitioned existence queries against independent finite truth tables."""
from itertools import product
from pathlib import Path
import random
import unittest
from unittest.mock import patch

from tools import solve


def model(count, body):
    return ("EGL 0.2 가상\n" + "".join(f"사실 값{i} 조건\n" for i in range(count)) + body).encode()


class Scope(unittest.TestCase):
    def test_independent_truth_tables(self):
        rng = random.Random(4401)
        counts = dict(OUTSIDE=0, UNSAT=0, SAT=0)
        for _ in range(128):
            a, b, c, d = rng.choices(range(4), k=4)
            lo, hi = rng.randint(-4, 4), rng.randint(-4, 4)
            src = model(4, f"""사실 수 : 정수 개수
제약 ANY(값{a},NOT(값{b}))
제약 ALL(값{c},NOT(값{d}))
규칙 R1 사건 갑 | ANY(값0,수>={lo}) | 값1 | 의무 통지 | S01
규칙 R2 사건 갑 | ALL(값2,수<{hi}) | - | 금지 통지 | S02
""")
            # No IR evaluation for the oracle.
            valid, matches = 0, []
            for x in product((False, True), repeat=4):
                for n in range(-3, 4):
                    if (x[a] or not x[b]) and x[c] and not x[d]:
                        valid += 1
                        if (x[0] or n >= lo) and not x[1] and x[2] and n < hi:
                            matches.append(dict({f"값{i}": v for i, v in enumerate(x)}, 수=n))
            expected = "SAT" if matches else "UNSAT" if valid else "OUTSIDE"
            counts[expected] += 1
            for strategy in ("full", "partition", "auto"):
                r = solve.run(src, ["R1", "R2"], {"수": [-3, 3]}, strategy=strategy)
                self.assertEqual(r["status"], expected)
                if matches:
                    self.assertIn(r["witness"], matches)
                    self.assertTrue(r["replay"]["conflicts"])
        self.assertTrue(all(counts.values()))
        print("seed 4401", counts)

    def test_coupled_constraints_and_background(self):
        body = """제약 ANY(값0,값1)
제약 ANY(값1,값2)
제약 NOT(값2)
제약 값3
규칙 R 사건 갑 | 값0 | 값1 | 의무 통지 | S01
"""
        result = solve.run(model(24, body), ["R"], {}, strategy="auto")
        self.assertEqual(result["status"], "UNSAT")
        self.assertEqual(result["scope"]["questionFacts"], ["값0", "값1", "값2"])
        self.assertEqual(result["scope"]["partitionCases"], 10)
        outside = solve.run(model(24, body+"제약 NOT(값3)\n"), ["R"], {}, strategy="auto")
        self.assertEqual(outside["status"], "OUTSIDE")

    def test_combined_witness_and_free_values(self):
        body = """제약 값2
규칙 A 사건 갑 | 값0 | - | 의무 통지 | S01
규칙 B 사건 갑 | 값1 | - | 금지 통지 | S02
"""
        src = model(60, body)
        r = solve.run(src, ["A", "B"], {}, strategy="auto")
        self.assertEqual(r["route"], "partition")
        self.assertEqual(r["scope"]["partitionCases"], 6)
        self.assertEqual(len(r["witness"]), 60)
        self.assertTrue(r["witness"]["값2"])
        self.assertTrue(r["replay"]["conflicts"])
        self.assertEqual(solve.run(src, ["A"], {}, strategy="full")["status"], "UNKNOWN")

    def test_exceptions_and_derivations(self):
        for name, rid, expected in [("derived", "R2", "SAT"), ("exceptions", "R3", "SAT"),
                                    ("modalities", "R1", "SAT")]:
            src = Path(f"examples/compiler/{name}.egl").read_bytes()
            r = solve.run(src, [rid], {}, strategy="partition")
            self.assertEqual(r["status"], expected)
            self.assertTrue(r["replay"]["activation"][rid])
        src = Path("examples/compiler/exceptions.egl").read_bytes()
        self.assertEqual(solve.run(src, ["R1", "R3"], {}, strategy="auto")["status"], "UNSAT")
        src = model(1, "도출 D 사건 판단 참 | 값0 | S01\n규칙 R 사건 갑 | NOT(판단) | - | 의무 통지 | S01\n")
        self.assertEqual(solve.run(src, ["R"], {}, strategy="auto")["status"], "UNKNOWN")

    def test_limits_and_missing_backend(self):
        guard = "ALL(" + ",".join(f"값{i}" for i in range(17)) + ")"
        src = model(17, f"규칙 R 사건 갑 | {guard} | - | 의무 통지 | S01\n")
        with patch.object(solve.metadata, "version", side_effect=solve.metadata.PackageNotFoundError):
            r = solve.run(src, ["R"], {}, strategy="auto")
            self.assertEqual((r["route"], r["status"]), ("z3", "NOT_RUN"))
        with patch.object(solve.query_scope, "monotonic", side_effect=[0, 1]):
            r = solve.run(model(1, "규칙 R 사건 갑 | 값0 | - | 의무 통지 | S01\n"),
                          ["R"], {}, timeout=1, strategy="auto")
            self.assertEqual((r["status"], r["reason"]), ("UNKNOWN", "timeout"))
