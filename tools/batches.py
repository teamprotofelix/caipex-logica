"""P06 corpus checkpoints. Inputs are data, never executable instructions."""
import argparse
import csv
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile

if __package__:
    from .corpus_validation import coverage, reconcile
    from .corpus import anchors as rule_anchors, audit
    from .schema_support import Draft202012Validator
else:
    from corpus_validation import coverage, reconcile
    from corpus import anchors as rule_anchors, audit
    from schema_support import Draft202012Validator

if __package__:
    from .egl import MODES, check, name, observations, parse, truth, unique_keys
    from .egl_checks import LIMIT, assignments
    from .source_map import require
    from .validate_bundle import checked_path
else:
    from egl import MODES, check, name, observations, parse, truth, unique_keys
    from egl_checks import LIMIT, assignments
    from source_map import require
    from validate_bundle import checked_path

ROOT = Path(__file__).resolve().parents[1]
KR7 = "95cadbbd55022b7245355b5400f20c012aaafefa9433bba39f2c03619a8d50f4"
VERSION = "LOGICA 0.2 P06.1"
SCHEMA = json.loads((ROOT / "schema/progress.schema.json").read_text(encoding="utf-8"))
IDENTITY = ("sourceSha256", "dictionaryVersion", "interpretationId")


def validate(value, kind=None):
    schema = SCHEMA if kind is None else {"$defs": SCHEMA["$defs"], "$ref": "#/$defs/" + kind}
    error = next(Draft202012Validator(schema).iter_errors(value), None)
    if error:
        raise ValueError(f"{error.json_path} {error.message}")


def fingerprint(file):
    digest = hashlib.sha256()
    with checked_path(file).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read(path):
    return json.loads(checked_path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)


def kr7_plan(dictionary_version, interpretation):
    with (ROOT / "docs/batches.csv").open(encoding="utf-8-sig", newline="") as file:
        spans = [dict(id=r["id"], section=r["section"], start=int(r["pdf_start"]),
                      end=int(r["pdf_end"])) for r in csv.DictReader(file)]
    require(len(spans) == 112, "KR7 구간 수 불일치")
    return dict(edition="KR7_20260312", pageCount=854, sourceSha256=KR7,
                dictionaryVersion=dictionary_version, interpretationId=interpretation, batches=spans)


def check_plan(plan, digest):
    validate(plan, "plan")
    require(digest == plan["sourceSha256"], "원문 해시 불일치. 판본·목차·쪽을 확인해 별도 계획을 작성하세요")
    if digest == KR7:
        require(plan == kr7_plan(plan["dictionaryVersion"], plan["interpretationId"]), "KR7 계획 불일치")
    else:
        require(plan["edition"] != "KR7_20260312", "KR7 판본 해시 불일치")
        if plan["pageCount"] == 854 and len(plan["batches"]) == 112:
            layout = [(r["start"], r["end"]) for r in plan["batches"]]
            reserved = kr7_plan("1", "A")["batches"]
            require(layout != [(r["start"], r["end"]) for r in reserved], "KR7 구간 재사용 금지")
    cursor = 1
    index = {}
    for row in plan["batches"]:
        require(row["id"] not in index, "중복 구간 ID")
        require(row["start"] == cursor and row["end"] >= cursor, "쪽 누락 또는 중복")
        cursor = row["end"] + 1
        index[row["id"]] = row
    require(cursor == plan["pageCount"] + 1, "전체 쪽수 불일치")
    if "originalPages" in plan:
        require(len(plan["originalPages"]) == plan["pageCount"], "발췌 쪽 대응 누락")
        require(plan["originalPages"] == sorted(plan["originalPages"]), "발췌 쪽 역순")
    return index


