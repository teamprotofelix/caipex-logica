"""Select an edition and compare two EGL models on the same supplied cases."""
import argparse
import json
from pathlib import Path

if __package__:
    from .compiler.deadlines import civil
    from .compiler.migration import digest
    from .compiler.reference import evaluate
    from .compiler.semantic import compile_source
    from .concepts import fields
    from .source_map import read_json, require
else:
    from compiler.deadlines import civil
    from compiler.migration import digest
    from compiler.reference import evaluate
    from compiler.semantic import compile_source
    from concepts import fields
    from source_map import read_json, require


def load_model(raw, ref):
    fields(ref, ("edition", "sha256"))
    require(digest(raw) == ref["sha256"], "EGL 해시 불일치")
    text = raw.decode("utf-8-sig")
    ir = compile_source(text)
    require(ir["edition"] == ref["edition"], "EGL 판본 불일치")
    lines = text.splitlines()
    declarations = {r["id"]: " ".join(lines[r["at"]["line"] - 1].split())
                    for r in ir["rules"]}
    return ir, declarations


def validate_policy(plan):
    require(isinstance(plan, dict) and plan.keys() == {
        "before", "after", "amended", "effective", "dateFact", "source", "transition", "cases"
    }, "개정 계획 필드 오류")
    fields({k: plan[k] for k in ("dateFact", "source")}, ("dateFact", "source"))
    amended = civil(plan["amended"])
    if plan["effective"] is not None:
        require(amended <= civil(plan["effective"]), "소급 시행은 지원하지 않음")
    trans = plan["transition"]
    if trans is not None:
        fields(trans, ("filedFact", "before", "source"))
        civil(trans["before"])
        require(trans["filedFact"] != plan["dateFact"], "접수일과 판단일 구별 필요")
    require(isinstance(plan["cases"], list) and plan["cases"], "사건 목록 필요")


def select(plan, facts):
    day = facts.get(plan["dateFact"])
    trans = plan["transition"]
    filed = facts.get(trans["filedFact"]) if trans else None
    if filed is not None:
        civil(filed)
    if day is None:
        return None, "UNKNOWN_DATE"
    civil(day)
    if filed and filed > day:
        return None, "INVALID_CHRONOLOGY"
    if day < plan["amended"]:
        return "before", "PRE_AMENDMENT"
    if plan["effective"] is None:
        return None, "UNKNOWN_EFFECTIVE_DATE"
    if day < plan["effective"]:
        return "before", "PRE_EFFECTIVE"
    if trans:
        if filed is None:
            return None, "UNKNOWN_TRANSITION"
        if filed < trans["before"]:
            return "before", "TRANSITION"
    return "after", "EFFECTIVE"


def signature(ir):
    return {f["name"]: {k: v for k, v in f.items() if k != "at"} for f in ir["facts"]}


def compare_case(models, changes, facts):
    before, after = models
    if any(m["irVersion"] == "2.7" for m in models):
        return dict(comparison="NOT_COMPARABLE", reason="PROCEDURE")
    if signature(before) != signature(after) or (before["irVersion"] == "2.6") != (
            after["irVersion"] == "2.6"):
        return dict(comparison="NOT_COMPARABLE", reason="MODEL_MISMATCH")
    old, new = (evaluate(m, facts) for m in models)
    result = dict(before=old, after=new)
    for event in (old, new):
        if event["status"] != "COMPATIBLE":
            return dict(result, comparison="NOT_COMPARABLE", reason=event["status"])
        if None in event["activation"].values() or None in event["constraints"]:
            return dict(result, comparison="NOT_COMPARABLE", reason="UNRESOLVED")
    result["affected"] = {rid: dict(before=old["activation"].get(rid),
                                    after=new["activation"].get(rid)) for rid in changes}
    def due(event):
        return {name: d.get("due") for name, d in event.get("deadlines", {}).items()}

    if None in due(old).values() or None in due(new).values():
        return dict(result, comparison="NOT_COMPARABLE", reason="UNKNOWN_DEADLINE")
    if old["outputs"].keys() != new["outputs"].keys() or due(old) != due(new):
        outcome = "DECISION_CHANGED"
    elif old["outputs"] != new["outputs"] or changes.keys() & old["evidence"].keys():
        outcome = "BASIS_ONLY"
    else:
        outcome = "UNCHANGED"
    return dict(result, comparison=outcome)


def compare(before, after, plan):
    validate_policy(plan)
    old, a = load_model(before, plan["before"])
    new, b = load_model(after, plan["after"])
    require(old["edition"] != new["edition"], "서로 다른 판본 필요")
    date_keys = {plan["dateFact"]}
    if plan["transition"]:
        date_keys.add(plan["transition"]["filedFact"])
    for ir in (old, new):
        require(date_keys <= {f["name"] for f in ir["facts"]
                              if f["type"] == "date" and not f.get("expert")}, "날짜 사실 선언 필요")
    changes = {}
    for rid in sorted(a.keys() | b.keys()):
        if a.get(rid) != b.get(rid):
            kind = "ADDED" if rid not in a else "REMOVED" if rid not in b else "MODIFIED"
            changes[rid] = dict(kind=kind, before=a.get(rid), after=b.get(rid))
    cases = {}
    for row in plan["cases"]:
        require(isinstance(row, dict) and row.keys() == {"id", "facts"}
                and isinstance(row["facts"], dict), "사건 필드 오류")
        key, facts = row["id"], row["facts"]
        require(isinstance(key, str) and key.strip() and key not in cases, "사건 ID 오류 또는 중복")
        selected, reason = select(plan, facts)
        if reason == "INVALID_CHRONOLOGY":
            result = dict(comparison="NOT_COMPARABLE", reason=reason)
        else:
            result = compare_case((old, new), changes, facts)
        cases[key] = dict(result, facts=facts, selected=selected, selectionReason=reason,
                          edition=plan[selected]["edition"] if selected else None)
    pending = [k for k, v in cases.items() if not v["selected"] or v["comparison"] == "NOT_COMPARABLE"]
    return dict(policy={k: v for k, v in plan.items() if k != "cases"},
                changes=changes, cases=cases, pending=pending)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("before", "after", "plan"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    try:
        result = compare(args.before.read_bytes(), args.after.read_bytes(), read_json(args.plan))
    except (ValueError, OSError, RecursionError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 3 if result["pending"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
