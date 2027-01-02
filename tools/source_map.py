"""Check P02 translation links. Run from the repository with python3 -m tools.source_map."""
import argparse
from hashlib import sha256
import json
import sys
from pathlib import Path

if __package__:
    from .schema_support import Draft202012Validator
else:
    from schema_support import Draft202012Validator

if __package__:
    from .egl import unique_keys
    from .compiler.migration import mapped
    from .source_audit import anchors, audit, blocked_layout_units, layout_problems, uncovered_pages
    from .translation_audit import inspect_translation
else:
    from egl import unique_keys
    from compiler.migration import mapped
    from source_audit import anchors, audit, blocked_layout_units, layout_problems, uncovered_pages
    from translation_audit import inspect_translation


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(rows, key):
    result = {}
    for row in rows:
        value = row[key]
        require(value not in result, f"{key} 중복 {value}")
        result[value] = row
    return result


def validate_schema(data, kind):
    schema = read_json(Path(__file__).resolve().parents[1] / "schema/bundle.schema.json")
    validator = Draft202012Validator({"$defs": schema["$defs"], "$ref": "#/$defs/" + kind})
    for position, row in enumerate(data, 1):
        error = next(validator.iter_errors(row), None)
        if error:
            raise ValueError(f"{kind} {position} {error.json_path} {error.message}")


def read_units(root):
    units = []
    for number, line in enumerate((root / "source-map.jsonl").read_text(encoding="utf-8").splitlines(), 1):
        try:
            units.append(json.loads(line, object_pairs_hook=unique_keys))
        except ValueError as exc:
            raise ValueError(f"source-map.jsonl {number}행 {exc}") from exc
    return units


def read_translation(root):
    units = read_units(root)
    facts = read_json(root / "facts.json")
    progress = read_json(root / "progress.json")
    models = {p.relative_to(root / "models").with_suffix("").as_posix(): mapped(p.read_text(encoding="utf-8-sig"))
              for p in sorted((root / "models").glob("*/*.egl"))}
    return units, facts, progress, models


def page_ranges(progress):
    """Merge adjacent ranges without expanding user-supplied page numbers."""
    spans = sorted((span["start"], span["end"])
                   for status in ("done", "partial", "blocked", "pending")
                   for span in progress[status])
    merged = []
    for start, end in spans:
        require(start <= end, "진행표 쪽 역전")
        if merged and start <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def validate(units, facts, progress, models):
    require(isinstance(facts, list), "facts.json 배열 필요")
    validate_schema(units, "unit")
    validate_schema(facts, "fact")
    validate_schema([progress], "progress")
    sources = unique(units, "unitId")
    problems = layout_problems(units, progress)
    require(not problems, f"판독 근거 오류 {problems}")
    dictionary = unique(facts, "name")
    identifiers = unique(facts, "factId")
    planned = {row["unitId"] for row in progress.get("inventory", [])}
    require(sources and sources.keys() <= progress["units"].keys()
            and progress["units"].keys() - sources.keys() <= planned, "진행표 문장 불일치")

    links = {}
    definitions = set()
    editions = set()
    for path, model in models.items():
        interpretation = path.split("/")[0]
        editions.add(model["edition"])
        for name, definition in model["facts"].items():
            require(name in dictionary and dictionary[name]["definition"] == definition,
                    f"{path} 사실 정의 불일치 {name}")
            definitions.add(name)
        for rule in model["rules"]:
            rid = rule["id"]
            require(rid not in links, f"규칙 중복 {rid}")
            refs = anchors(rule)
            require(refs and refs <= sources.keys(), f"{rid} 출처 오류 {rule['source']}")
            links[rid] = (interpretation, refs)
    require(len(editions) <= 1, "판본 혼합")
    require(dictionary.keys() == definitions, "EGL과 사실 사전 불일치")

    ranges = page_ranges(progress)
    exclusions = []
    for uid, unit in sources.items():
        pages = unit["pages"]
        require(pages["start"] <= pages["end"], f"{uid} 쪽 역전")
        require(any(start <= pages["start"] and pages["end"] <= end for start, end in ranges),
                f"{uid} 진행표 범위 밖")
        require(set(unit["factIds"]) <= identifiers.keys(), f"{uid} 미등록 사실")
        rules = set(unit["ruleIds"])
        require(bool(rules) != bool(unit["excludedReason"]), f"{uid} 규칙 또는 제외 사유 필요")
        expected = {rid for rid, (_, anchors) in links.items() if uid in anchors}
        require(rules == expected, f"{uid} 규칙 역참조 불일치")
        require(set(unit["interpretationIds"]) == {links[rid][0] for rid in rules},
                f"{uid} 해석 불일치")
        if not rules:
            exclusions.append({"unitId": uid, "reason": unit["excludedReason"]})
    for fid, fact in identifiers.items():
        expected = {uid for uid, unit in sources.items() if fid in unit["factIds"]}
        require(set(fact["unitIds"]) == expected, f"{fid} 사실 역참조 불일치")
    return {"units": len(units), "mapped": len(units) - len(exclusions),
            "excluded": exclusions, "facts": len(facts), "models": sorted(models),
            "rules": len(links), "semanticReview": "NOT_RUN"}


