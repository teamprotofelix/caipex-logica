"""P15 evidence review. Map independently annotated P14 units to language requirements."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

if __package__:
    from . import egl_baseline as baseline, egl_checks
else:
    import egl_baseline as baseline
    import egl_checks

bundle = baseline.bundle
SCHEMA = json.loads((bundle.ROOT / "schema/egl-gap-map.schema.json").read_bytes())
# Priority is for triage, not a legal conclusion. Source order breaks ties.
REASONS = {
    "RULE": ("직접 표현", "현행 규칙", "유지", 3),
    "EXPAND": ("수동 전개", "유한 요건 전개", "P18", 2),
    "READINGS": ("해석 경합", "해석별 판단 차이", "원문 검토", 1),
    "EXPECTED": ("해석 경합", "예상 사건 불일치", "사례 검토", 1),
    "TRANSLATION": ("직접 표현", "번역 수정 필요", "번역 수정", 1),
    "DATE": ("미지원", "날짜 연산", "P19", 1),
    "VARIABLE_SET": ("미지원", "가변 집합", "P18", 1),
    "PROCEDURE": ("미지원", "절차 전이", "P26", 1),
    "UNREAD": ("판독 보류", "원문 확인 필요", "재판독", 1),
    "MISSING": ("판독 보류", "자료 미제공", "자료 확보", 1),
}


def controls():
    """Keep synthetic checks outside the document denominator."""
    prefix = "EGL 0.1 가상\n사실 갑 첫 첨부\n사실 을 둘째 첨부\n규칙 R 건 직원 | "
    suffix = " | - | 의무 확인 | S01"
    reference = [False, False, False, True]  # Both attachments required, FF/FT/TF/TT
    results = []
    for expr, kind in (("ALL(갑,을)", "EXPAND"), ("ANY(갑,을)", "TRANSLATION")):
        model = baseline.egl.parse(prefix + expr + suffix)
        outputs = [bool(baseline.egl.observations(model, case)) for case in egl_checks.assignments(model)]
        differences = [i for i, pair in enumerate(zip(outputs, reference)) if pair[0] != pair[1]]
        results.append(dict(reason=kind, cases=len(outputs), different=differences))
    try:
        baseline.egl.parse("EGL 0.1 가상\n사실 접수일 날짜\n규칙 R 건 직원 | 접수일 >= 20260401" + suffix)
    except ValueError as error:
        rejected = "SYN-003" in str(error)
    else:
        rejected = False
    results.append(dict(reason="DATE", rejected=rejected))
    if (any(r["cases"] != 4 for r in results[:2]) or results[0]["different"]
            or results[1]["different"] != [1, 2] or not rejected):
        raise ValueError("가상 대조군 변경")
    return results


def classify(samples, annotations):
    bundle.schema_check(bundle.Draft202012Validator(baseline.SCHEMA), samples)
    bundle.schema_check(bundle.Draft202012Validator(SCHEMA), annotations)
    items = samples["samples"]
    if len({s["id"] for s in items}) != len(items):
        raise ValueError("표본 중복")
    expected = {(s["id"], u) for s in items for u in s["location"]["unitIds"] or [None]}
    evidence = {(r["sample"], r["unit"]): r for r in annotations["units"]}
    if expected != evidence.keys() or len(evidence) != len(annotations["units"]):
        raise ValueError("단위 누락·중복 또는 미등록 근거")
    rows, summaries = [], []
    for sample in items:
        sid = sample["id"]
        measured = baseline.measure(sample)
        group = []
        for uid in sample["location"]["unitIds"] or [None]:
            reason = evidence[sid, uid]["reason"]
            if ((sample["reading"] == "missing") != (reason == "MISSING")
                    or (sample["reading"] == "held" and reason != "UNREAD")
                    or not evidence[sid, uid]["note"].strip()):
                raise ValueError("판독 상태 또는 근거 오류")
            category, basis, action, priority = REASONS[reason]
            group.append(dict(sample=sid, unit=uid, category=category, reason=reason, basis=basis,
                              action=action, priority=priority))
        rows.extend(group)
        primary = min(group, key=lambda u: u["priority"])
        summaries.append(dict(id=sid, primary=primary["category"], reason=primary["reason"],
                              unit=primary["unit"], execution=measured["status"], matches=measured["matches"]))
    return dict(version="P15", samples=summaries, units=rows,
                sampleCounts=dict(Counter(s["primary"] for s in summaries)),
                unitCounts=dict(Counter(r["category"] for r in rows if r["unit"] is not None)),
                unnumbered=sum(r["unit"] is None for r in rows), controls=controls())


def render(report):
    lines = ["# EGL 0.1 표현 한계 검토", "",
             "원문 검토자가 제공한 근거를 기준으로 분류했다. 실행 상태는 P14 재검사 결과다.", "",
             "## 표본별 대표 분류", "", "| ID | 분류 | 근거 | 실행 |", "|---|---|---|---|"]
    for s in report["samples"]:
        lines.append(f"| {s['id']} | {s['primary']} | {s['unit'] or '표본'} · {s['reason']} | {s['execution']} |")
    lines.extend(["", "## 단위별 근거와 후속 작업", "",
                  "| 표본 | 단위 | 분류 | 근거 | 조치 | 우선순위 |", "|---|---|---|---|---|---|"])
    for r in sorted(report["units"], key=lambda u: u["priority"]):
        lines.append(f"| {r['sample']} | {r['unit'] or '표본'} | {r['category']} | {r['basis']} "
                     f"| {r['action']} | {r['priority']} |")
    lines.extend(["", "## 별도 가상 대조군", "",
                  "두 첨부를 모두 요구한 4개 사건에서 ALL은 기대표와 일치했다. ANY로 오역하면 2건이 달라졌다.",
                  "날짜 비교식은 현행 문법에서 거부됐다. 외부에서 계산한 참·거짓 입력은 가능하다."])
    return "\n".join(lines) + "\n"


def run(samples, gaps, out):
    source = bundle.checked_path(samples)
    path = bundle.checked_path(gaps)
    dest = bundle.checked_path(out)
    if not source.is_file() or not path.is_file() or dest.exists():
        raise ValueError("입력 파일과 새 출력 경로 필요")
    raw = source.read_bytes()
    data = baseline.batches.read(path)
    if not isinstance(data, dict) or data.get("samplesSha256") != hashlib.sha256(raw).hexdigest():
        raise ValueError("표본 변경 후 근거 재검토 필요")
    report = classify(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=baseline.egl.unique_keys), data)
    report["samplesSha256"] = data["samplesSha256"]
    dest.mkdir(mode=0o700, parents=True)
    (dest / "gap-map.json").write_bytes(bundle.encode(report))
    (dest / "gap-map.md").write_text(render(report), encoding="utf8")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("samples", "gaps", "out"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    try:
        report = run(args.samples, args.gaps, args.out)
    except (ValueError, OSError, KeyError, RecursionError):
        print("표본 해시, 근거, 단위 누락·중복, 입력 및 출력 경로를 확인하세요.", file=sys.stderr)
        return 2
    print(json.dumps(report["sampleCounts"], ensure_ascii=False))
    complete = all(s["execution"] == "PASS" for s in report["samples"])
    return 0 if complete and all(u["priority"] > 1 for u in report["units"]) else 3


if __name__ == "__main__":
    sys.exit(main())
