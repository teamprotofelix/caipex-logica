"""P39 private development runs. This tool never grants independent acceptance."""
import argparse
from hashlib import sha256
import json
import re
import sys

if __package__:
    from .batches import KR7
    from .translation_cases import compare_locked, compile_source, fields, regular, text
    from .validate_bundle import checked_path, decode, encode, require
else:
    from batches import KR7
    from translation_cases import compare_locked, compile_source, fields, regular, text
    from validate_bundle import checked_path, decode, encode, require


SCOPES = {"A01": {201}, "A02": {367, 368, 369}, "A05": {785}, "A03": {801}}
ERRORS = (ValueError, TypeError, KeyError, OSError, RecursionError)


def read(path, digest):
    raw = regular(checked_path(path))
    require(sha256(raw).hexdigest() == digest, f"{path.name} 해시 불일치")
    return decode({"data.json": raw}, "data.json")


def coverage(code, inventory, units, pages, linked):
    """Count each planned S number exactly once across interpretations."""
    require(isinstance(inventory, dict) and inventory, "원문 목록 필요")
    actual = {u["unitId"]: u for u in units}
    require(len(actual) == len(units) and actual.keys() <= inventory.keys(), "목록 밖 또는 중복 원문")
    groups = dict(formalized=[], excluded=[], held=[], missing=[])
    reasons = {}
    for uid, row in inventory.items():
        require(re.fullmatch(r"S[0-9]+", uid) and isinstance(row, dict)
                and set(row) in ({"page", "item"}, {"page", "item", "exclude"}, {"page", "item", "hold"}),
                "원문 단위 형식 오류")
        page, item = row["page"], row["item"]
        require(type(page) is int and page in SCOPES[code] and text(item), f"{uid} 범위 오류")
        if code == "A03":
            require(re.fullmatch(r"\([13]\)[^()]*", item), "801쪽 (1)·(3)만 허용")
        if code == "A05":
            require(item == "개요" or re.fullmatch(r"2\(1\)[①②③]?", item), "785쪽 범위 오류")
        if "hold" in row or "exclude" in row:
            reasons[uid] = row.get("hold", row.get("exclude"))
            require(text(reasons[uid]) and uid not in linked, f"{uid} 보류·제외 근거 규칙 연결")
        if uid not in actual:
            groups["missing"].append(uid)
            reasons[uid] = "대응표 누락"
            continue
        unit = actual[uid]
        require(unit["pages"] == dict(start=page, end=page) and unit["item"] == item
                and unit["printed"] == pages[page], f"{uid} 위치 불일치")
        if "hold" in row:
            groups["held"].append(uid)
        elif "exclude" in row:
            groups["excluded"].append(uid)
        elif uid in linked:
            groups["formalized"].append(uid)
        else:
            groups["missing"].append(uid)
            reasons[uid] = "규칙 연결 누락"
    require({r["page"] for r in inventory.values()} == SCOPES[code], "요청 쪽 누락")
    return dict(total=len(inventory), reasons=reasons, **groups)


def trial(folder, code, spec, pages, edition):
    fields(spec, {"inventory", "lockSha256"})
    raw_lock = regular(checked_path(folder / "lock.json"))
    result = compare_locked(raw_lock, spec["lockSha256"], folder / "models")
    lock = decode({"lock.json": raw_lock}, "lock.json")
    require(lock["table"]["edition"] == edition, "대장과 모델 판본 불일치")
    if code == "A05":
        require(len(result["models"]) == 2, "검색 요건 해석 2개 필요")
    linked = set()
    for model in result["models"]:
        raw = regular(checked_path(folder / "models" / (model["id"]+".egl")))
        require(sha256(raw).hexdigest() == model["modelSha256"], "실행 중 모델 변경")
        ir = compile_source(raw.decode("utf-8-sig"))
        model["ruleSources"] = {r["id"]: r["unitIds"] for r in ir["rules"]}
        for refs in model["ruleSources"].values():
            linked.update(refs)
    counts = coverage(code, spec["inventory"], lock["units"], pages, linked)
    mismatches = [m["id"]+"/"+c["id"] for m in result["models"] for c in m["cases"]
                  if c["verdict"] == "MISMATCH"]
    inputs = {}
    observations = {}
    for model in result["models"]:
        cases = {c["id"]: c for c in model["cases"]}
        signature = {k: json.dumps(c["input"], sort_keys=True) for k, c in cases.items()}
        require(not inputs or signature == inputs, "해석 간 사건 입력 불일치")
        inputs = signature
        for k, case in cases.items():
            observations.setdefault(k, {})[model["id"]] = case["actual"]
    differences = {k: values for k, values in observations.items()
                   if None not in values.values() and len({tuple(v) for v in values.values()}) > 1}
    return dict(coverage=counts, comparison=result, mismatches=mismatches,
                interpretationDifferences=differences)


def run(root, digest, revision):
    plan = read(root / "plan.json", digest)
    fields(plan, {"sourceSha256", "ledgerSha256", "ranges"})
    require(isinstance(plan["ranges"], dict) and plan["ranges"].keys() == SCOPES.keys(), "개발 범위 4개 필요")
    ledger = read(root / "ledger.json", plan["ledgerSha256"])
    require(ledger["scope"] == "MATCH" and ledger["sourceSha256"] == plan["sourceSha256"] == KR7
            and ledger["edition"] == "KR7_20260312", "검증된 KR7 원본 대장 필요")
    pages = {r["original"]: r["printed"] for r in ledger["pages"]}
    require(len(pages) == len(ledger["pages"]) and set.union(*SCOPES.values()) <= pages.keys(),
            "원본 대장 쪽 중복·누락")
    ranges = {}
    for code, spec in plan["ranges"].items():
        entry = ranges[code] = dict(execution="NOT_RUN", replay="NOT_RUN")
        try:
            first = trial(root / code, code, spec, pages, ledger["edition"])
            entry.update(execution="RAN", **first)
            repeated = trial(root / code, code, spec, pages, ledger["edition"])
            require(encode(first) == encode(repeated), "실행과 재생 결과 불일치")
            entry["replay"] = "MATCH"
        except ERRORS as error:
            entry["execution" if entry["execution"] == "NOT_RUN" else "replay"] = "FAILED"
            entry["error"] = str(error)
    return dict(planSha256=digest, revision=revision, ranges=ranges, fieldReview="NOT_RUN",
                firstResponse="NOT_RUN", witnessReplay="NOT_RUN",
                independentScore=None, reason="개발 실행 전용. 진단관 대조와 최초 대화 성적 별도")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--sha256", required=True, help="별도 보존한 plan.json SHA-256")
    parser.add_argument("--revision", choices=("development", "human-correction", "tool-fix"), required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        root, out = checked_path(args.input), checked_path(args.out)
        require(not out.is_relative_to(root), "입력 밖 새 경로 필요")
        result = run(root, args.sha256, args.revision)
        out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with out.open("xb") as stream:
            stream.write(encode(result))
        errors = {k: r["error"] for k, r in result["ranges"].items() if "error" in r}
        print(json.dumps(dict(errors=errors, fieldReview=result["fieldReview"]), ensure_ascii=False))
        return 2 if errors else 3
    except ERRORS as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
