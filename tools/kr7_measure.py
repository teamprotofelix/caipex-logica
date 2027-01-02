"""Private development measurements. A sample never certifies a whole interval."""
import argparse
import json
import re
from collections import Counter
from time import perf_counter

if __package__:
    from . import batches, field_pilot, intake, typed_bundle
    from .logica import write_tree
    from .model_bundle import regular
    from .validate_bundle import checked_path, decode, encode, require, typed_inputs, typed_snapshot
else:
    import batches, field_pilot, intake, typed_bundle
    from logica import write_tree
    from model_bundle import regular
    from validate_bundle import checked_path, decode, encode, require, typed_inputs, typed_snapshot


def assign(spans, pages, samples):
    """Reconcile page order, ownership and the independent sample denominator."""
    require(isinstance(samples, dict) and samples and samples.keys() <= spans.keys(), "표본 구간 오류")
    owners = set()
    rows = {}
    cursor = 0
    for bid, span in spans.items():
        require(span["start"] == cursor+1 and span["end"] >= span["start"], "구간 경계 오류")
        group = pages[cursor:span["end"]]
        numbers = list(range(cursor+1, span["end"]+1))
        require([p["original"] for p in group] == numbers and all(p["batch"] == bid for p in group),
                "쪽 중복·누락 또는 배정 오류")
        cursor = span["end"]
        spec = samples.get(bid, {})
        require(isinstance(spec, dict) and (bid not in samples or set(spec) in (
            {"units"}, {"units", "printed", "item", "quote", "facts", "expected"})), "표본 필드 오류")
        units = spec.get("units", {})
        require(isinstance(units, dict) and (units or bid not in samples)
                and not owners.intersection(units) and all(re.fullmatch(r"S[0-9]+", u) for u in units)
                and all(type(n) is int and n in numbers for n in units.values()),
                "표본 중복·위치 오류")
        owners.update(units)
        rows[bid] = dict(start=numbers[0], end=cursor, planned=len(units),
                         checkImage=[p["original"] for p in group if p["checkImage"]],
                         execution="NOT_RUN", replay="NOT_RUN", missing=None, fullMissing=None,
                         translationSeconds=None, humanReviewSeconds=None, limits=None)
    require(cursor == len(pages), "배정 밖 페이지")
    return rows


def measure(row, stage, function, *args):
    start = perf_counter()
    try:
        return function(*args)
    finally:
        row[stage+"Seconds"] = round(perf_counter()-start, 6)


def sample(folder, out, spec, row, pages, held, locked):
    planned = spec["units"]
    row["unverified"] = sorted(planned)
    stage = "preparation"
    try:
        inputs = typed_snapshot(folder)
        meta, units, case = typed_inputs(inputs)
        require(meta["edition"] == "KR7_20260312", "판본 불일치")
        row["missing"] = sorted(planned.keys()-units.keys())
        row["unverified"] = sorted(planned.keys() & units.keys())
        require(units.keys() <= planned.keys(), "계획 밖 원문")
        for uid, u in units.items():
            n = planned[uid]
            require(u["pages"] == dict(start=n, end=n) and u["printed"] == pages[n-1]["printed"],
                    "표본 위치 불일치")
            if uid in locked:
                require(all(u[k] == locked[uid][k] for k in ("quote", "item")), "기존 인용 변경")
                require("exclude" not in locked[uid] or u["excludedReason"], "제외 원문 모델 연결")
            require(uid not in held or u["excludedReason"], "보류 원문 모델 연결")
        if "expected" in spec:
            require(len(planned) == len(units) == 1, "새 사건은 계획한 원문 한 단위 필요")
            require(json.dumps(spec["facts"], sort_keys=True) == json.dumps(case, sort_keys=True)
                    and isinstance(spec["expected"], list) and all(isinstance(x, str) for x in spec["expected"]), "가상 사건 변경")
            unit = next(iter(units.values()))
            require(all(unit[k] == spec[k] for k in ("quote", "printed", "item")), "인용 변경")
        # Publish coverage and comparison together only after the stored bundle replays.
        verified = dict(held=sorted(held.intersection(units)),
                        excluded=sorted(k for k, v in units.items() if v["excludedReason"] and k not in held),
                        linked=sorted(k for k, v in units.items() if not v["excludedReason"]))
        stage = "execution"
        manifest, data = measure(row, stage, typed_bundle.generate, inputs, False, True)
        run = decode(data, "run.json")
        row.update(execution="RAN", status=manifest["status"], runId=manifest["runId"],
                   diagnostics=len(decode(data, "diagnostics.json")),
                   witnesses=len(decode(data, "witnesses.jsonl")),
                   limits={k: run[k] for k in ("status", "reasons", "reason", "unexercised",
                                                "depthReached", "prefixes") if k in run},
                   context=decode(data, "delivery.json")["context"])
        if "expected" in spec:
            result = run["caseResult"]
            actual = sorted(result["outputs"])
            row["actual"] = actual
            unknown = result["status"] != "COMPATIBLE" or None in result["activation"].values()
            verified["comparison"] = ("UNKNOWN" if unknown else
                                      "MATCH" if actual == sorted(spec["expected"]) else "MISMATCH")
        write_tree(out, data)
        stage = "replay"
        _, regenerated = measure(row, stage, typed_bundle.verify, out, folder)
        require(regenerated == data, "재생 시 입력 또는 결과 변경")
        row.update(replay="MATCH", replayed=row["witnesses"], unverified=[], **verified)
    except field_pilot.ERRORS as error:
        row.update(failedStage=stage, error=str(error))
        row[stage] = "FAILED"