def compare_reference(progress, raw, pin):
    """The pin belongs to an earlier transcription stored outside the working pair."""
    require(sha256(raw).hexdigest() == pin, "판독 기준 해시 불일치")
    baseline = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    validate_schema([baseline, progress], "progress")
    expected = unique(baseline.get("inventory", []), "unitId")
    actual = unique(progress.get("inventory", []), "unitId")
    require(expected and all("layout" in r for r in expected.values()), "판독 기준 단위 필요")
    require(baseline["sourceId"] == progress["sourceId"], "판독 기준 원본 불일치")
    require(expected.keys() == actual.keys() == baseline["units"].keys() == progress["units"].keys(),
            f"판독 기준 ID 불일치 {sorted(expected.keys() ^ actual.keys())}")
    for uid, row in expected.items():
        if row["layout"]["type"] == "arrow":
            require(row["layout"]["refs"] == actual[uid].get("layout", {}).get("refs"),
                    f"{uid} 화살표 방향 불일치")
        require(row == actual[uid] and baseline["units"][uid] == progress["units"][uid],
                f"{uid} 판독 기준 위치·연결·상태 불일치")
    for key in ("done", "partial", "blocked", "pending", "unresolved", "next"):
        require(baseline[key] == progress[key], f"판독 기준 범위·진행 불일치 {key}")
    return pin


def check_layout(units, progress, ledger):
    """Pre-translation check against a trusted P36 ledger, without requiring EGL."""
    validate_schema(units, "unit")
    validate_schema([progress], "progress")
    index = unique(units, "unitId")
    inventory = unique(progress.get("inventory", []), "unitId")
    require(index and index.keys() == inventory.keys() == progress["units"].keys(), "판독 단위 불일치")
    require(isinstance(ledger, dict) and ledger.get("scope") == "MATCH"
            and ledger.get("sourceSha256") == progress["sourceId"],
            "원본 판본 또는 범위 미확인")
    require(isinstance(ledger.get("pages"), list) and all(isinstance(p, dict) for p in ledger["pages"]),
            "원본 대장 쪽 배열 필요")
    pages = unique(ledger["pages"], "original")
    issues = layout_problems(units, progress)
    require(not issues, f"판독 근거 오류 {issues}")
    spans = page_ranges(progress)
    held = []
    for uid, row in inventory.items():
        require("layout" in row, f"{uid} 판독 근거 누락")
        page = row["pages"]["start"]
        require(any(a <= page <= b for a, b in spans), f"{uid} 진행 범위 밖")
        require(page in pages and pages[page]["printed"] == row["printed"], f"{uid} 원본 쪽 불일치")
        if progress["units"][uid] != "done" or "holdReason" in row:
            held.append(uid)
    require(not any(row["ruleIds"] for row in units), "판독 전용 입력에 규칙이 있으면 번역 검증 필요")
    gaps = uncovered_pages(progress, inventory.values())
    partial = gaps or held or any(progress[k] for k in ("partial", "pending", "blocked", "unresolved", "next"))
    return dict(status="partial" if partial else "complete", held=held, uncoveredPages=gaps,
                layoutUnits=len(index), blockedRuleUnits=blocked_layout_units(progress),
                sourceSha256=progress["sourceId"], semanticReview="NOT_RUN", inventory=list(inventory.values()))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--layout", type=Path, help="P36 대장으로 판독 구조만 대조")
    mode.add_argument("--translation", action="store_true", help="원문 해석과 규칙 대조")
    mode.add_argument("--audit", action="store_true", help="변환 전 원문 목록 대조")
    parser.add_argument("--reference", type=Path, help="P52 원문에서 별도 고정한 layout.json")
    parser.add_argument("--sha256", help="외부에 보존한 판독 기준 SHA-256")
    args = parser.parse_args(argv)
    if (args.reference is None) != (args.sha256 is None):
        parser.error("--reference와 --sha256을 함께 지정하세요")
    try:
        if args.reference:
            if __package__:
                from .validate_bundle import checked_path
                from .model_bundle import regular
            else:
                from validate_bundle import checked_path
                from model_bundle import regular
            reference = regular(checked_path(args.reference))
        if args.layout:
            progress = read_json(args.directory / "progress.json")
            result = check_layout(read_units(args.directory), progress, read_json(args.layout))
            if args.reference:
                result["referenceSha256"] = compare_reference(progress, reference, args.sha256)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 3 if result["status"] == "partial" else 0
        units, facts, progress, models = read_translation(args.directory)
        if args.reference:
            compare_reference(progress, reference, args.sha256)
        if args.audit or args.translation:
            validate_schema(units, "unit")
            validate_schema([progress], "progress")
            fn = inspect_translation if args.translation else audit
            result = fn(units, progress, models)
            try:
                validate(units, facts, progress, models)
            except ValueError as error:
                result.update(status="partial", linkError=str(error))
        else:
            result = validate(units, facts, progress, models)
    except (ValueError, OSError, RecursionError, KeyError, TypeError) as error:
        print(error, file=sys.stderr)
        return 2
    if args.reference:
        result["referenceSha256"] = args.sha256
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 3 if (args.audit or args.translation) and result["status"] != "complete" else 0


if __name__ == "__main__":
    sys.exit(main())
