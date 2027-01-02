"""Run from the extracted kit root with python3 -S tests/offline.py."""
import hashlib
import json
from pathlib import Path
import subprocess
from shutil import copytree
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def execute(*args, expected=0):
    proc = subprocess.run([sys.executable, "-S", *args], capture_output=True, encoding="utf-8")
    if proc.returncode != expected:
        raise RuntimeError(proc.stderr)
    return json.loads(proc.stdout)


def check():
    layout = execute("tools/source_map.py", "examples/layout", "--layout", "examples/layout/ledger.json",
                     "--reference", "examples/layout/layout.json", "--sha256",
                     "b210db61c8b324c26cc5d9597fc2314839bc28c8dafcb3d73db6b2b55987a1ce")
    if layout["layoutUnits"] != 11 or layout["blockedRuleUnits"] or layout["status"] != "complete":
        raise ValueError("판독 기준 대조 오류")
    rev = "examples/compiler/revision"
    comparison = execute("tools/revision.py", rev+"-before.egl", rev+"-after.egl", rev+".json", expected=3)
    if comparison["pending"] != ["접수일미상", "흠결미상"] or comparison["cases"]["경과규정"]["selected"] != "before":
        raise ValueError("경과규정 대조 오류")
    refs = execute("tools/authorities.py", "examples/translation", "examples/authorities.json", expected=3)
    if refs["results"][1]["codes"] != ["EDITION_MISMATCH", "MOVED"] or len(refs["missingCitations"]) != 4:
        raise ValueError("법적 근거 대조 오류")
    terms = execute("tools/concepts.py", "examples/translation", "examples/concepts.json", expected=3)
    if terms["pending"] != ["R2"] or terms["findings"][0]["code"] != "EMPTY_CONCEPT":
        raise ValueError("개념 관계 재현 오류")
    temporal = "examples/compiler/temporal"
    result = execute("tools/egl.py", temporal+".egl", "--temporal", temporal+".case.json")
    if result["complete"] or {f["kind"] for f in result["findings"]} != {
            "MISSING_PREDECESSOR", "LATE", "DEADLOCK", "CYCLE"}:
        raise ValueError("한도 내 절차 경로 재현 오류")
    proc = "examples/compiler/procedure"
    for suffix, status in [("", "COMPLETED"), ("-skip", "REJECTED"), ("-stop", "BLOCKED")]:
        run = execute("tools/egl.py", proc+".egl", "--trace", proc+suffix+".case.json")
        if run["status"] != status or run["structurallyUnreachable"] != ["미연결"]:
            raise ValueError("절차 재생 오류")
    with TemporaryDirectory(dir=".") as temp:
        folder = Path(temp).resolve().relative_to(Path.cwd())
        sample = Path("examples/inventory")
        frozen = execute("tools/inventory.py", "freeze", "--ledger", sample/"ledger.json",
                         "--plan", sample/"plan.json", "--units", sample/"units.jsonl",
                         "--review", sample/"review.json", "--out", folder/"lock")
        for name, expected in (("source-map", 0), ("missing", 3)):
            audit51 = execute("tools/inventory.py", "check", "--inventory", folder/"lock",
                              "--sha256", frozen["sha256"], "--map", sample/(name+".jsonl"),
                              "--out", folder/name, expected=expected)
            if audit51["missing"] != (["S01"] if expected else []) or not audit51["exportable"]:
                raise ValueError("원문 목록 대조 오류")
        bundle = Path(temp).resolve().relative_to(Path.cwd()) / "procedure"
        execute("tools/logica.py", "review", "--input", proc+".egl", "--case", proc+".case.json",
                "--out", bundle)
        execute("tools/logica.py", "replay", "--bundle", bundle)
        search = bundle.parent / "temporal"
        execute("tools/logica.py", "review", "--input", temporal+".egl", "--case", temporal+".case.json",
                "--out", search, expected=3)
        execute("tools/logica.py", "replay", "--bundle", search, expected=3)
        proof = bundle.parent / "proof"
        execute("tools/logica.py", "review", "--evidence", "--input", temporal+".egl",
                "--case", temporal+".case.json", "--out", proof, expected=3)
        execute("tools/logica.py", "replay", "--bundle", proof, expected=3)
        rows = json.loads((proof/"evidence.json").read_bytes())["rows"]
        if len(rows) != 5 or rows[0]["reduced"]["facts"]["우회"] is not True:
            raise ValueError("절차 반례 근거 오류")
    impact = ("tools/impact.py", "examples/compiler/impact-before.egl", "examples/compiler/impact-after.egl")
    scoped, full = execute(*impact), execute(*impact, "--full")
    if (scoped["verification"] != full["verification"] or scoped["reusedRules"] != ["R2"]
            or scoped["replayed"] != ["LOG-001 사건/담당자/통지"]):
        raise ValueError("개정 영향 재검사 불일치")
    bounded = execute("tools/solve.py", "examples/compiler/exists.egl", "--exists", "R1", "R2",
                      "--bounds", '{"일수":[0,30]}', "--strategy", "auto")
    if bounded["status"] != "SAT" or bounded["witness"]["일수"] != 7 or not bounded["replay"]["conflicts"]:
        raise ValueError("유한 질문과 원본 재생 불일치")
    limited = execute("tools/solve.py", "examples/compiler/receipt.egl", "--exists", "R1", expected=3)
    if limited["status"] != "NOT_RUN" or not limited["reason"]:
        raise ValueError("오프라인 검증기 부재 표시 오류")
    index = json.loads(Path("KIT.json").read_text(encoding="utf-8"))
    if index["channel"] != "candidate" or index["gates"]["stable"] is not False:
        raise ValueError("후보판 상태 확인 필요")
    for lang, support in index["compatibility"].items():
        for version, example in support["examples"].items():
            ir = execute("tools/egl.py", example, "--ir")
            if ir.get("irVersion", ir.get("version")) != version or ir.get("languageVersion", "0.1") != lang:
                raise ValueError(f"호환표와 컴파일 결과 불일치 {example}")
    for name, digest in index["files"].items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"해시 불일치 {name}")
    audit = execute("tools/source_map.py", "examples/translation", "--audit", expected=3)
    if (audit["status"] != "partial" or set(audit["held"]) != {"S14"}
            or len(audit["formalized"]) != 9 or audit["missing"] or audit["orphanRules"]):
        raise ValueError("원문 추적 결과 오류")
    translation = execute("tools/source_map.py", "examples/translation", "--translation", expected=3)
    if ([(r["ruleId"], r["different"]) for r in translation["checks"]] !=
            [("A1", 0), ("A8", 0), ("B8", 256)]
            or [c["code"] for c in translation["candidates"]] != ["TRN-003"]):
        raise ValueError("번역 대조 결과 오류")
    scaled = execute("tools/egl.py", "examples/scaling/independent.egl",
                     "--checks", "examples/scaling/independent.checks.json")["questions"]["Q1"]
    if (scaled["status"] != "ENUMERATED" or scaled["cases"] != 589824
            or scaled["domain"]["visited"] != 52 or scaled["domain"]["replayed"] != 2
            or any(len(hit["input"]) != 20 for hit in scaled["firstWitness"].values())):
        raise ValueError("독립 탐색 결과 오류")
    sample = "examples/compiler/receipt.egl"
    saved = "examples/compiler/receipt.ir.json"
    if execute("tools/egl.py", sample, "--verify-ir", saved)["status"] != "MATCH":
        raise ValueError("IR v2 재생 오류")
    for facts, active in (({"접수": True}, None), ({"접수": True, "철회": False}, True),
                          ({"접수": True, "철회": True}, False)):
        case = execute("tools/egl.py", sample, "--facts", json.dumps(facts))
        if case["activation"]["R1"] is not active:
            raise ValueError("IR v2 발동 오류")
    if case["evidence"]["R2"]["unitIds"] != ["S02"]:
        raise ValueError("IR v2 근거 오류")
    execute("tools/egl.py", "examples/notice.egl", "--v2", "--ir")
    claims = Path("examples/compiler/claims.egl")
    facts = claims.with_suffix(".case.json").read_text(encoding="utf8")
    case = execute("tools/egl.py", claims, "--facts", facts)
    if case["activation"] != {"R1": True, "R2": False}:
        raise ValueError("청구항별 발동 불일치")
    sets = Path("examples/compiler/sets.egl")
    facts = sets.with_suffix(".case.json").read_text(encoding="utf8")
    case = execute("tools/egl.py", sets, "--facts", facts)
    if case["activation"] != {"R1": False, "R2": True, "R3": False} or case["quantifiers"][2]["lower"] != 1:
        raise ValueError("집합 수량자 결과 불일치")
    model = Path("examples/compiler/deadlines.egl")
    facts = model.with_suffix(".case.json").read_text(encoding="utf8")
    bundle = execute("tools/egl.py", model, "--facts", facts, "--bundle")
    if bundle["result"]["deadlines"]["마감"]["due"] != "2024-03-04":
        raise ValueError("달력 조정 오류")
    model = Path("examples/compiler/derived.egl")
    facts = model.with_suffix(".case.json").read_text(encoding="utf8")
    result = execute("tools/egl.py", model, "--facts", facts)
    if result["activation"] != {"R1": True, "R2": None} or result["actualActs"]["통지기록"]["value"] is not None:
        raise ValueError("통지 의무와 실제 행위 구분 오류")
    model = Path("examples/compiler/exceptions.egl")
    facts = model.with_suffix(".case.json").read_text(encoding="utf8")
    result = execute("tools/egl.py", model, "--facts", facts, "--bundle")["result"]
    if result["activation"] != {"R1": False, "R2": False, "R3": True} or set(result["suppressed"]) != {"R1", "R2"}:
        raise ValueError("재예외와 억제 근거 불일치")
    model = Path("examples/compiler/modalities.egl")
    witness = execute("tools/egl.py", model)["firstWitness"]
    key, = witness
    result = execute("tools/egl.py", model, "--facts", json.dumps(witness[key]))
    if key != "LOG-001 사건/신청인/제출/증명서/접수시 R1/R3" or result["conflicts"] != [key]:
        raise ValueError("양태 충돌 반례 재현 실패")
    fixture = Path("tests/fixtures/review/basic")
    ir = execute("tools/egl.py", fixture / "models/A/main.egl", "--ir")
    with TemporaryDirectory(dir=".") as folder:
        out = Path(folder).resolve().relative_to(Path.cwd()) / "example"
        baseline = out.parent / "baseline"
        counts = execute("tools/egl_baseline.py", "--samples", "tests/fixtures/egl-baseline",
                         "--out", baseline, expected=3)
        rows = json.loads((baseline / "baseline.json").read_bytes())["rows"]
        if (counts != dict(PASS=3, MISMATCH=0, PARTIAL=2, UNKNOWN=0, NOT_RUN=4)
                or len(rows) != 9 or not all(r["matches"] for r in rows[:5])
                or not (baseline / "baseline.md").is_file()):
            raise ValueError("EGL 기준 표본 결과 오류")
        gaps = out.parent / "gaps"
        counts = execute("tools/egl_gap_map.py", "--samples", "tests/fixtures/egl-baseline/samples.json",
                         "--gaps", "tests/fixtures/egl-gap-map/gaps.json", "--out", gaps, expected=3)
        report = json.loads((gaps / "gap-map.json").read_bytes())
        if (counts != report["sampleCounts"] or sum(counts.values()) != 9
                or sum(report["unitCounts"].values()) != 11 or counts["미지원"] != 1
                or report["controls"][1]["different"] != [1, 2] or not (gaps / "gap-map.md").is_file()):
            raise ValueError("EGL 표현 한계 검토 결과 오류")
        d = Path("tests/fixtures/resume")
        cmd = ["tools/batches.py", "--source", d / "source.txt", "--plan", d / "plan.json", "--audit",
               "--inventory", d / "inventory.json"]
        first = execute(*cmd, "--batch", d / "B003.json", "--out", out.parent / "cut", expected=3)
        resumed = execute(*cmd, "--resume", out.parent / "cut", "--batch", d / "B001.json",
                          "--batch", d / "B002.json", "--out", out.parent / "after", expected=3)
        once = execute(*cmd, "--batch", d / "B001.json", "--batch", d / "B002.json", "--batch", d / "B003.json",
                "--out", out.parent / "once", expected=3)
        if (once["coverage"] != resumed["coverage"] or resumed["coverage"]["totals"]["unreadable"] != 1
                or first["coverage"]["totals"]["missing"] != 2
                or first["integrity"] != resumed["previousIntegrity"] or first["enumeratedBatches"]
                or resumed["enumeratedBatches"] != ["B001", "B003"]
                or resumed["withoutEnumeration"] != ["B002"] or resumed["wholeDocument"] != "NOT_RUN"
                or resumed["crossBatchConflicts"][0]["batches"] != ["B001", "B003"]
                or (out.parent / "after").read_bytes() != (out.parent / "once").read_bytes()):
            raise ValueError("장 간 재검사 또는 중단 복구 오류")
        typed = out.parent / "segments"
        copytree("tests/fixtures/typed/procedure", typed / "B001")
        plan = out.parent / "segments.json"
        plan.write_text(json.dumps(dict(sourceSha256=hashlib.sha256((d / "source.txt").read_bytes()).hexdigest(),
                                        edition="가상_통지절차", dictionaryVersion="1", interpretationId="A",
                                        pageCount=1, batches=[dict(id="B001", section="가상", start=1, end=1)])))
        cmd = ["tools/batches.py", "--source", d / "source.txt", "--plan", plan, "--typed", typed, "--audit"]
        first = execute(*cmd, "--out", out.parent / "typed-cut", expected=3)
        resumed = execute(*cmd, "--resume", out.parent / "typed-cut", "--trusted-integrity", first["integrity"],
                          "--out", out.parent / "typed-after", expected=3)
        if resumed["reused"] != ["B001"] or resumed["integrity"] != first["integrity"]:
            raise ValueError("확장 구간 복구 실패")
        for example in ("claims", "sets", "deadlines", "derived", "exceptions", "modalities", "procedure", "temporal", "context"):
            src = Path("tests/fixtures/typed") / example
            dest = out.parent / ("typed-" + example)
            code = 3 if example in ("deadlines", "derived", "temporal", "context") else 0
            execute("tools/logica.py", "review", "--input", src, "--out", dest, "--delivery", expected=code)
            execute("tools/logica.py", "replay", "--bundle", dest, "--trusted", src, expected=code)
            if not json.loads((dest / "trace.json").read_bytes())["byUnit"]:
                raise ValueError("원문 연결 누락")
        cases = Path("tests/fixtures/cases")
        lock = out.parent / "frozen.json"
        frozen = execute("tools/translation_cases.py", "freeze", "--source", cases / "source-map.jsonl",
                         "--table", cases / "table.json", "--out", lock)
        comparison = out.parent / "comparison.json"
        execute("tools/translation_cases.py", "check", "--lock", lock, "--sha256", frozen["sha256"],
                "--models", cases / "models", "--out", comparison, expected=3)
        score = json.loads(comparison.read_bytes())["models"][0]
        if score["scored"] != 5 or score["mismatchRate"] != 0 or score["counts"]["UNCONFIRMED"] != 1:
            raise ValueError("예상 사건 대조 오류")
        pilot = execute("tools/pilot.py", "--input", "tests/fixtures/pilot/conflict",
                        "--out", out.parent / "pilot")
        if (pilot["findings"] != ["LOG-001"] or pilot["status"] != "complete"
                or pilot["toolCommit"] != json.loads(Path("KIT.json").read_bytes())["commit"]):
            raise ValueError("발췌문 충돌 또는 도구 커밋 오류")
        execute("tools/logica.py", "review", "--input", fixture, "--out", out)
        for cmd in ("validate", "replay"):
            execute("tools/logica.py", cmd, "--bundle", out)
        execute("tools/logica.py", "pack", "--bundle", out, "--out", out.with_suffix(".zip"))
        with ZipFile(out.with_suffix(".zip")) as archive:
            if archive.testzip() or json.loads(archive.read("ir/A/main.json")) != ir:
                raise ValueError("IR 또는 ZIP 오류")
            findings = json.loads(archive.read("diagnostics.json"))
            if [d["code"] for d in findings] != ["LOG-001"] or "가상 사건" not in archive.read("report.md").decode():
                raise ValueError("진단 결과 오류")
            front = archive.read("report.md").decode().split("## 원문 대응")[0]
            if not all(term in front for term in ("S01 PDF", "W1", "UNCONFIRMED", "같은 사건의 비교 후")):
                raise ValueError("첫 장 근거 누락")
            # Only extract the archive generated above from the bundled synthetic fixture.
            with TemporaryDirectory(dir=".") as clean:
                result = Path(clean).resolve().relative_to(Path.cwd()) / "result"
                archive.extractall(result)
                execute("tools/logica.py", "replay", "--bundle", result)
        migrated = out.parent / "migrated"
        converted = execute("tools/logica.py", "migrate", "--input", fixture, "--out", migrated)
        if converted["models"]["models/A/main.egl"]["allowed"] != 4:
            raise ValueError("이관 사건 수 오류")
        for i, model in enumerate((migrated, Path("examples/compiler/modalities.egl"))):
            folder = out.parent / f"modern{i}"
            execute("tools/logica.py", "review", "--input", model, "--out", folder)
            execute("tools/logica.py", "validate", "--bundle", folder)
            archive = folder.with_suffix(".zip")
            execute("tools/logica.py", "pack", "--bundle", folder, "--out", archive)
            clean = out.parent / f"replay{i}"
            with ZipFile(archive) as zipped:
                zipped.extractall(clean)
            execute("tools/logica.py", "replay", "--bundle", clean)
            if "LOG-001" not in (clean/"diagnostics.json").read_text(encoding="utf8"):
                raise ValueError("신판 충돌 누락")
        alert = out.parent / "alert"
        execute("tools/logica.py", "review", "--input", fixture.parent / "alert", "--out", alert)
        execute("tools/logica.py", "replay", "--bundle", alert)
        front = (alert / "report.md").read_text(encoding="utf8").split("## 원문 대응")[0]
        if not all(term in front for term in ("진단 0건", "S07 PDF", "통보/허용", "통보/의무")):
            raise ValueError("해석 비교 오류")
    print("LOGICA", index["version"], index["commit"], "offline OK")


if __name__ == "__main__":
    check()
