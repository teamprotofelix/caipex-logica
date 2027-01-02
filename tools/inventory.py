"""Pin a pre-translation source inventory and compare source-map declarations."""
import argparse
from hashlib import sha256
import json
import sys

if __package__:
    from . import batches, source_map
    from .logica import write_tree
    from .model_bundle import regular
    from .schema_support import Draft202012Validator
    from .validate_bundle import checked_path, decode, encode, require, schema_check
else:
    import batches, source_map
    from logica import write_tree
    from model_bundle import regular
    from schema_support import Draft202012Validator
    from validate_bundle import checked_path, decode, encode, require, schema_check


def digest(raw):
    return sha256(raw).hexdigest()


def parse(raw, name="input.json"):
    return decode({name: raw}, name)


def freeze(ledger_raw, units_raw, review=None, plan=None):
    ledger = parse(ledger_raw)
    if plan is None:
        plan = batches.kr7_plan("1", "A")
    index = batches.check_plan(plan, ledger["sourceSha256"])
    require("originalPages" not in plan and ledger["scope"] == "MATCH"
            and not ledger.get("excerptSha256") and ledger["edition"] == plan["edition"]
            and type(ledger["pageCount"]) is int
            and len(ledger["pages"]) == ledger["pageCount"] == plan["pageCount"], "전권 대장·판본 불일치")
    pages = {}
    for bid, span in index.items():
        for n in range(span["start"], span["end"] + 1):
            row = ledger["pages"][n-1]
            require(type(row["original"]) is int and row["original"] == n and row["batch"] == bid,
                    f"{n}쪽 배정 불일치")
            pages[n] = row
    validator = Draft202012Validator(parse((batches.ROOT / "schema/inventory.schema.json").read_bytes()))
    units, scope = {}, set()
    for unit in parse(units_raw, "units.jsonl"):
        schema_check(validator, unit)
        uid = unit["unitId"]
        require(uid not in units and uid not in unit["previousIds"] and not uid.endswith("\n")
                and not (unit["holdReason"] and unit["excludedReason"]), f"{uid} 중복·이력·상태 오류")
        last = None
        for loc in unit["locations"]:
            n = loc["page"]
            require(type(n) is int and n in pages and pages[n]["printed"] == loc["printed"]
                    and (last is None or n in (last, last+1)), f"{uid} 위치 오류")
            scope.add(n)
            last = n
        first = unit["locations"][0]["page"]
        units[uid] = dict(unit, batch=pages[first]["batch"], span=[first, last],
                          quoteSha256=digest(unit["quote"].encode()))
    require(units, "빈 목록")
    identity = dict(edition=plan["edition"], sourceSha256=plan["sourceSha256"],
                    ledgerSha256=digest(ledger_raw), unitsSha256=digest(units_raw), pages=sorted(scope))
    if review is not None:
        reviewer = review["reviewer"]
        require(isinstance(reviewer, str) and reviewer.strip()
                and review == dict(identity, reviewer=reviewer)
                and all(type(n) is int for n in review["pages"]), "독립 검토 범위·판본·해시 불일치")
    return dict(identity, version=1, review=review, units=units, pageCount=len(pages), batches=list(index))


def report(lock, rows=None):
    units = lock["units"]
    seen, linked, excluded = set(), [], []
    held = {k: u["holdReason"] for k, u in units.items() if u["holdReason"]}
    if rows is not None:
        source_map.validate_schema(rows, "unit")
        for row in rows:
            uid = row["unitId"]
            require(uid in units and uid not in seen, f"{uid} 목록 밖 또는 중복")
            seen.add(uid)
            unit = units[uid]
            start, end = unit["span"]
            loc = unit["locations"][0]
            require(row["pages"] == dict(start=start, end=end)
                    and row["printed"] == (loc["printed"] or "미표기")
                    and row["location"] == loc["location"]
                    and all(row[k] == unit[k] for k in ("quote", "kind", "excludedReason")),
                    f"{uid} 위치·인용·종류·제외 불일치")
            if row["interpretationIds"]:
                require(row["ruleIds"], f"{uid} 해석에 연결된 규칙 필요")
            if row["ruleIds"] or row["factIds"]:
                require(not unit["excludedReason"] and uid not in held, f"{uid} 제외·보류 연결")
                linked.append(uid)
            elif unit["excludedReason"]:
                excluded.append(uid)
    missing = sorted(units.keys() - seen) if rows is not None else []
    unlinked = sorted(seen.difference(linked, excluded, held))
    confirmed = lock["review"] is not None
    pending = sorted(set(held).union(missing, unlinked))
    return dict(status="partial" if pending or not confirmed else "pass", reviewed=confirmed,
                pages=lock["pages"], outsidePages=sorted(set(range(1, lock["pageCount"]+1))-set(lock["pages"])),
                held=held, connected=sorted(linked), excluded=sorted(excluded), unlinked=unlinked,
                missing=missing if rows is not None else None,
                missingCount=len(missing) if confirmed and rows is not None and not held else None,
                followup={k: dict(locations=units[k]["locations"],
                                  action="원문 재판독" if k in held else "대응표 보완") for k in pending},
                reviewRequired=not confirmed)


def export(lock):
    groups = {bid: {} for bid in lock["batches"]}
    for uid, unit in lock["units"].items():
        groups[unit["batch"]][uid] = unit["span"]
    if (lock["review"] and len(lock["pages"]) == lock["pageCount"] and all(groups.values())
            and not any(u["holdReason"] for u in lock["units"].values())):
        return dict(sourceSha256=lock["sourceSha256"], batches=groups)


def run(args):
    out = checked_path(args.out)
    files = {}
    if args.command == "freeze":
        lock = freeze(regular(checked_path(args.ledger)), regular(checked_path(args.units)),
                      parse(regular(checked_path(args.review))) if args.review else None,
                      parse(regular(checked_path(args.plan))) if args.plan else None)
        raw = files["lock.json"] = encode(lock)
        result = report(lock)
        exported = export(lock)
        if exported:
            files["inventory.json"] = encode(exported)
    else:
        root = checked_path(args.inventory)
        require(not out.is_relative_to(root), "잠금 밖에 저장하세요")
        raw = regular(root / "lock.json")
        require(digest(raw) == args.sha256, "잠금 해시 불일치")
        lock = parse(raw)
        require(lock["version"] == 1, "목록 버전 불일치")
        exported = export(lock)
        copy = root / "inventory.json"
        if exported:
            require(regular(copy) == encode(exported), "구간 내보내기와 잠금 불일치")
        else:
            require(not copy.exists() and not copy.is_symlink(), "부분 목록에 구간 내보내기 금지")
        result = report(lock, parse(regular(checked_path(args.map)), "source-map.jsonl"))
    result.update(sha256=digest(raw), exportable=bool(exported))
    files["report.json"] = encode(result)
    write_tree(out, files)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "pass" else 3


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    for name, keys in (("freeze", ("ledger", "units")), ("check", ("inventory", "sha256", "map"))):
        sub = commands.add_parser(name)
        for key in (*keys, "out"):
            sub.add_argument("--"+key, required=True)
        if name == "freeze":
            sub.add_argument("--review")
            sub.add_argument("--plan")
    try:
        return run(parser.parse_args())
    except (ValueError, OSError, KeyError, TypeError, AttributeError, IndexError) as error:
        print(f"목록 오류 {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