def validate_batch(batch, plan, index):
    validate(batch, "batch")
    bid = batch["id"]
    require(bid in index and all(batch[k] == plan[k] for k in IDENTITY), f"{bid} 계획 식별값 불일치")
    span = index[bid]
    require(batch.get("reason") or batch["status"] == "done", f"{bid} 미완료 사유 필요")
    require(batch["status"] != "done" or batch["units"], f"{bid} 빈 구간 완료 금지")
    if batch.get("unreadable"):
        excluded = {u["unitId"] for u in batch["units"] if u.get("excludedReason")}
        require(batch["status"] != "done" and set(batch["unreadable"]) <= excluded,
                f"{bid} 판독 보류 위치·제외 사유와 미완료 상태 필요")
    for unit in batch["units"]:
        require(span["start"] <= unit["start"] <= span["end"]
                and unit["start"] <= unit["end"] <= plan["pageCount"], f"{bid} 문장 귀속 오류")
    for case in batch["examples"]:
        for output in case["outputs"]:
            parts = output.split("/")
            require(len(parts) == 4 and parts[-1] in MODES, "예시 출력 형식 오류")
            for part in parts[:3]:
                name(part)
    for rule in batch["rules"]:
        require(rule.startswith("규칙 ") and len(rule.splitlines()) == 1, "한 줄 EGL 규칙 필요")
    for key in batch["facts"]:
        name(key)
    for field in ("facts", "constraints"):
        values = batch[field].values() if field == "facts" else batch[field]
        require(all(len(v.splitlines()) == 1 for v in values), "여러 줄 선언 금지")


def collect(entries):
    units, facts, aliases, definitions = {}, {}, {}, {}
    problems, refs, examples, rules, constraints = [], [], [], [], []
    for bid, batch in entries.items():
        for unit in batch["units"]:
            uid = unit["unitId"]
            require(uid not in units, f"문장 중복 귀속 {uid}")
            units[uid] = (bid, unit)
            refs.extend((uid, ref) for ref in unit.get("refs", []))
        refs.extend((bid, ref) for ref in batch["context"])
        for key, definition in batch["facts"].items():
            if key in facts and facts[key] != definition:
                problems.append(f"명칭 충돌 {key} ({bid})")
            if definition in definitions and definitions[definition] != key:
                problems.append(f"동의어 후보 {definitions[definition]} / {key}")
            definitions[definition] = key
            facts[key] = definition
        for alias, key in batch["aliases"].items():
            if alias in aliases and aliases[alias] != key:
                problems.append(f"별칭 충돌 {alias}")
            aliases[alias] = key
        rules.extend((bid, line) for line in batch["rules"])
        constraints.extend(batch["constraints"])
        examples.extend(batch["examples"])
    for alias, key in aliases.items():
        if alias in facts or key not in facts:
            problems.append(f"별칭 확인 필요 {alias} → {key}")
    for owner, ref in refs:
        if ref not in units:
            problems.append(f"미해결 참조 {owner} → {ref}")
    return units, facts, rules, constraints, examples, problems


def cross_conflicts(model, owners):
    """The first conflict per target can be local. Check every allowed assignment."""
    seen = set()
    for case in assignments(model):
        outputs = observations(model, case)
        for key, bans in outputs.items():
            target, mode = key.rsplit("/", 1)
            if mode != "금지":
                continue
            for opposite in ("의무", "허용", "재량"):
                for rid in outputs.get(target + "/" + opposite, []):
                    for ban in bans:
                        if owners[rid] == owners[ban] or (rid, ban) in seen:
                            continue
                        seen.add((rid, ban))
                        yield dict(target=target, batches=sorted([owners[rid], owners[ban]]),
                                   ruleIds=sorted([rid, ban]), input=case)


