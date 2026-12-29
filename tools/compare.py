"""Compare EGL decisions on one common domain. Never modify source files."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

if __package__:
    from .egl import load, observations, unique_keys, MODES
    from .egl_checks import LIMIT, assignments, canonical
    from .witness import explain
else:
    from egl import load, observations, unique_keys, MODES
    from egl_checks import LIMIT, assignments, canonical
    from witness import explain


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)


def mutate(original, edits):
    """Apply ordered edits to an isolated IR copy, including deletion of the last rule."""
    if not isinstance(edits, list) or not edits:
        raise ValueError("변경 목록 필요")
    model = deepcopy(original)
    rules = {r["id"]: r for r in model["rules"]}
    fields = {"delete": set(), "dropCondition": {"fact"}, "moveException": {"to"},
              "toggle": set(), "mode": {"value"}}
    for edit in edits:
        if not isinstance(edit, dict) or not all(isinstance(v, str) for v in edit.values()):
            raise ValueError("변경 항목 형식 오류")
        op, rid = edit.get("op"), edit.get("rule")
        if op not in fields or edit.keys() != fields[op] | {"op", "rule"} or rid not in rules:
            raise ValueError(f"변경 대상 또는 연산 오류 {rid} {op}")
        rule = rules[rid]
        guard = rule["when"]
        if op == "delete":
            del rules[rid]
        elif op == "mode":
            mode = edit["value"]
            if mode not in MODES or mode == rule["mode"]:
                raise ValueError("변경 양태 오류")
            if mode == "필요" and rule["action"] not in model["facts"]:
                raise ValueError("필요 요건 사실 미선언")
            rule["mode"] = mode
        elif op == "moveException":
            dest = rules.get(edit["to"])
            if dest is None or dest["unless"] is not None or rule["unless"] is None:
                raise ValueError("단서 이동 오류")
            dest["unless"], rule["unless"] = rule["unless"], None
        else:
            if not isinstance(guard, dict) or "NOT" in guard:
                raise ValueError("최상위 ALL 또는 ANY 필요")
            operator, args = next(iter(guard.items()))
            if op == "toggle":
                rule["when"] = {"ANY" if operator == "ALL" else "ALL": args}
            else:
                if args.count(edit["fact"]) != 1:
                    raise ValueError("삭제할 직접 조건이 하나여야 함")
                args.remove(edit["fact"])
                if len(args) == 1:
                    rule["when"] = args[0]
    model["rules"] = list(rules.values())
    return model


def basis_ids(model, mapping):
    anchors = {r["id"]: r["source"] for r in model["rules"]}
    if mapping is None:
        return anchors
    if (not isinstance(mapping, dict) or mapping.keys() != anchors.keys()
            or any(not isinstance(v, str) or not v.strip() for v in mapping.values())):
        raise ValueError("전후 모든 규칙의 안정 근거 ID 필요")
    return mapping


def project(outputs, basis):
    conclusions, grounds = set(), set()
    for key, ids in outputs.items():
        scope, actor, action, mode = key.split("/")
        conclusions.add((scope, action))
        grounds.update((scope, action, basis[rid]) for rid in ids)
    return {"O1": conclusions, "O2": set(outputs), "O4": grounds}


def delta(left, right):
    return {"removed": sorted(left - right), "added": sorted(right - left)}


def changes(before, after, bases):
    old, new = project(before, bases[0]), project(after, bases[1])
    result = {k: delta(old[k], new[k]) for k in old if old[k] != new[k]}
    # The set of grounds can stay constant while their attribution is swapped.
    shared = before.keys() & after.keys()
    links = [{(key, basis[rid]) for key in shared for rid in outputs[key]}
             for outputs, basis in zip((before, after), bases)]
    if links[0] != links[1]:
        result.setdefault("O4", delta(old["O4"], new["O4"]))["attribution"] = delta(*links)
    if "O2" in result:
        result["effect"] = result["O2"]
    elif "O4" in result:
        result["basisOnly"] = result["O4"]
    return result


def compare(before, after, *, at, basis=None, summarize=True):
    if not isinstance(at, str) or not at.strip():
        raise ValueError("공통 판단 시점 필요")
    if basis is not None and (not isinstance(basis, dict) or set(basis) != {"before", "after"}
                              or any(not isinstance(v, dict) for v in basis.values())):
        raise ValueError("before/after 근거 대응표 필요")
    bases = [basis_ids(model, basis[side] if basis else None)
             for model, side in [(before, "before"), (after, "after")]]
    fingerprints = [hashlib.sha256(json.dumps(model, sort_keys=True).encode()).hexdigest()
                    for model in (before, after)]
    context = {"modelHashes": fingerprints, "at": at, "editions": [before["edition"], after["edition"]],
               "facts": before["facts"], "constraints": before["constraints"],
               "basis": dict(zip(("before", "after"), bases))}
    report = {"context": context, "O3": "NOT_FORMALIZED"}

    def unsupported(reason):
        return dict(report, status="UNKNOWN", reason=reason)

    if before["facts"] != after["facts"]:
        return unsupported("사실명 또는 정의 불일치")
    if set(map(canonical, before["constraints"])) != set(map(canonical, after["constraints"])):
        return unsupported("공통 배경 제약 불일치")
    if len(before["facts"]) > LIMIT:
        return unsupported("14개 사실 한도")
    counts = dict.fromkeys(("O1", "O2", "O4", "effect", "basisOnly"), 0)
    first = {}
    domain = []
    for case in assignments(before):
        left, right = observations(before, case), observations(after, case)
        diffs = changes(left, right, bases)
        # Compare against the first delta in each category while enumerating.
        # Earlier cases necessarily lack any category first encountered later.
        for kind, difference in diffs.items():
            counts[kind] += 1
            if kind not in first:
                first[kind] = {"input": case, "before": left, "after": right, "delta": difference}
        same = {k for k, change in diffs.items() if change == first[k]["delta"]} if summarize else set()
        domain.append((case, same))
    if not domain:
        return unsupported("배경 제약 모순")
    explanations = {}
    if summarize:
        for kind, witness in first.items():
            # Materialize the predicate from the complete table, not partial evaluation.
            outcomes = ((case, kind in same) for case, same in domain)
            explanations[kind] = explain(witness["input"], outcomes)
    return dict(report, status="ENUMERATED", cases=len(domain),
                excluded=2 ** len(before["facts"]) - len(domain), counts=counts,
                firstWitness=first, explanations=explanations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after", nargs="?")
    parser.add_argument("--mutate", help="JSON edit array instead of a second EGL file")
    parser.add_argument("--at", required=True, help="shared decision time")
    parser.add_argument("--basis", help="JSON stable ground IDs by side and rule ID")
    parser.add_argument("--full", action="store_true", help="skip explanation reduction")
    parser.add_argument("--replay", help="verify a saved JSON report against current inputs")
    args = parser.parse_args()
    if (args.after is None) == (args.mutate is None):
        parser.error("비교 EGL 또는 --mutate 중 하나만 지정하세요")
    before = load(args.before)
    edits = read(args.mutate) if args.mutate is not None else None
    after = load(args.after) if args.after is not None else mutate(before, edits)
    basis = read(args.basis) if args.basis is not None else None
    if args.basis is not None and basis is None:
        raise ValueError("근거 대응표가 비어 있음")
    report = compare(before, after, at=args.at, summarize=not args.full, basis=basis)
    report["edits"] = edits
    if args.replay is not None:
        if report["status"] != "ENUMERATED":
            raise ValueError("열거되지 않은 결과는 재생할 수 없음")
        expected = read(args.replay)
        if json.dumps(report, sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError("재실행 결과 불일치")
        report = {"status": "REPLAYED", "cases": report["cases"],
                  "witnesses": list(report["firstWitness"])}
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        print(json.dumps({"status": "FAILED", "reason": str(error)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
