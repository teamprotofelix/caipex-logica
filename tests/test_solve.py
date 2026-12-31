"""Offline solver contract without importing or installing Z3."""
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import solve

DEMO = Path("examples/compiler/exists.egl").read_bytes()
RULES = ["R1", "R2"]
BOUNDS = {"일수": [0, 30]}


class Contract(unittest.TestCase):
    def test_bad_question(self):
        for bounds in ({}, {"일수": [True, 2]}, {"일수": [2, 1]}, {"일수": [0, 1], "접수": [0, 1]}):
            with self.assertRaises(ValueError):
                solve.run(DEMO, RULES, bounds)
        for rules in ([], ["R3"], ["R1", "R1"]):
            with self.assertRaises(ValueError):
                solve.run(DEMO, rules, BOUNDS)
        for limits in ((0, 512), (100, 0)):
            with self.assertRaises(ValueError):
                solve.run(DEMO, RULES, BOUNDS, *limits)

    def test_no_solver(self):
        with patch.object(solve.metadata, "version", side_effect=solve.metadata.PackageNotFoundError):
            result = solve.run(DEMO, RULES, BOUNDS)
        self.assertEqual(result["status"], "NOT_RUN")
        self.assertIn("reason", result)
        self.assertNotIn("witness", result)

    def test_reject_unsupported(self):
        with patch.object(solve, "backend") as backend:
            src = Path("examples/compiler/modalities.egl").read_bytes()
            self.assertEqual(solve.run(src, RULES, {})["status"], "NOT_RUN")
            backend.assert_not_called()

    def test_reject_wrong_witness(self):
        for n in (-1, 6, 8, 31):
            case = {"접수": True, "철회": False, "일수": n}
            with patch.object(solve, "backend", return_value=dict(status="SAT", witness=case)):
                with self.assertRaises(ValueError):
                    solve.run(DEMO, RULES, BOUNDS)
