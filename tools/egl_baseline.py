"""Run prepared EGL samples. Only numeric metrics and anonymous IDs leave the workspace."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

if __package__:
    from . import batches, compare, egl, logica, source_map, validate_bundle as bundle
else:
    import batches, compare, egl, logica, source_map, validate_bundle as bundle

SCHEMA = json.loads((bundle.ROOT / "schema/egl-baseline.schema.json").read_bytes())
STATUSES = SCHEMA["$defs"]["row"]["properties"]["status"]["enum"]


def require(ok):
    if not ok:
        raise ValueError("표본 정의 또는 근거 불일치")


def check_source(sample, edition, units, span):
    loc = sample["location"]
    require(edition == sample["edition"] and set(loc["unitIds"]) <= set(units)
            and (loc["start"], loc["end"]) == span)


def comparison(left, right):
    result = compare.compare(left, right, at="P14")
    if result["status"] != "ENUMERATED":
        return {}
    return dict(cases=result["cases"], effect=result["counts"]["effect"],
                basisOnly=result["counts"]["basisOnly"])


def review(sample):
    root = bundle.checked_path(sample["input"])
    with TemporaryDirectory(dir=".") as folder:
        out = Path(folder).resolve().relative_to(Path.cwd()) / "bundle"
        logica.review(root, out)
        manifest, files = logica.verify(out, replay=True)
    span = manifest["requested"]
    units = bundle.decode(files, "source-map.jsonl")
    check_source(sample, manifest["edition"], [u["unitId"] for u in units], (span["start"], span["end"]))
    questions = bundle.decode(files, "checks.json")
    runs = bundle.decode(files, "run.json")["checks"]
    witnesses = bundle.decode(files, "witnesses.jsonl")
    findings = bundle.decode(files, "diagnostics.json")
    unknown = sum(r["status"] != "ENUMERATED" for r in runs)
    mapped = sum(bool(u["ruleIds"]) for u in units)
    metrics = dict(questions=len(runs), unknown=unknown, units=len(units), mapped=mapped,
                   excluded=len(units)-mapped, witnesses=len(witnesses))
    if not unknown and runs:
        metrics["findings"] = len(findings)
    if "translation-audit.json" in files:
        metrics["candidates"] = len(bundle.decode(files, "translation-audit.json")["candidates"])
    if "compare" in sample:
        pair = sample["compare"]
        qids = {q["questionId"] for q in questions if q["compare"] == pair}
        require(qids)
        if "firstEffect" in sample and not unknown:
            case = sample["firstEffect"]
            metrics["effectMatch"] = int(any(
                w["questionId"] in qids and w["description"] == "effect"
                and w["input"] == case["input"]
                and all(sorted(w[k]) == sorted(case[k]) for k in ("before", "after"))
                for w in witnesses
            ))
        metrics.update(comparison(*(bundle.decode(files, f"ir/{key}.json") for key in pair)))
        for key, label in zip(pair, ("beforeConflicts", "afterConflicts")):
            ids = {q["questionId"] for q in questions if not q["compare"] and q["model"] == key}
            if ids and not unknown:
                metrics[label] = sum(d["questionId"] in ids and d["code"] == "LOG-001" for d in findings)
    status = "PASS" if manifest["status"] == "complete" else "PARTIAL"
    return metrics, "UNKNOWN" if unknown else status, True, "run.json"


def notice(sample):
    root = Path("examples")
    left, right = (egl.load(bundle.checked_path(root / name)) for name in ("notice.egl", "notice-mutant.egl"))
    check_source(sample, left["edition"], [], (801, 801))
    metrics = comparison(left, right)
    status = "PASS" if metrics else "UNKNOWN"
    metrics["irMatch"] = int(left == batches.read(root / "notice.ir.json"))
    return metrics, status, False, "notice.ir.json"


def translation(sample):
    root = bundle.checked_path("examples/translation")
    require(not any(p.is_symlink() for p in root.rglob("*")))
    units, facts, progress, models = source_map.read_translation(root)
    source_map.validate(units, facts, progress, models)
    check_source(sample, next(iter(models.values()))["edition"], [u["unitId"] for u in units], (1, 1))
    coverage = source_map.audit(units, progress, models)
    result = source_map.inspect_translation(units, progress, models)
    metrics = dict(units=coverage["total"], mapped=len(coverage["formalized"]),
                   excluded=len(coverage["excluded"]), held=len(coverage["held"]),
                   candidates=len(result["candidates"]))
    if any(c["status"] == "UNKNOWN" for c in result["checks"]):
        return metrics, "UNKNOWN", False, "progress.json"
    metrics["differences"] = sum(c["different"] for c in result["checks"])
    complete = coverage["status"] == result["status"] == "complete"
    return metrics, "PASS" if complete else "PARTIAL", False, "progress.json"


def resume(sample):
    root = Path("tests/fixtures/resume")
    plan = batches.read(root / "plan.json")
    digest = batches.fingerprint(root / "source.txt")
    rows = [batches.read(root / f"{b['id']}.json") for b in batches.check_plan(plan, digest).values()]
    check_source(sample, plan["edition"], [u["unitId"] for b in rows for u in b["units"]],
                 (1, plan["pageCount"]))
    first = batches.advance(plan, digest, rows[:1])
    after = batches.advance(plan, digest, rows[1:], first)
    identical = after == batches.advance(plan, digest, rows)
    info = after["integration"]
    metrics = dict(identical=int(identical), pending=len(info.get("pendingBatches", [])),
                   conflicts=len(info["crossBatchConflicts"]))
    status = "PASS" if info["wholeDocument"] == "ENUMERATED" else "PARTIAL"
    return metrics, "UNKNOWN" if info["status"] == "UNKNOWN" else status, identical, "integration"


RUNNERS = dict(review=review, notice=notice, translation=translation, resume=resume)


def measure(sample):
    loc = sample["location"]
    require(loc["start"] <= loc["end"])
    expected = sample.get("expected")
    row = dict(id=sample["id"], kind=sample["kind"], expected=expected, actual=None,
               matches=None, status="NOT_RUN", replayed=False, evidence="none")
    if sample["reading"] != "prepared":
        require(not (sample.keys() & {"input", "compare", "expected", "firstEffect"}))
        if sample["reading"] == "held":
            row["status"] = "PARTIAL"
        return row
    require(expected and ("input" in sample) == (sample["kind"] == "review"))
    require("compare" not in sample or sample["kind"] == "review")
    require(("firstEffect" in sample) == ("effectMatch" in expected))
    if "firstEffect" in sample:
        require("compare" in sample and expected["effectMatch"] == 1)
    actual, status, replayed, evidence = RUNNERS[sample["kind"]](sample)
    matches = all(actual.get(k) == v for k, v in expected.items())
    if not matches and status != "UNKNOWN":
        status = "MISMATCH"
    return dict(row, status=status, matches=None if status == "UNKNOWN" else matches,
                actual=actual, replayed=replayed, evidence=evidence)


def run(samples, dest):
    path = bundle.checked_path(Path(samples) / "samples.json")
    dest = bundle.checked_path(dest)
    require(path.is_file() and not dest.exists())
    spec = batches.read(path)
    bundle.schema_check(bundle.Draft202012Validator(SCHEMA), spec)
    items = spec["samples"]
    require(len({i["id"] for i in items}) == len(items))
    rows = [measure(i) for i in items]
    counts = {s: sum(r["status"] == s for r in rows) for s in STATUSES}
    report = dict(version="P14", rows=rows, counts=counts)
    validator = bundle.Draft202012Validator({"$defs": SCHEMA["$defs"], "$ref": "#/$defs/report"})
    bundle.schema_check(validator, report)
    lines = ["# EGL 0.1 표본 검증 결과", "", " · ".join(f"{k} {n}" for k, n in counts.items()), "",
             "기대값과 일치해도 미판독·미검증 범위가 남으면 부분 처리다. — 표시는 미측정이다.", "",
             "| 표본 | 검사 | 상태 | 기대 일치 | 재생·재개 확인 | 측정값 |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        metrics = ", ".join(f"{k}={n}" for k, n in (r["actual"] or {}).items())
        match = {True: "일치", False: "불일치", None: "—"}[r["matches"]]
        lines.append(f"| {r['id']} | {r['kind']} | {r['status']} | {match} | "
                     f"{'확인' if r['replayed'] else '—'} | {metrics or '—'} |")
    dest.mkdir(mode=0o700, parents=True)
    (dest / "baseline.json").write_bytes(bundle.encode(report))
    (dest / "baseline.md").write_text("\n".join(lines)+"\n", encoding="utf8")
    return counts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        counts = run(args.samples, args.out)
    except (ValueError, OSError, KeyError, RecursionError):
        print("표본 정의, 입력 자료, 재생 검증 또는 출력 경로를 확인하세요.", file=sys.stderr)
        return 2
    print(json.dumps(counts))
    return 0 if counts["PASS"] == sum(counts.values()) else 3


if __name__ == "__main__":
    sys.exit(main())
