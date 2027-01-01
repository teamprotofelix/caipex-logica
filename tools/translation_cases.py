"""Freeze source-based expectations before EGL authoring, then evaluate each interpretation."""
import argparse
from hashlib import sha256
import json
import re
import sys

if __package__:
    from .compiler.semantic import compile_source
    from .egl import MODES
    from .model_bundle import regular
    from .source_map import unique, validate_schema
    from .translation_audit import compare_cases
    from .validate_bundle import checked_path, decode, encode, require
else:
    from compiler.semantic import compile_source
    from egl import MODES
    from model_bundle import regular
    from source_map import unique, validate_schema
    from translation_audit import compare_cases
    from validate_bundle import checked_path, decode, encode, require


FIELDS = {"condition", "actor", "action", "mode", "exception", "time"}
KINDS = {"normal", "opposite", "boundary"}


def text(value):
    return isinstance(value, str) and bool(value.strip())


def fields(obj, keys):
    require(isinstance(obj, dict) and obj.keys() == keys, f"필드 오류 {sorted(keys)}")


def validate_table(table, units):
    fields(table, {"edition", "models"})
    validate_schema(units, "unit")
    sources = unique(units, "unitId")
    require(sources and text(table["edition"]), "원문과 판본 필요")
    models = table["models"]
    require(isinstance(models, list) and models, "해석 필요")
    for model in models:
        fields(model, {"id", "reading", "assumptions", "cases"})
        require(text(model["id"]) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", model["id"]),
                "해석 ID 오류")
        fields(model["reading"], FIELDS)
        linked = set()
        for entry in model["reading"].values():
            fields(entry, {"text", "unitIds"})
            ids = entry["unitIds"]
            require(text(entry["text"]) and isinstance(ids, list) and all(map(text, ids))
                    and len(ids) == len(set(ids)) and set(ids) <= sources.keys(), "해석 근거 오류")
            linked.update(ids)
        require(linked, "해석에 원문 근거 필요")
        require(isinstance(model["assumptions"], list) and all(map(text, model["assumptions"])),
                "가정 목록 오류")
        cases = model["cases"]
        require(isinstance(cases, list), "사건 목록 필요")
        for row in cases:
            fields(row, {"id", "kind", "input", "expected", "reason"})
            require(text(row["id"]) and row["kind"] in KINDS and isinstance(row["input"], dict)
                    and text(row["reason"]), "사건 식별·유형·입력·이유 오류")
            expected = row["expected"]
            if expected is not None:
                require(isinstance(expected, list) and all(text(v) and len(v.split("/")) == 4
                        and all(map(text, v.split("/"))) and v.split("/")[-1] in MODES for v in expected)
                        and len(set(expected)) == len(expected), "예상 판단 오류")
        unique(cases, "id")
        require({r["kind"] for r in cases} == KINDS, "정상·반대·경계 사건 필요")
    unique(models, "id")
    require(len({m["id"].casefold() for m in models}) == len(models), "해석 파일명 중복")


def freeze(table_bytes, source_bytes):
    table = decode({"table.json": table_bytes}, "table.json")
    units = decode({"source-map.jsonl": source_bytes}, "source-map.jsonl")
    validate_table(table, units)
    return dict(version="P38", table=table, units=units, tableSha256=sha256(table_bytes).hexdigest(),
                sourceMapSha256=sha256(source_bytes).hexdigest())


def compare_locked(raw, digest, folder):
    require(sha256(raw).hexdigest() == digest, "고정한 예상표 해시 불일치")
    lock = decode({"lock.json": raw}, "lock.json")
    require(isinstance(lock, dict) and lock.get("version") == "P38", "고정본 형식 오류")
    table = lock["table"]
    validate_table(table, lock["units"])
    results = []
    for model in table["models"]:
        key = model["id"]
        source = regular(checked_path(folder / (key + ".egl")))
        ir = compile_source(source.decode("utf-8-sig"))
        require(ir["edition"] == table["edition"], f"{key} 판본 불일치")
        require(ir["irVersion"] in ("2", "2.1", "2.2", "2.3"), "IR 2~2.3 모델 전용")
        reading = {k: dict(v, basis="SOURCE" if v["unitIds"] else "ASSUMPTION")
                   for k, v in model["reading"].items()}
        refs = {uid for v in reading.values() for uid in v["unitIds"]}
        for fact in ir["facts"]:
            require(set(fact.get("unitIds", [])) <= refs, f"{key} 사실 원문 연결 오류")
        for rule in ir["rules"]:
            require(rule["unitIds"] and set(rule["unitIds"]) <= refs, f"{key} 규칙 원문 연결 오류")
        scores = compare_cases(ir, model["cases"])
        results.append(dict(id=key, reading=reading, assumptions=model["assumptions"],
                            modelSha256=sha256(source).hexdigest(), irVersion=ir["irVersion"], **scores))
    incomplete = any(m["scored"] < len(m["cases"]) for m in results)
    return dict(status="partial" if incomplete else "complete", expertReview="NOT_RUN",
                lockSha256=digest, edition=table["edition"], models=results)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    for cmd, names in [("freeze", ("table", "source")), ("check", ("lock", "sha256", "models"))]:
        sub = commands.add_parser(cmd)
        for name in (*names, "out"):
            sub.add_argument("--"+name, required=True)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "freeze":
            result = freeze(regular(checked_path(args.table)), regular(checked_path(args.source)))
        else:
            result = compare_locked(regular(checked_path(args.lock)), args.sha256, checked_path(args.models))
        raw = encode(result)
        out = checked_path(args.out)
        out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with out.open("xb") as stream:
            stream.write(raw)
        print(json.dumps(dict(status=result.get("status", "FROZEN"), sha256=sha256(raw).hexdigest(),
                              mismatches=sum(m["counts"]["MISMATCH"] for m in result.get("models", [])))))
        return 3 if result.get("status") == "partial" else 0
    except (ValueError, OSError, KeyError, TypeError, RecursionError) as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