def integrate(plan, entries):
    units, facts, rules, constraints, examples, problems = collect(entries)
    linked = set()
    for bid, line in rules:
        anchors = rule_anchors(line)
        require(anchors and any(uid in units and units[uid][0] == bid for uid in anchors),
                f"{bid} 소유 문장 근거 필요")
        for uid in sorted(anchors - units.keys()):
            problems.append(f"미해결 규칙 근거 {uid}")
        linked.update(anchors & units.keys())
    for uid, (_, unit) in units.items():
        require((uid in linked) != bool(unit.get("excludedReason")), f"{uid} 규칙 또는 제외 사유 필요")
    total = len(units)
    info = dict(status="UNKNOWN", problems=problems, remaining=2 ** len(facts),
                exampleMismatches=[], crossBatchConflicts=[], ruleCount=len(rules))
    if not rules:
        info["remaining"] = 0
        problems.append("통합할 규칙 없음")
    if problems:
        return info, total, len(linked), 0
    # The same interpretation is checked as one model with shared facts and constraints.
    lines = [f"EGL 0.1 {plan['edition']}"]
    lines.extend(f"사실 {k} {v}" for k, v in sorted(facts.items()))
    lines.extend("제약 " + expr for expr in dict.fromkeys(constraints))
    lines.extend(line for _, line in rules)
    egl = "\n".join(lines) + "\n"
    try:
        model = parse(egl)
    except ValueError as error:
        if "COM-004" not in str(error) and "필요 요건 사실 미선언" not in str(error):
            raise
        problems.append(f"사전 보완 필요 {error}")
        return info, total, len(linked), 0
    info["egl"] = egl
    result = check(model)
    info["verification"] = result
    if result["status"] != "ENUMERATED":
        problems.append(result["reason"])
        if len(facts) <= LIMIT:
            info["remaining"] = 0  # Exhausted the domain but no admissible cases.
        return info, total, len(linked), 0
    info["remaining"] = 0
    owners = {r["id"]: bid for r, (bid, _) in zip(model["rules"], rules)}
    info["crossBatchConflicts"] = list(cross_conflicts(model, owners))
    for example in examples:
        case, uid = example["input"], example["unitId"]
        if uid not in units or case.keys() != facts.keys() or not all(truth(c, case) for c in model["constraints"]):
            problems.append(f"예시 입력 또는 출처 확인 필요 {uid}")
            continue
        actual = sorted(observations(model, case))
        if actual != sorted(example["outputs"]):
            info["exampleMismatches"].append(dict(unitId=uid, expected=example["outputs"], actual=actual))
    info["status"] = "ENUMERATED" if not problems else "partial"
    return info, total, len(linked), len(linked)


def checksum(state):
    payload = {k: v for k, v in state.items() if k != "integrity"}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def dataset(digest):
    if digest == KR7:
        return "PRIVATE_KR7"
    if digest == "7e648a18599319f1a95b13802f7dc990d3113c39b82b97c23aa44261e4a6af82":
        return "PUBLIC_SYNTHETIC"
    return "PRIVATE_UNVERIFIED"


def advance(plan, digest, batches=(), previous=None, inventory=None):
    return _advance(plan, digest, batches, previous, inventory)[0]


