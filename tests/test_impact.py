"""Cross-chapter edits compared with a fresh, unsliced reference run."""
from pathlib import Path
import unittest
from tools import impact


def corpus():
    parts = ["EGL 0.2 가상"]
    for i in range(1, 113):
        parts.append(f"# 구간 B{i:03}")
        if i == 1:
            parts.extend(["사실 접수 신청 접수", "사실 철회 신청 철회",
                          "규칙 R1 사건 갑 | 접수 | 철회 | 의무 통지 | S1"])
        elif i == 112:
            parts.append("규칙 R112 사건 갑 | 철회 | - | 금지 통지 | S112")
        else:
            if i == 2:
                parts.append("사실 보관 기록 보관")
            if i == 3:
                parts.append("# 별칭 수령 접수")
            parts.append(f"규칙 R{i} 사건 갑 | 보관 | - | 의무 처리{i} | S{i}")
    return "\n".join(parts)+"\n"


def marked(name):
    header, *lines = Path(f"examples/compiler/{name}.egl").read_text().splitlines()
    return header + "\n" + "".join(f"# 구간 B{i}\n{line}\n" for i, line in enumerate(lines, 1))


class Impact(unittest.TestCase):
    def compare(self, old, new):
        result = impact.compare(old.encode(), new.encode())
        self.assertEqual(result["verification"], impact.check_typed(impact.compile_source(new)))
        return result

    def test_distant(self):
        old = corpus()
        new = old.replace("| 철회 | 의무", "| - | 의무")
        r = self.compare(old, new)
        self.assertEqual(r["checkedRules"], ["R1", "R112", "R3"])
        self.assertEqual(len(r["reusedRules"]), 109)
        self.assertEqual(r["replayed"], ["LOG-001 사건/갑/통지"])
        self.assertEqual(self.compare(new, old)["replayed"], [])

    def test_delete_definition(self):
        old = corpus()
        new = old.replace("사실 접수 신청 접수\n", "")
        with self.assertRaises(ValueError) as exc:
            impact.compile_source(new)
        r = impact.compare(old.encode(), new.encode())
        self.assertEqual(r["status"], "NOT_RUN")
        self.assertEqual(r["reason"], str(exc.exception))
        self.assertIn("B112", r["affected"])
        self.assertEqual(len(r["reviewTargets"]), 112)
        self.assertIsNone(r["verification"])

    def test_delete_unused(self):
        old = corpus().replace("# 구간 B001", "# 구간 B001\n사실 추가 추가 조건")
        self.assertEqual(self.compare(old, corpus())["mode"], "FULL")

    def test_alias(self):
        old = corpus()
        r = self.compare(old, old.replace("수령 접수", "수령 보관"))
        self.assertTrue({"B001", "B002", "B003", "B112"} <= set(r["affected"]))
        self.assertEqual({e["name"] for e in r["edges"] if e["kind"] == "alias"},
                         {"수령 → 보관", "수령 → 접수"})
        bad = self.compare(old, old.replace("수령 접수", "수령 미정"))
        self.assertEqual(bad["status"], "UNKNOWN")

    def test_delete_section_and_keep_other_witness(self):
        old = corpus().replace("| 철회 | 의무", "| - | 의무")
        new = old[:old.index("# 구간 B040")] + old[old.index("# 구간 B041"):]
        r = self.compare(old, new)
        self.assertEqual(r["removed"], ["B040"])
        self.assertEqual(len(r["replayed"]), 1)
        self.assertNotIn("R40", r["reusedRules"])

    def test_constraint(self):
        old = corpus()
        r = self.compare(old, old + "제약 NOT(철회)\n")
        self.assertEqual(r["mode"], "FULL")
        self.assertEqual(len(r["reviewTargets"]), 112)
        self.assertIn("constraint", {e["kind"] for e in r["edges"]})

    def test_derived_exception_and_modal(self):
        for model, original, replacement, kind in (
                ("derived", "신청을 접수했다", "서면 접수", "derived"),
                ("exceptions", "당사자 동의", "서면 동의", "재예외"),
                ("modalities", "신청 접수", "신청 확인", "예외")):
            old = marked(model)
            r = self.compare(old, old.replace(original, replacement))
            self.assertEqual(r["mode"], "FULL")
            self.assertIn(kind, {e["kind"] for e in r["edges"]})
            self.assertIn("B8" if model == "derived" else "B4", r["affected"])

    def test_unsatisfiable_and_limit(self):
        old = corpus()
        for suffix, status in (("제약 ALL(철회,NOT(철회))", "OUTSIDE"),
                               ("".join(f"사실 추가{i} 추가 조건\n" for i in range(12)), "UNKNOWN")):
            r = self.compare(old, old+suffix)
            self.assertEqual(r["status"], status)
            self.assertEqual(r["checkedRules"], [])
            self.assertEqual(r["reusedRules"], [])

    def test_disconnected_unreachable(self):
        old = corpus().replace("보관 | - | 의무 처리4 ", "보관 | 보관 | 의무 처리4 ")
        new = old.replace("통지 | S1\n", "공개 | S1\n")
        r = self.compare(old, new)
        self.assertIn("R4", r["reusedRules"])
        self.assertEqual(r["verification"]["unreachable"], ["R4"])

    def test_duplicate_marker(self):
        with self.assertRaises(ValueError):
            impact.snapshot((corpus()+"# 구간 B001\n").encode())
