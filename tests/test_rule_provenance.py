"""P41 provenance is reconstructed from the same model and designated case."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import typed_bundle
from tools.validate_bundle import encode, hashes, typed_snapshot


def generate(name, case=None, replace=None):
    inputs = typed_snapshot(Path("tests/fixtures/typed") / name)
    meta = json.loads(inputs.pop("typed.json"))
    if case:
        inputs["case.json"] = encode(json.loads(inputs["case.json"]) | case)
    if replace:
        if replace[1] == "-":
            inputs["source-map.jsonl"] = b"".join(line for line in inputs["source-map.jsonl"].splitlines(True)
                                                 if json.loads(line)["unitId"] != "S04")
        inputs["model.egl"] = inputs["model.egl"].decode().replace(*replace).encode()
    inputs["typed.json"] = encode(dict(meta, inputs=hashes(inputs)))
    _, data = typed_bundle.generate(inputs, True)
    return json.loads(data["trace.json"]), data


def obs(index, path):
    return index["declarations"][path]["observation"]


class Provenance(unittest.TestCase):
    def test_derivation_and_actual_act(self):
        index, data = generate("derived")
        self.assertEqual(index["byUnit"]["S01"], ["/facts/3", "/acts/0"])
        self.assertIsNone(obs(index, "/acts/0")["value"])
        self.assertIsNone(obs(index, "/rules/1")["active"])
        node = index["nodes"][obs(index, "/rules/0")["when"]]
        self.assertTrue(node["value"])
        self.assertIn(node["inputs"][0], index["byUnit"]["S04"])
        self.assertEqual(json.loads(data["manifest.json"])["status"], "partial")

    def test_opposed_conclusions(self):
        index, _ = generate("derived", replace=("거짓 | NOT(접수)", "거짓 | 접수"))
        self.assertEqual(index["derivationConflicts"], ["DERIVATION 심사대상"])
        for uid in ("S02", "S07"):
            clause = obs(index, index["byUnit"][uid][-1])
            self.assertTrue(clause["active"])
            self.assertEqual(clause["reason"], "상충 도출")
        self.assertIsNone(obs(index, "/rules/0")["active"])

    def test_same_effect_distinct_bases(self):
        normal, _ = generate("exceptions", {"비공개": False})
        restored, _ = generate("exceptions")
        effect = "사건/담당자/공개/의무"
        self.assertEqual(normal["effects"], {effect: ["/rules/0"]})
        self.assertEqual(restored["effects"], {effect: ["/rules/2"]})
        for i in range(2):
            self.assertEqual(obs(restored, f"/exceptions/{i}")["state"], "억제")
            self.assertFalse(obs(restored, f"/rules/{i}")["active"])

    def test_pending_and_unranked(self):
        index, _ = generate("exceptions", {"비공개": None, "동의": False})
        self.assertEqual(obs(index, "/exceptions/0")["state"], "미확정")
        self.assertEqual(obs(index, "/rules/0")["reason"], "예외 적용 미확정")
        self.assertFalse(index["effects"])
        index, _ = generate("exceptions", {"동의": False},
                            ("S04 비공개 사유가 있으면 원칙을 배제한다", "-"))
        self.assertEqual(obs(index, "/exceptions/0")["state"], "우선 근거 없음")

    def test_modal_context(self):
        for target, conflicts in [("상대방B", False), ("증명서", True)]:
            index, _ = generate("modalities", {"기제출": False},
                                ("의무 부작위 제출 증명서", "금지 작위 제출 " + target))
            context = obs(index, "/rules/2")["context"]
            self.assertEqual((context["target"], context["time"]), (target, "접수시"))
            self.assertEqual(bool(index["modalCandidates"]), conflicts)

    def test_replay_rejects_changed_cause(self):
        index, data = generate("exceptions")
        obs(index, "/exceptions/1")["target"] = "/rules/0"
        data["trace.json"] = encode(index)
        with TemporaryDirectory(dir=".") as root:
            for name, content in data.items():
                (Path(root) / name).write_bytes(content)
            with self.assertRaisesRegex(ValueError, "trace.json"):
                typed_bundle.verify(Path(root).relative_to(Path.cwd()))

    def test_outside_is_not_suppression(self):
        index, _ = generate("exceptions", replace=("규칙 R1", "제약 NOT(신청)\n규칙 R1"))
        self.assertEqual(index["caseStatus"], "OUTSIDE")
        self.assertEqual(obs(index, "/exceptions/0")["state"], "미평가")
        self.assertFalse(index["effects"])

    def test_no_or_uncertain_support(self):
        for case, expected in [({"접수": False}, "발동 근거 없음"), ({"접수": None}, "조건 미상")]:
            index, _ = generate("derived", case, ("거짓 | NOT(접수)", "거짓 | 철회"))
            step = obs(index, index["byUnit"]["S02"][-1])
            self.assertEqual(step["reason"], expected)
            self.assertIsNone(step["value"])
