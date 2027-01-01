"""Temporal search against independent small path tables and replay."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import model_bundle
from tools.compiler.procedure import execute
from tools.compiler.semantic import compile_source
from tools.compiler.temporal import search

BASE = Path("examples/compiler")
SOURCE = (BASE/"temporal.egl").read_text()
IR = compile_source(SOURCE)
CASE = json.loads((BASE/"temporal.case.json").read_text())


def normal():
    data = deepcopy(CASE)
    data["facts"].update(우회=False, 재검토=False, 이송=False, 결정일="2026-01-08")
    return data


class Temporal(unittest.TestCase):
    def test_normal_boundary(self):
        result = search(IR, normal())
        self.assertEqual(result["status"], "NORMAL")
        self.assertTrue(result["complete"])
        self.assertEqual((result["depthReached"], result["stateCount"], result["prefixes"]), (2, 3, 3))
        self.assertEqual(result["terminalPaths"], 1)
        self.assertEqual(result["findings"], [])

    def test_table_and_replay(self):
        for bypass, cycle, transfer, late in product((False, True), repeat=4):
            case = normal()
            case["facts"].update(우회=bypass, 재검토=cycle, 이송=transfer)
            if late:
                case["facts"]["결정일"] = "2026-01-09"
            r = search(IR, case)
            expected = {key for key, active in zip(
                ["MISSING_PREDECESSOR", "CYCLE", "DEADLOCK", "LATE"],
                (bypass, cycle, transfer, late)) if active}
            self.assertEqual({f["kind"] for f in r["findings"]}, expected)
            self.assertEqual(r["complete"], not cycle)
            self.assertEqual(r["status"], "VIOLATION" if expected-{"CYCLE"} else "CYCLE" if cycle else "NORMAL")
            for finding, witness in zip(r["findings"], r["witnesses"], strict=True):
                self.assertEqual(finding["witnessId"], witness["witnessId"])
                run = execute(IR, witness["input"])
                self.assertEqual(run["steps"], witness["steps"])
                if finding["kind"] == "CYCLE":
                    self.assertEqual(witness["states"][finding["loopStart"]], run["current"])
                if finding["kind"] == "MISSING_PREDECESSOR":
                    self.assertEqual(witness["input"]["events"], ["결정"])

    def test_cutoffs(self):
        for name, value, reason in (("maxDepth", 1, "DEPTH_LIMIT"), ("maxPrefixes", 2, "PREFIX_LIMIT")):
            case = normal()
            case["temporal"][name] = value
            r = search(IR, case)
            self.assertEqual(r["status"], "NOT_FOUND_WITHIN_LIMIT")
            self.assertFalse(r["complete"])
            self.assertEqual(r["reasons"], [reason])
            self.assertEqual(r["prefixes"], 2)
        case = normal()
        case["temporal"].update(maxDepth=2, maxPrefixes=3)
        self.assertTrue(search(IR, case)["complete"])

    def test_missing_data_and_ambiguity(self):
        for key in ("접수일", "결정일", "우회"):
            case = normal()
            case["facts"][key] = None
            r = search(IR, case)
            self.assertEqual(r["status"], "UNKNOWN")
            self.assertFalse(r["complete"])
        ir = compile_source(SOURCE+"전이 T6 접수 통지 이송대기 | - | S09\n")
        r = search(ir, normal())
        self.assertEqual(r["reasons"], ["AMBIGUOUS 접수 통지"])
        self.assertEqual(r["findings"], [])

    def test_expert_origin(self):
        ir = compile_source(SOURCE.replace("사실 접수일 : 날짜 접수한 날",
            "객체 출원A 출원 | S10\n판단 출원A.접수일 : 날짜 접수한 날 | S11")
            .replace("결정기한 접수일", "결정기한 출원A.접수일"))
        case = normal()
        case["facts"]["출원A.접수일"] = dict(value=case["facts"].pop("접수일"), evidence="가상 기록")
        self.assertEqual(search(ir, case)["status"], "NORMAL")

    def test_date_before_start(self):
        case = normal()
        case["facts"]["결정일"] = "2025-12-31"
        result = search(IR, case)
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertEqual(result["reasons"], ["DATE_BEFORE_START Q2"])

    def test_no_vacuous_success(self):
        ir = compile_source(SOURCE+"제약 우회\n")
        self.assertEqual(search(ir, normal())["status"], "OUTSIDE")
        case = normal()
        case["temporal"]["checks"][0]["event"] = "이송"
        r = search(IR, case)
        self.assertEqual(r["unexercised"], ["Q1"])
        self.assertEqual(r["status"], "NOT_EXERCISED")

    def test_converging_histories(self):
        ir = compile_source(SOURCE.replace("접수 결정 종결 | 우회", "접수 이송 통지완료 | 우회"))
        case = normal()
        case["facts"]["우회"] = True
        result = search(ir, case)
        self.assertEqual(result["witnesses"][0]["input"]["events"], ["이송", "결정"])
        self.assertEqual(result["terminalPaths"], 2)

    def test_bad_queries(self):
        for key, val in (("maxDepth", True), ("maxDepth", 257), ("maxPrefixes", 0),
                         ("checks", [{}]), ("checks", [None])):
            case = normal()
            case["temporal"][key] = val
            with self.assertRaises(ValueError):
                search(IR, case)
        for key, val in (("before", "미선언"), ("event", "미선언"), ("unitId", "X"),
                         ("deadline", "오류"), ("dateFact", "우회"), ("id", "Q1")):
            case = normal()
            case["temporal"]["checks"][int(key in ("deadline", "dateFact", "id"))][key] = val
            with self.assertRaises(ValueError):
                search(IR, case)

    def test_replay_disagreement(self):
        def broken(ir, trace):
            run = execute(ir, trace)
            if trace["events"]:
                run["consumed"] = 0
            return run
        with patch("tools.compiler.temporal.execute", broken), self.assertRaises(ValueError):
            search(IR, CASE)

    def test_bundle(self):
        for case, status in ((normal(), "complete"), (CASE, "partial")):
            manifest, data = model_bundle.generate(SOURCE.encode(), json.dumps(case).encode())
            self.assertEqual(manifest["status"], status)
            with TemporaryDirectory() as folder:
                root = Path(folder)
                for name, content in data.items():
                    (root/name).write_bytes(content)
                self.assertEqual(model_bundle.verify(root), (manifest, data))
                (root/"witnesses.jsonl").write_bytes(b"{}\n")
                with self.assertRaises(ValueError):
                    model_bundle.verify(root)
