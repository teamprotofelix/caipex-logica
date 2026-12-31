"""Check P02 translation links. Run from the repository with python3 -m tools.source_map."""
import argparse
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
    from .source_audit import anchors, audit
    from .translation_audit import inspect_translation
else:
    from egl import unique_keys
    from compiler.migration import mapped
    from source_audit import anchors, audit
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


def read_translation(root):
    units = []
    for number, line in enumerate((root / "source-map.jsonl").read_text(encoding="utf-8").splitlines(), 1):
        try:
            units.append(json.loads(line, object_pairs_hook=unique_keys))
        except ValueError as exc:
            raise ValueError(f"source-map.jsonl {number}행 {exc}") from exc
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--translation", action="store_true", help="원문 해석과 규칙 대조")
    mode.add_argument("--audit", action="store_true", help="변환 전 원문 목록 대조")
    args = parser.parse_args(argv)
    try:
        units, facts, progress, models = read_translation(args.directory)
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
    except (ValueError, OSError, RecursionError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 3 if (args.audit or args.translation) and result["status"] != "complete" else 0


if __name__ == "__main__":
    sys.exit(main())