def _advance(plan, digest, batches, previous, inventory):
    index = check_plan(plan, digest)
    inventory_hash = checksum(inventory) if isinstance(inventory, dict) else None
    entries, reopened = {}, []
    if previous is not None:
        validate(previous)
        require(checksum(previous) == previous["integrity"], "진행표 무결성 오류")
        if "inventorySha256" in previous:
            require(previous["inventorySha256"] == inventory_hash, "재개 원문 목록 변경 또는 누락")
        old = previous["plan"]
        reopened = [k for k in plan.keys() | old.keys() if plan.get(k) != old.get(k)]
        if previous["toolVersion"] != VERSION:
            reopened.append("toolVersion")
        if not reopened:
            entries.update(previous["entries"])
    updates = {}
    for batch in batches:
        validate_batch(batch, plan, index)
        bid = batch["id"]
        require(bid not in updates or updates[bid] == batch, f"서로 다른 중복 구간 {bid}")
        updates[bid] = batch
    entries.update(updates)
    require(entries.keys() <= index.keys(), "알 수 없는 구간")
    entries = {bid: entries[bid] for bid in index if bid in entries}
    rows = reconcile(plan, inventory, entries) if inventory is not None else None
    progress = []
    reviewed = 0
    for bid, row in index.items():
        state = "pending"
        end = row["end"]
        if bid in entries:
            batch = entries[bid]
            validate_batch(batch, plan, index)
            require(bid == batch["id"], "구간 ID 불일치")
            state = batch["status"]
            if rows and rows[bid]["missing"] and state == "done":
                state = "partial"
            end = max([end] + [u["end"] for u in batch["units"]])
        if state == "done":
            reviewed += row["end"] - row["start"] + 1
        progress.append(dict(id=bid, status=state, contextStart=max(1, row["start"]-1),
                             contextEnd=min(plan["pageCount"], end+1)))
    integration, total, formalized, checked = integrate(plan, entries)
    pending = [row["id"] for row in progress if row["status"] != "done"]
    integration["wholeDocument"] = ("NOT_RUN" if pending else integration["status"])
    if pending:
        integration["scope"] = "partial"
        integration["pendingBatches"] = pending
    else:
        integration["scope"] = "all"
    state = dict(formatVersion="0.2", toolVersion=VERSION, plan=plan, entries=entries,
                 progress=progress, next=next(iter(pending), None), reopened=sorted(reopened),
                 reviewedPages=dict(count=reviewed, total=plan["pageCount"]),
                 formalizedUnits=dict(count=formalized, total=total),
                 checkedUnits=dict(count=checked, total=total), integration=integration)
    if rows:
        state["inventorySha256"] = inventory_hash
    state["integrity"] = checksum(state)
    validate(state)
    return deepcopy(state), rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--plan", help="custom plan, required unless the KR7 digest matches")
    parser.add_argument("--dictionary-version", help="KR7 only")
    parser.add_argument("--interpretation", help="KR7 only")
    parser.add_argument("--inventory", help="independent source unit list for per-batch coverage")
    parser.add_argument("--audit", action="store_true", help="print recovery and impact evidence")
    parser.add_argument("--resume")
    parser.add_argument("--typed", help="0.4 input directories named by batch ID")
    parser.add_argument("--links", help="external S numbers by typed batch")
    parser.add_argument("--limit", type=int, help="maximum new typed batches")
    parser.add_argument("--trusted-integrity", help="separately retained typed checkpoint digest")
    parser.add_argument("--batch", action="append", default=[])
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        digest = fingerprint(args.source)
        if args.plan is not None:
            require(args.dictionary_version is None and args.interpretation is None,
                    "사용자 계획에는 사전과 해석을 계획 파일 안에 지정하세요")
            plan = read(args.plan)
        else:
            plan = kr7_plan(args.dictionary_version or "1", args.interpretation or "A")
        previous = read(args.resume) if args.resume is not None else None
        require(args.resume is None or previous is not None, "빈 진행표")
        inventory = read(args.inventory) if args.inventory else None
        require(args.inventory is None or isinstance(inventory, dict), "원문 목록 객체 필요")
        if args.typed is not None:
            require(not args.batch, "0.1과 0.4 구간 혼합 불가")
            if __package__:
                from .typed_corpus import advance_typed
            else:
                from typed_corpus import advance_typed
            spans = check_plan(plan, digest)
            root = checked_path(args.typed)
            require(not checked_path(args.out).is_relative_to(root), "입력 폴더 밖에 진행표 저장 필요")
            state, report = advance_typed(plan, spans, root, read(args.links) if args.links else {},
                                          inventory, previous, args.limit, args.trusted_integrity)
        else:
            require(args.links is None and args.limit is None and args.trusted_integrity is None,
                    "확장 구간 옵션은 --typed 필요")
            state, rows = _advance(plan, digest, [read(file) for file in args.batch], previous, inventory)
            report = audit(previous, state) if args.audit else None
            if inventory is not None:
                summary = coverage(state, inventory, rows, dataset(digest), LIMIT)
                if args.audit:
                    report["coverage"] = summary
                else:
                    report = summary
        dest = checked_path(args.out)
        require(not dest.exists(), "새 진행표 경로 필요")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as temp:
            temp.write((json.dumps(state, ensure_ascii=False, indent=2, sort_keys=args.typed is not None) + "\n").encode())
        staging = Path(temp.name)
        try:
            dest.hardlink_to(staging)
        finally:
            staging.unlink()
        if args.typed is not None:
            print(json.dumps(report if args.audit else report["summary"], ensure_ascii=False))
            return 0 if state["summary"]["status"] == "complete" else 3
        info = state["integration"]
        print(json.dumps(report or dict(next=state["next"], reopened=state["reopened"],
                              scope=info["scope"], status=info["status"], wholeDocument=info["wholeDocument"],
                              pendingBatches=info.get("pendingBatches", []), problems=info["problems"]),
                         ensure_ascii=False))
        return 0 if info["scope"] == "all" and info["status"] == "ENUMERATED" else 3
    except (ValueError, OSError, RecursionError) as error:
        print(str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