def run(pdf, excerpt, pilot, root, digest, out):
    plan = field_pilot.read(root / "plan.json", digest)
    require(plan["sourceSha256"] == batches.KR7, "KR7 계획 필요")
    source = regular(pdf)
    layout = batches.kr7_plan("1", "A")
    stats = dict(status="PARTIAL", planSha256=digest, sourceSha256=batches.KR7,
                 fullUnitCount=None, fullMissing=None, independentReview="NOT_RUN")
    old = field_pilot.read(pilot / "plan.json", plan["pilotSha256"])
    original = field_pilot.read(pilot / "ledger.json", old["ledgerSha256"])
    fresh = measure(stats, "excerpt", intake.inspect, source, layout, original["request"], regular(excerpt))
    require(fresh == original and fresh["scope"] == "MATCH", "발췌 대장 재확인 실패")
    baseline = measure(stats, "pilot", field_pilot.run, pilot, plan["pilotSha256"], "development")
    inventory = {uid: u["page"] for scope in old["ranges"].values() for uid, u in scope["inventory"].items()}
    locked = {}
    for code, scope in old["ranges"].items():
        lock = field_pilot.read(pilot / code / "lock.json", scope["lockSha256"])
        for unit in lock["units"]:
            require(unit["unitId"] not in locked, "범위 간 S번호 중복")
            uid = unit["unitId"]
            locked[uid] = {k: unit[k] for k in ("quote", "item")}
            entry = scope["inventory"].get(uid, {})
            if "exclude" in entry:
                locked[uid]["exclude"] = entry["exclude"]
    held = {uid for scope in old["ranges"].values() for uid, u in scope["inventory"].items() if "hold" in u}
    ledger = measure(stats, "intake", intake.inspect, source, layout)
    require(ledger["scope"] == "MATCH", "전체 원본 판독 실패")
    rows = assign(batches.check_plan(layout, batches.KR7), ledger["pages"], plan["samples"])
    for spec in plan["samples"].values():
        require("expected" in spec or spec["units"].keys() <= locked.keys(), "새 표본은 예상 사건 필요")
    registered = {uid: n for spec in plan["samples"].values() for uid, n in spec["units"].items()}
    require(inventory.items() <= registered.items(), "기존 발췌 목록 누락 또는 위치 변경")
    inputs = checked_path(root / "inputs")
    require({p.name for p in inputs.iterdir()} <= plan["samples"].keys(), "미등록 입력")
    require(not out.is_relative_to(root) and not out.is_relative_to(pilot), "별도 출력 경로 필요")
    write_tree(out, {"pages.json": encode(ledger), "pilot.json": encode(baseline)})
    for bid, spec in plan["samples"].items():
        sample(inputs / bid, out / bid, spec, rows[bid], ledger["pages"], held, locked)
    stats.update(pages=len(ledger["pages"]), batches=len(rows),
                 execution=dict(Counter(r["execution"] for r in rows.values())),
                 imageChecks=sum(len(r["checkImage"]) for r in rows.values()),
                 planned=sum(r["planned"] for r in rows.values()),
                 sampleCounts={key: sum(len(r[key]) for r in rows.values() if r.get(key) is not None)
                               for key in ("linked", "excluded", "held", "missing", "unverified")},
                 comparisons=dict(Counter(r["comparison"] for r in rows.values() if "comparison" in r)),
                 witnesses=sum(r.get("witnesses", 0) for r in rows.values()),
                 replayed=sum(r.get("replayed", 0) for r in rows.values()),
                 failed=[b for b, r in rows.items() if "failedStage" in r],
                 pilotFailed=[k for k, r in baseline["ranges"].items() if r["replay"] != "MATCH"])
    require(sum(stats["sampleCounts"].values()) == stats["planned"], "표본 집계 불일치")
    with (out / "measurement.json").open("xb") as stream:
        stream.write(encode(dict(summary=stats, batches=rows)))
    return stats


def main(argv=None):
    parser = argparse.ArgumentParser()
    for key in ("pdf", "excerpt", "pilot", "input", "sha256", "out"):
        parser.add_argument("--"+key, required=True)
    args = parser.parse_args(argv)
    try:
        stats = run(*(checked_path(p) for p in (args.pdf, args.excerpt, args.pilot, args.input)),
                    args.sha256, checked_path(args.out))
        print(encode(stats).decode())
        return 2 if stats["failed"] or stats["pilotFailed"] else 3
    except field_pilot.ERRORS as error:
        print("FAILED", error)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
